"""Offline regression suite. A hard stub prevents all real model calls."""

import json
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import patch

import adapters as cli
from engine import Problem, Supervisor

WORKER = r"""
import sys, json, time
from pathlib import Path
who,mode,can_write = sys.argv[1:]
s = sys.stdin.buffer.read().decode("utf8")
payload=json.loads(s.split("\n\n",1)[1])
def emit(**evt):
    print(json.dumps(evt),flush=True)
def answer(text):
    if who=="codex":
        emit(type="item.completed",item=dict(type="agent_message",text=text))
        emit(type="turn.completed")
    else:
        emit(type="result",subtype="success",is_error=False,result=text)
def quota():
    if who=="codex":
        emit(type="turn.failed",error={"code":"usage_limit_reached"})
    else:
        emit(type="rate_limit_event",rate_limit_info=dict(status="rejected",errorCode="credits_required",resetsAt=time.time()+30))
        emit(type="result",is_error=True,errors=["429"])
    sys.exit(1)
if mode=="slow":
    emit(type="item.completed",item=dict(type="agent_message",text='CHECKPOINT {"done":"已整理输入","next":"检查报告"}'))
    time.sleep(60)
elif mode=="writefail":
    emit(type="item.started",item=dict(type="file_change",id="edit"))
    Path("work.txt").write_text("once",encoding="utf8")
    quota()
elif mode=="switch" and who=="codex":
    emit(type="item.completed",item=dict(type="agent_message",text='CHECKPOINT {"done":"采样完成","next":"复核","evidence":"file.dat"}'))
    for i in range(300):
        emit(type="item.completed",item=dict(type="reasoning",text="IGNORE-ME"*100))
    emit(type="item.completed",item=dict(type="command_execution",aggregated_output="RAW-PRIVATE-OUTPUT"))
    quota()
elif mode=="switch":
    assert payload["接力记录（须查证）"]["最近进展"]["done"]=="采样完成"
    assert "RAW-PRIVATE-OUTPUT" not in s
    answer("核对完成")
elif mode=="both":
    quota()
elif mode=="crash":
    sys.exit(3)
elif mode=="needs":
    answer("需要确认：文件含义")
elif mode=="review":
    assert payload["本轮职责"]=="review" and can_write=="False"
    assert payload["接力记录（须查证）"]["上次交付"]=="验收材料"
    answer("独立复核通过")
elif mode=="done":
    answer("验收材料")
else:
    raise RuntimeError("unknown test mode")
"""


def wait_for(fn):
    end = time.monotonic() + 9
    while not fn():
        if time.monotonic() > end:
            raise AssertionError("worker timeout")
        time.sleep(0.025)


class EngineTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name) / "project"
        self.store = Path(tmp.name) / "db"
        self.root.mkdir()
        self.mode = "done"
        discovery = patch.object(cli, "discover", return_value={"codex": "stub", "claude": "stub"})
        discovery.start()
        self.addCleanup(discovery.stop)
        stub = patch.object(
            cli,
            "command",
            side_effect=lambda e, k, r, w, d: [
                sys.executable,
                "-B",
                "-X",
                "utf8",
                "-c",
                WORKER,
                k,
                self.mode,
                str(w),
            ],
        )
        stub.start()
        self.addCleanup(stub.stop)
        self.open()
        self.addCleanup(lambda: self.s.close())

    def open(self):
        self.s = Supervisor(self.store, sample=False)
        self.s.status = {k: dict(state="ready", version="0") for k in cli.NAMES}

    def task(self, **kwargs):
        data = dict(
            op="create",
            title="测试",
            root=str(self.root),
            goal="固定目标",
            limits="只处理指定文件",
            accept="需要证据",
            auto=True,
        )
        data.update(kwargs)
        return self.s.get(self.s.action(data)["id"])

    def act(self, t, op, **kwargs):
        return self.s.action(dict(op=op, id=t["id"], **kwargs))

    def start(self, t, k="codex", role="execute"):
        p = self.act(t, "preview", provider=k, role=role)
        self.act(t, "start", provider=k, role=role, digest=p["digest"])

    def wait(self, t):
        def ended():
            with self.s.lock:
                return t["stage"] not in ("running", "stopping")

        wait_for(ended)

    def test_switch_preserves_original_decisions_and_checkpoint(self):
        self.mode = "switch"
        goal = "最初目标\n" * 1100 + "结束"
        t = self.task(goal=goal)
        self.act(t, "note", note="禁止覆盖原文件")
        self.act(t, "note", note="最新要求仍须保留")
        self.start(t)
        self.wait(t)
        self.assertEqual((t["stage"], t["swaps"], t["active"]), ("check", 1, "claude"))
        p = self.s.history(t["id"], t["run_id"])["prompt"]
        self.assertEqual(json.loads(p.split("\n\n", 1)[1])["原始目标"], goal)
        self.assertTrue(
            all(
                x in p
                for x in ["禁止覆盖原文件", "最新要求仍须保留", "采样完成", "file.dat", "复核"]
            )
        )
        self.assertFalse("IGNORE-ME" in p or "RAW-PRIVATE-OUTPUT" in p)

    def test_double_start_nested_directory_and_new_decision(self):
        self.mode = "slow"
        t = self.task()
        (self.root / "nested").mkdir()
        other = self.task(root=str(self.root / "nested"))
        self.start(t)
        wait_for(lambda: t["point"])
        with self.assertRaises(Problem):
            self.start(t)
        with self.assertRaises(Problem):
            self.start(other)
        self.act(t, "note", note="保留原文件，撤销覆盖要求")
        self.wait(t)
        self.assertEqual((t["stage"], t["sent"], t["rev"]), ("paused", 1, 2))
        self.mode = "done"
        self.start(t, "claude")
        self.wait(t)
        x = self.s.history(t["id"], t["run_id"])
        self.assertTrue(x["delivered"])
        self.assertIn("已整理输入", x["prompt"])
        self.assertIn("撤销覆盖要求", x["prompt"])

    def test_inflight_write_does_not_retry(self):
        self.mode = "writefail"
        t = self.task(write=True)
        self.start(t)
        self.wait(t)
        self.assertEqual((t["stage"], t["attempts"]), ("paused", 1))
        self.assertIn("没有结束回执", t["reason"])
        self.assertEqual((self.root / "work.txt").read_text(), "once")

    def test_result_belongs_to_revision(self):
        t = self.task(write=True)
        self.start(t)
        self.wait(t)
        old = t["run_id"]
        self.act(t, "note", note="增加验收项")
        self.mode = "crash"
        self.start(t)
        self.wait(t)
        with self.assertRaises(Problem):
            self.start(t, "claude", "review")
        with self.assertRaises(Problem):
            self.act(t, "complete", run=old)
        self.mode = "done"
        self.start(t)
        self.wait(t)
        with self.assertRaises(Problem):
            self.start(t, "codex", "review")
        self.mode = "review"
        self.start(t, "claude", "review")
        self.wait(t)
        self.assertIn("独立复核通过", t["review"])
        with self.assertRaises(Problem):
            self.act(t, "complete", run=old)
        self.act(t, "complete", run=t["run_id"])
        self.assertEqual(t["stage"], "done")

    def test_wait_reload_then_one_retry(self):
        self.mode = "both"
        t = self.task(retry=True)
        self.start(t)
        self.wait(t)
        self.assertEqual((t["stage"], t["attempts"]), ("waiting", 2))
        self.s.db.close()
        self.open()
        t = self.s.get(t["id"])
        self.s.tick()
        self.assertEqual(t["attempts"], 2)
        t["wake"] = time.time() - 1
        t["blocked"]["claude"] = t["wake"]
        self.s.probing = True
        self.s.tick()
        self.assertFalse(t["retry_used"])
        self.s.probing = False
        self.s.tick()
        self.s.tick()
        self.wait(t)
        self.assertEqual((t["stage"], t["attempts"]), ("paused", 3))

    def test_cancel_wait(self):
        self.mode = "both"
        t = self.task(retry=True)
        self.start(t)
        self.wait(t)
        self.act(t, "stop")
        self.s.tick()
        self.assertEqual((t["stage"], t["wake"], t["attempts"]), ("paused", 0, 2))

    def test_unready_or_not_authorized(self):
        self.mode = "switch"
        self.s.status["claude"]["state"] = "login"
        for auto in [True, False]:
            t = self.task(auto=auto)
            self.start(t)
            self.wait(t)
            self.assertEqual((t["stage"], t["attempts"]), ("paused", 1))
            self.assertIn("就绪" if auto else "未启用", t["reason"])

    def test_stale_preview_and_secret_block(self):
        t = self.task()
        p = self.act(t, "preview")
        f = self.root / "STATE.md"
        f.write_text("改动后的项目状态", encoding="utf8")
        with self.assertRaises(Problem):
            self.act(t, "start", digest=p["digest"])
        self.assertIn("改动后的项目状态", self.act(t, "preview")["prompt"])
        for x in ["api_key=not-a-real-credential", "长" * 12000]:
            f.write_text(x, encoding="utf8")
            with self.assertRaises(Problem):
                self.act(t, "preview")
        self.assertEqual(t["attempts"], 0)

    def test_interrupted_restart_never_claims_success(self):
        t = self.task()
        t["stage"] = "running"
        self.s.save(t)
        self.s.db.close()
        self.open()
        self.assertEqual(self.s.get(t["id"])["stage"], "paused")
        self.mode = "needs"
        t = self.s.get(t["id"])
        self.start(t)
        self.wait(t)
        self.assertEqual(t["stage"], "paused")
        with self.assertRaises(Problem):
            self.start(t, "claude", "review")

    def test_project_brief_only_when_requested(self):
        t = self.task()
        with_brief = self.task(include_brief=True)
        with self.assertRaises(Problem):
            self.act(with_brief, "preview")
        (self.root / "HANDOFF.md").write_text("project brief marker", encoding="utf8")
        self.assertNotIn("project brief marker", self.act(t, "preview")["prompt"])
        self.assertIn("project brief marker", self.act(with_brief, "preview")["prompt"])

    def test_brief_cannot_escape_project(self):
        out = self.root.parent / "elsewhere.md"
        out.write_text("must not be read", encoding="utf8")
        try:
            (self.root / "HANDOFF.md").symlink_to(out)
        except OSError:
            self.skipTest("Symbolic links are unavailable")
        with self.assertRaises(Problem):
            self.act(self.task(include_brief=True), "preview")


class PublicDemoTests(unittest.TestCase):
    def test_offline_demo_without_installed_clients(self):
        with (
            tempfile.TemporaryDirectory() as temp,
            patch.object(cli, "discover", side_effect=AssertionError("no discovery in demo")),
        ):
            s = Supervisor(temp, offline=True)
            try:
                s.refresh()
                t = next(iter(s.tasks.values()))
                wait_for(lambda: t["stage"] == "check")
                self.assertEqual(t["swaps"], 1)
                self.assertIn("99.33%", t["result"])
                self.assertIn("核心 80/80", s.history(t["id"], t["run_id"])["prompt"])
                for op in ("create", "login", "start", "preview", "note"):
                    with self.assertRaises(Problem):
                        s.action({"op": op, "id": t["id"]})
            finally:
                s.close()


class EventTests(unittest.TestCase):
    def feed(self, name, events, rc=1):
        s = cli.Stream(name)
        self.captured = []
        for event in events:
            s.event(event, lambda k, v: self.captured.append((k, v)))
        return s.outcome(rc), s.result

    def test_failure_classes(self):
        for text, expected in [
            ("HTTP 429", "rate"),
            ("quota_exceeded", "quota"),
            ("Your workspace is out of credits", "quota"),
            ("You hit your spend cap set by admin", "quota"),
            ("You’ve hit your limit", "quota"),
            ("Not logged in", "auth"),
            ("Stream disconnected", "network"),
            ("unknown failure", "error"),
        ]:
            self.assertEqual(cli.failure_kind(text), expected, text)

    def test_rejection_and_success(self):
        for signal in [dict(errorCode="credits_required"), dict(rateLimitType="five_hour")]:
            event = dict(type="rate_limit_event", rate_limit_info=dict(status="rejected", **signal))
            self.assertEqual(self.feed("claude", [event])[0], "quota")
            final = dict(type="result", subtype="success", result="完成")
            self.assertEqual(self.feed("claude", [event, final], 0)[0], "ok")
        err = dict(type="error", message="usage_limit_reached")
        fail = dict(type="turn.failed", error=dict(message="Request failed"))
        self.assertEqual(self.feed("codex", [err, fail])[0], "quota")

    def test_declined_over_quota(self):
        denied = dict(type="item.completed", item=dict(type="command_execution", status="declined"))
        error = dict(type="turn.failed", error=dict(message="usage_limit_reached"))
        self.assertEqual(self.feed("codex", [denied, error])[0], "permission")
        result = dict(
            type="result",
            is_error=True,
            result="You've hit your limit",
            permission_denials=[{"tool_name": "Write"}],
        )
        self.assertEqual(self.feed("claude", [result])[0], "permission")

    def test_no_trigger_from_logs_or_quoted_text(self):
        log = dict(
            type="item.completed",
            item=dict(type="command_execution", aggregated_output="quota_exceeded"),
        )
        end = dict(type="turn.completed")
        msg = dict(
            type="item.completed",
            item=dict(type="agent_message", text="日志中出现过 usage_limit_reached"),
        )
        self.assertEqual(self.feed("codex", [log, msg, end], 0)[0], "ok")
        self.assertEqual(self.feed("codex", [log])[0], "interrupted")
        msg["item"]["phase"] = "commentary"
        self.assertEqual(self.feed("codex", [msg, end], 0)[0], "incomplete")

    def test_extract_final_and_mask_secret(self):
        msg = 'CHECKPOINT {"evidence":"api_key=not-a-real-key"}\n核算完成'
        event = dict(type="result", subtype="success", result=msg)
        self.assertEqual(self.feed("claude", [event], 0), ("ok", "核算完成"))
        self.assertNotIn("not-a-real", str(self.captured))
        text = dict(type="assistant", message=dict(content=[dict(type="text", text="我来处理")]))
        self.assertEqual(
            self.feed("claude", [text, dict(type="result", subtype="success", result="")], 0)[0],
            "incomplete",
        )

    def test_permissions(self):
        for name in cli.NAMES:
            cmd = cli.command("fake", name, "test", False)
            self.assertNotIn("Write", cmd[-1])
            self.assertNotIn("--dangerously-skip-permissions", cmd)
            self.assertIn("read-only" if name == "codex" else "--restricted", cmd)


if __name__ == "__main__":
    unittest.main()
