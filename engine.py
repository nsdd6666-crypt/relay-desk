"""One durable task ledger. Task transitions are serialized by the supervisor lock."""

import hashlib
import json
import os
import signal
import sqlite3
import subprocess as sp
import threading
import time
from pathlib import Path

import adapters as cli
from context_pack import Problem, field, make_task, pack, related

ACTIVE = ("running", "stopping")
BUSY = ACTIVE + ("waiting",)
FAIL = dict(
    auth="客户端登录已失效，请重新登录。",
    network="网络连接中断，核对进度后可继续。",
    rate="遇到临时限流，请稍后重试。没有确认额度用尽。",
    error="客户端返回错误，请检查客户端配置。",
    permission="工具权限受限，结果可能不完整，请先核对。",
    incomplete="未收到可验收的最终答复，请核对进度。",
    interrupted="进程意外退出，未收到完成信号。请先核对现有成果。",
    timeout="本轮已达 60 分钟上限，请核对后继续。",
    isolation="无法隔离工作进程，已停止启动。",
    stopped="执行已停止。续跑前请核对文件和外部作业。",
    note="新增决定尚未执行，原轮已停止。继续时会带上新决定。",
    quota="当前模型额度用尽。",
)


def digest(s):
    return hashlib.sha256(s.encode("utf8")).hexdigest()


def other(name):
    return "claude" if name == "codex" else "codex"


class Supervisor:
    def __init__(self, store, sample=True, offline=False):
        self.offline = offline
        self.base = Path(store).resolve()
        self.base.mkdir(exist_ok=True, parents=True)
        self.lock = threading.RLock()
        self.db = sqlite3.connect(self.base / "tasks.sqlite3", check_same_thread=False)
        self.db.execute("PRAGMA journal_mode=WAL")
        self.db.executescript("""
          CREATE TABLE IF NOT EXISTS tasks(id TEXT PRIMARY KEY, body TEXT NOT NULL);
          CREATE TABLE IF NOT EXISTS runs(id INTEGER PRIMARY KEY, task TEXT, provider TEXT, role TEXT,
             rev INTEGER, started REAL, ended REAL, outcome TEXT, prompt TEXT, delivered INTEGER DEFAULT 0,
             answer TEXT DEFAULT '');
          CREATE INDEX IF NOT EXISTS task_runs ON runs(task,id);
        """)
        self.tasks = {
            k: json.loads(v) for k, v in self.db.execute("SELECT * FROM tasks ORDER BY rowid")
        }
        self.clients = {} if offline else cli.discover()
        self.status = {
            k: dict(state="offline" if offline else "checking", version="") for k in cli.NAMES
        }
        self.probing = False
        self.cancel = {}
        self.active_jobs = {}
        self.closed = False
        self.counter = time.time_ns() // 1000
        for t in self.tasks.values():
            if t["stage"] in ACTIVE:
                self.db.execute(
                    "UPDATE runs SET outcome='interrupted',ended=? WHERE id=? AND ended IS NULL",
                    (time.time(), t["run_id"]),
                )
                self.pause(t, "上次服务意外中断。请核对项目状态后手动继续。")
        if sample and not any(t["demo"] for t in self.tasks.values()):
            folder = self.base / "example"
            folder.mkdir(exist_ok=True)
            demo = make_task({}, folder)
            self.insert(demo)
            self.demo(demo, "quota")

    def save(self, t):
        t["updated"] = time.time()
        self.db.execute(
            "INSERT OR REPLACE INTO tasks VALUES (?,?)",
            (t["id"], json.dumps(t, ensure_ascii=False)),
        )
        self.db.commit()
        self.counter += 1

    def log(self, t, kind, title, info=""):
        t["events"].append(dict(at=time.time(), kind=kind, title=title, info=info, run=t["run_id"]))
        t["events"] = t["events"][-250:]

    def insert(self, t):
        self.tasks[t["id"]] = t
        self.log(t, "goal", "目标已保存", "目标、约束和验收条件已固定为版本 1")
        self.save(t)

    def tick(self):
        with self.lock:
            for t in self.tasks.values():
                if (
                    t["stage"] == "waiting"
                    and t["wake"]
                    and time.time() >= t["wake"]
                    and not self.closed
                ):
                    next_name = t.get("wait_for", t["active"])
                    if not t["demo"] and (
                        self.probing or self.status[next_name]["state"] == "checking"
                    ):
                        continue
                    t["retry_used"] = True
                    self.log(t, "clock", "已到重置时间", "自动尝试一次")
                    self.resume_safe(t, next_name)

    def refresh(self):
        with self.lock:
            if self.probing or self.offline:
                return
            self.probing = True
            self.counter += 1

        def run():
            try:
                clients = cli.discover()
                for k, v in clients.items():
                    state = cli.probe(k, v)
                    with self.lock:
                        self.clients[k] = v
                        self.status[k] = state
                        self.counter += 1
            finally:
                with self.lock:
                    self.probing = False
                    self.counter += 1

        threading.Thread(target=run, daemon=True).start()

    def get(self, key):
        if key not in self.tasks:
            raise Problem("没有找到该任务。")
        return self.tasks[key]

    def summary(self, key, version):
        with self.lock:
            if version == str(self.counter) and key in self.tasks:
                return {"same": True}
            items = [
                {k: t[k] for k in ("id", "title", "stage", "demo", "updated", "active")}
                for t in reversed(list(self.tasks.values()))
            ]
            t = self.tasks.get(key) or self.tasks[items[0]["id"]]
            history = self.db.execute(
                "SELECT id,provider,role,rev,started,ended,outcome,delivered FROM runs WHERE task=? ORDER BY id DESC LIMIT 100",
                (t["id"],),
            ).fetchall()
            return json.loads(
                json.dumps(
                    dict(
                        version=self.counter,
                        offline=self.offline,
                        clients=self.status,
                        probing=self.probing,
                        items=items,
                        task=t,
                        runs=[
                            dict(
                                zip(
                                    (
                                        "id",
                                        "provider",
                                        "role",
                                        "rev",
                                        "started",
                                        "ended",
                                        "outcome",
                                        "delivered",
                                    ),
                                    r,
                                )
                            )
                            for r in history
                        ],
                    )
                )
            )

    def history(self, key, run):
        with self.lock:
            data = self.db.execute(
                "SELECT prompt,answer,delivered FROM runs WHERE task=? AND id=?", (key, run)
            ).fetchone()
            if not data:
                raise Problem("找不到这轮记录。")
            return dict(prompt=data[0], answer=data[1], delivered=bool(data[2]))

    def pause(self, t, reason):
        t.update(stage="paused", wake=0, reason=reason)
        self.log(t, "pause", "已暂停", reason)
        self.save(t)

    def preview(self, t, who, role):
        if who not in cli.NAMES or role not in ("execute", "review"):
            raise Problem("请选择正确的模型和任务。")
        if role == "review" and (
            not t["result"] or t["author"] == who or t.get("result_rev") != t["rev"]
        ):
            raise Problem("请先完成当前版本的执行，再由另一模型复核。")
        x = pack(t, who, role)
        return dict(prompt=x, digest=digest(x))

    def action(self, data):
        with self.lock:
            op = data.get("op")
            if self.offline and op not in ("refresh", "demo", "stop", "complete"):
                raise Problem("演练环境不会访问真实客户端或项目。请切换到标准模式。")
            if op == "create":
                t = make_task(data)
                if related(Path(t["root"]), cli.HERE) or related(Path(t["root"]), self.base):
                    raise Problem("项目目录不能与接力台程序或数据目录重叠。")
                self.insert(t)
                return {"id": t["id"]}
            if op == "refresh":
                self.refresh()
                return {}
            if op == "login":
                k = data.get("provider")
                exe = self.clients.get(k)
                if not exe or self.status[k]["state"] == "ready":
                    raise Problem("请先刷新客户端状态。")
                args = ["login"] if k == "codex" else ["auth", "login"]
                sp.Popen(
                    [exe, *args], cwd=cli.HERE, creationflags=getattr(sp, "CREATE_NEW_CONSOLE", 0)
                )
                return {}
            t = self.get(data.get("id"))
            stage = t["stage"]
            who = data.get("provider", t["active"])
            role = data.get("role", "execute")
            if op == "stop":
                if stage == "waiting":
                    self.pause(t, "已取消定时接力。")
                elif stage in ACTIVE:
                    self.stop(t, "stopped")
                return {}
            if op == "note":
                note = field(data, "note", 4000, True)
                if stage == "done" or t["demo"]:
                    raise Problem("该任务不支持追加决定。")
                t["rev"] += 1
                t["changes"].append(dict(version=t["rev"], text=note))
                self.log(t, "goal", "已追加决定 · 版本 " + str(t["rev"]), note[:160])
                if stage in ACTIVE:
                    self.stop(t, "note")
                elif stage == "draft":
                    self.save(t)
                else:
                    self.pause(t, FAIL["note"])
                return {}
            if stage in BUSY or self.closed:
                raise Problem("已有执行者，请先暂停。")
            if op == "demo" and t["demo"]:
                self.demo(t, data.get("scenario"))
            elif (
                op == "complete"
                and stage == "check"
                and t.get("result_rev") == t["rev"]
                and data.get("run") == t["run_id"]
            ):
                t.update(stage="done", reason="你已确认本次交付。")
                self.log(t, "ok", "已确认完成")
                self.save(t)
            elif op in ("preview", "start") and not t["demo"] and stage != "done":
                result = self.preview(t, who, role)
                if op == "preview":
                    return result
                if data.get("digest") != result["digest"]:
                    raise Problem("项目状态或决定已更新，请重新预览。")
                self.begin(t, who, role, result["prompt"])
            else:
                raise Problem("此状态下无法执行该操作。")
            return {"id": t["id"]}

    def demo(self, t, scenario):
        if scenario not in ("quota", "both", "crash", "rate"):
            raise Problem("未知演练。")
        fresh = make_task({}, Path(t["root"]))
        fresh.update(id=t["id"], scenario=scenario)
        t.update(fresh)
        self.log(t, "goal", "目标已保存", "使用本地模拟进程，不消耗额度")
        self.begin(t, "claude", "execute")

    def resume_safe(self, t, who):
        try:
            self.begin(t, who, t["role"])
        except Problem as e:
            self.pause(t, str(e))

    def begin(self, t, who, role, prompt=None):
        if self.closed:
            raise Problem("服务正在关闭。")
        if not t["demo"]:
            if self.offline:
                raise Problem("演练模式不允许调用真实客户端。")
            if self.status[who]["state"] != "ready":
                raise Problem(cli.NAMES[who] + " 尚未就绪，请在模型接入中登录或刷新。")
            if t["blocked"].get(who, 0) > time.time():
                raise Problem("客户端报告的额度重置时间还未到。")
            for x in self.tasks.values():
                if x != t and x["stage"] in BUSY and related(Path(x["root"]), Path(t["root"])):
                    raise Problem("与任务「" + x["title"] + "」的项目目录重叠，请先暂停该任务。")
        prompt = prompt or pack(t, who, role)
        previous = t["active"]
        if role == "execute" and t["attempts"] and previous != who and t["role"] == "execute":
            t["swaps"] += 1
            self.log(
                t, "swap", cli.NAMES[who] + " 接手", "沿用用户版本 " + str(t["rev"]) + " 和当前进度"
            )
        if t["stage"] not in BUSY:
            t["blocked"] = {k: v for k, v in t["blocked"].items() if v > time.time()}
            t["retry_used"] = False
        t["blocked"].pop(who, None)
        cursor = self.db.execute(
            "INSERT INTO runs(task,provider,role,rev,started,outcome,prompt) VALUES (?,?,?,?,?,'running',?)",
            (t["id"], who, role, t["rev"], time.time(), prompt),
        )
        t.update(
            active=who,
            stage="running",
            role=role,
            attempts=t["attempts"] + 1,
            run_id=cursor.lastrowid,
            wake=0,
            reason="",
        )
        if role == "execute":
            t.update(review="", reviewer="", result_rev=0)
        self.log(
            t,
            "start",
            cli.NAMES[who] + (" 开始复核" if role == "review" else " 开始执行"),
            "用户版本 "
            + str(t["rev"])
            + " · "
            + ("可编辑" if t["write"] and role == "execute" else "只读"),
        )
        self.save(t)
        args = cli.command(
            self.clients.get(who),
            who,
            t["root"],
            t["write"] and role == "execute",
            t["scenario"] if t["demo"] else None,
        )
        thread = threading.Thread(
            target=self.worker, args=(t, args, prompt, t["run_id"]), daemon=True
        )
        thread.start()

    def stop(self, t, why):
        key = t["id"]
        t["stage"] = "stopping"
        self.cancel[key] = why
        self.save(t)
        handle = self.active_jobs.get(key)
        if handle:
            handle()

    def progress(self, t, kind, value):
        with self.lock:
            if kind == "tool":
                t["tools"] += 1
            elif kind == "file":
                if value not in t["files"]:
                    t["files"].append(value)
            elif kind == "point" and t["role"] == "execute":
                if all(t["point"].get(k) == v for k, v in value.items()):
                    return
                t["point"].update(value)
                self.log(t, "point", "进度已保存", value.get("done", "")[:160])
            self.save(t)

    def worker(self, t, args, prompt, run):
        key = t["id"]
        stream = cli.Stream(t["active"])
        proc = None
        job = None
        timer = None
        outcome = "interrupted"

        def terminate():
            nonlocal job
            if job:
                job()
                job = None
            if proc and proc.poll() is None:
                try:
                    if os.name == "nt":
                        proc.kill()
                    else:
                        os.killpg(proc.pid, signal.SIGKILL)
                except OSError:
                    pass

        def timeout():
            with self.lock:
                if t["run_id"] == run and t["stage"] == "running":
                    self.stop(t, "timeout")

        try:
            with self.lock:
                if key in self.cancel:
                    return
                proc = sp.Popen(
                    args,
                    cwd=t["root"],
                    stdin=sp.PIPE,
                    stdout=sp.PIPE,
                    stderr=sp.DEVNULL,
                    creationflags=cli.HIDDEN,
                    start_new_session=os.name != "nt",
                )
                outcome = "isolation"
                job = cli.bind_job(proc)
                self.active_jobs[key] = terminate
                outcome = "interrupted"
                timer = threading.Timer(3600, timeout)
                timer.daemon = True
                timer.start()
            with proc.stdin:
                proc.stdin.write((prompt + "\n").encode("utf-8"))
            with self.lock:
                self.db.execute("UPDATE runs SET delivered=1 WHERE id=?", (run,))
                t["sent"] = self.db.execute("SELECT rev FROM runs WHERE id=?", (run,)).fetchone()[0]
                self.save(t)
            for raw in proc.stdout:
                try:
                    obj = json.loads(raw)
                    if isinstance(obj, dict):
                        stream.event(obj, lambda kind, val: self.progress(t, kind, val))
                except (ValueError, TypeError, AttributeError, KeyError):
                    continue
            outcome = stream.outcome(proc.wait())
        except (OSError, sp.SubprocessError, ValueError):
            pass
        finally:
            if timer:
                timer.cancel()
            with self.lock:
                terminate()
                self.active_jobs.pop(key, None)
            if proc:
                proc.wait()
                proc.stdin.close()
                proc.stdout.close()
            with self.lock:
                outcome = self.cancel.pop(key, outcome)
                self.finish(t, stream, outcome, run)

    def finish(self, t, stream, outcome, run):
        who = t["active"]
        answer = stream.result if outcome in ("ok", "permission") else ""
        self.db.execute(
            "UPDATE runs SET ended=?,outcome=?,answer=? WHERE id=?",
            (time.time(), outcome, answer, run),
        )
        if stream.open_tools and t["write"] and t["role"] == "execute":
            return self.pause(t, "工具调用没有结束回执，需先核对已写入的内容。已禁止自动重试。")
        if outcome == "ok":
            needs = answer.lstrip().startswith(("需要确认", "需要確認"))
            if t["role"] == "review":
                t.update(review=answer, reviewer=who)
            else:
                t.update(
                    result=answer, author=who, result_run=run, result_rev=0 if needs else t["sent"]
                )
            t.update(
                stage="paused" if needs else "check",
                reason="模型需要你的确认，请查看答复。" if needs else "请对照验收条件确认交付。",
            )
            self.log(
                t,
                "pause" if needs else "ok",
                "需要确认"
                if needs
                else ("复核意见已返回" if t["role"] == "review" else "交付待验收"),
                cli.NAMES[who] + " 已返回结果",
            )
            return self.save(t)
        if outcome == "auth" and not t["demo"]:
            self.status[who]["state"] = "login"
        if outcome != "quota":
            return self.pause(t, FAIL.get(outcome, FAIL["error"]))
        t["blocked"][who] = stream.reset
        t["reason"] = cli.NAMES[who] + " 额度用尽"
        self.log(t, "quota", t["reason"], "已保留最近进度，本轮进程已退出")
        if t["auto"] and t["role"] == "execute" and not self.closed:
            alt = other(who)
            if alt not in t["blocked"]:
                return self.resume_safe(t, alt)
            candidates = [(v, k) for k, v in t["blocked"].items() if v > time.time()]
            if t["retry"] and not t["retry_used"] and candidates:
                wake, next_name = min(candidates)
                t.update(
                    stage="waiting",
                    wake=wake,
                    wait_for=next_name,
                    reason="等待 " + cli.NAMES[next_name] + " 额度重置，将自动尝试一次。",
                )
                self.log(t, "clock", "等待重置", t["reason"])
                return self.save(t)
            return self.pause(t, "两边额度均已用尽，已停止自动尝试。请在额度恢复后继续。")
        self.pause(t, t["reason"] + "，本轮未启用自动切换。")

    def close(self):
        with self.lock:
            self.closed = True
            for t in self.tasks.values():
                if t["stage"] in ACTIVE:
                    self.stop(t, "stopped")
                elif t["stage"] == "waiting":
                    self.pause(t, "服务已手动关闭，已取消自动续跑。")
        for i in range(100):
            with self.lock:
                if not any(t["stage"] in ACTIVE for t in self.tasks.values()):
                    self.db.close()
                    return
            time.sleep(0.05)
