"""Offline demonstration. Two separate processes communicate only through the supervisor."""

import json
import sys
import time

sys.stdout.reconfigure(encoding="utf-8")
name, scenario = sys.argv[1:]
text = sys.stdin.buffer.read().decode("utf8")
payload = json.loads(text.split("\n\n", 1)[-1])


def emit(kind, **data):
    print(json.dumps(dict(type=kind, **data), ensure_ascii=False), flush=True)


def report(msg):
    if name == "claude":
        emit("assistant", message=dict(content=[dict(type="text", text=msg)]))
    else:
        emit("item.completed", item=dict(type="agent_message", text=msg))


def point(done, todo, proof):
    report(
        "CHECKPOINT " + json.dumps(dict(done=done, next=todo, evidence=proof), ensure_ascii=False)
    )


def fail(msg):
    if name == "claude":
        emit("result", is_error=True, subtype="error_during_execution", result=msg)
    else:
        emit("turn.failed", error=dict(message=msg))
    sys.exit(1)


if name == "claude":
    time.sleep(0.65)
    point(
        "已核对三个模块的测试报告",
        "计算总通过率并检查未通过的用例",
        "核心 80/80 · 界面 39/40 · 导出 30/30 | 界面：深色主题图标对比度",
    )
    time.sleep(0.85)
    if scenario == "crash":
        sys.exit(9)
    if scenario == "rate":
        fail("HTTP 429 Too many requests")
    fail("You've hit your session limit")
else:
    from context_pack import DEMO_ACCEPT, DEMO_GOAL, DEMO_LIMITS

    assert payload["原始目标"] == DEMO_GOAL and payload["用户约束"] == DEMO_LIMITS
    assert payload["验收条件"] == DEMO_ACCEPT
    saved = payload["接力记录（须查证）"]["最近进展"]
    import re

    counts, issue = saved["evidence"].split(" | ")
    results = [(int(ok), int(total)) for ok, total in re.findall(r"(\d+)/(\d+)", counts)]
    passed = sum(n for n, _ in results)
    total = sum(n for _, n in results)
    time.sleep(0.75)
    if scenario == "both":
        fail("usage_limit_reached")
    rate = passed / total * 100
    eligible = results[0][0] == results[0][1] and rate >= 98
    point(
        "已核对核心用例和总通过率",
        "检查未通过的界面用例",
        f"{counts} · {passed}/{total} = {rate:.2f}%",
    )
    time.sleep(0.65)
    report(
        f"{'通过' if eligible else '未通过'}初审。{total} 项用例中有 {passed} 项通过，总通过率为 {rate:.2f}%。\n"
        f"{counts}。仍需跟进 {issue}。"
    )
    emit("turn.completed")
