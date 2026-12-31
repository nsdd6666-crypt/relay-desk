"""Local CLI adapters. Only provider events can trigger quota failover."""

import ctypes
import json
import os
import re
import shutil
import subprocess as sp
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
NAMES = {"codex": "Codex", "claude": "Claude Code"}
HIDDEN = getattr(sp, "CREATE_NO_WINDOW", 0)


def discover():
    local = Path.home() / "AppData/Local"
    bundled = list((local / "Claude-Data").glob("*/claude-code/*/*/claude.exe"))

    def pick(name, choices):
        exe = shutil.which(name + (".exe" if os.name == "nt" else ""))
        return next((str(p.resolve()) for p in choices if p.is_file()), exe)

    return {
        "codex": pick("codex", [local / "Programs/OpenAI/Codex/bin/codex.exe"]),
        "claude": pick(
            "claude",
            [
                Path.home() / ".local/bin/claude.exe",
                *sorted(bundled, key=lambda p: p.stat().st_mtime, reverse=True),
            ],
        ),
    }


def probe(name, exe):
    status = dict(state="missing", version="")
    if not exe:
        return status

    def check(*args):
        return sp.run(
            [exe, *args],
            cwd=HERE,
            capture_output=True,
            stdin=sp.DEVNULL,
            encoding="utf8",
            errors="replace",
            timeout=15,
            creationflags=HIDDEN,
        )

    try:
        v = check("--version")
        status["version"] = next(iter(re.findall(r"\d+\.\d+\.\d+", v.stdout)), "")
        if name == "codex":
            r = check("login", "status")
            online = r.returncode == 0 and "logged in" in (r.stdout + r.stderr).lower()
        else:
            r = check("auth", "status", "--json")
            online = json.loads(r.stdout).get("loggedIn") is True
        status["state"] = "ready" if online else "login"
    except (ValueError, OSError, sp.SubprocessError, AttributeError):
        status["state"] = "unknown"
    return status


def command(exe, name, root, write, demo=None):
    if demo:
        return [sys.executable, "-B", "-X", "utf8", str(HERE / "simulate.py"), name, demo]
    if name == "codex":
        return [
            exe,
            "-a",
            "never",
            "exec",
            "--ignore-user-config",
            "--json",
            "--ephemeral",
            "--skip-git-repo-check",
            "--no-read-memories",
            "--no-subagents",
            "--web-search",
            "disabled",
            "--sandbox",
            "workspace-write" if write else "read-only",
            "-C",
            root,
            "-",
        ]
    tools = "Read,Glob,Grep" + (",Edit,Write" if write else "")
    return [
        exe,
        "-p",
        "--output-format",
        "stream-json",
        "--verbose",
        "--restricted",
        "--safe-mode",
        "--strict-mcp-config",
        "--no-session-persistence",
        "--permission-mode",
        "dontAsk",
        "--allowedTools",
        tools,
        "--tools",
        tools,
    ]


# Avoid forwarding secrets accidentally pasted into a checkpoint. This is not a DLP system.
SECRET = re.compile(
    r"(?i)(?:\b(?:sk-|gh[pousr]_|github_pat_|AKIA|xox[baprs]-)[\w.-]{10,}"
    r"|\bBearer\s+[\w./+=-]{8,}|(?:api[_-]?key|password|access[_-]?token|secret|密码)"
    r"[\s'\x22]*[:=]\s*['\x22]?[^\s,'\x22}]+|-----BEGIN [^-]*PRIVATE KEY-----)"
)


def clean(s):
    return SECRET.sub("[已隐藏]", str(s)).replace("\x00", "")


QUOTA = re.compile(
    r"(?i)(?:\b(?:usage_limit_reached|insufficient_quota|quota_exceeded|"
    r"billing_hard_limit_reached)\b|you(?:'ve| have|’ve) (?:hit|reached|exceeded)"
    r" (?:your |the )?(?:(?:weekly|usage|session|monthly|plan|current|daily|claude code) )?"
    r"(?:usage )?(?:limit|quota)\b|exceeded your current quota|credit balance is too low"
    r"|(?:weekly|session|monthly|daily|plan|usage) limit (?:has been )?(?:reached|exceeded)"
    r"|your workspace is out of credits|you hit your spend cap|you hit your usage limit"
    r"|claude (?:ai |code )?(?:usage )?limit reached|(?:使用)?额度(?:已用尽|耗尽))"
)


def failure_kind(msg):
    if re.search(
        r"(?i)not logged in|unauthorized|authentication|invalid.api.key|please (?:run /)?login|\b401\b",
        msg,
    ):
        return "auth"
    if QUOTA.search(msg):
        return "quota"
    if re.search(r"(?i)429|rate.?limit|too many requests|overloaded", msg):
        return "rate"
    if re.search(r"(?i)timeout|timed out|connection|network|dns|stream disconnected", msg):
        return "network"
    return "error"


def reset_epoch(info):
    if not isinstance(info, dict):
        return 0
    for k in ("resetsAt", "resets_at", "reset_at", "resetAt"):
        try:
            n = float(info.get(k, 0))
            if n > 10**12:
                n /= 1000
            if time.time() < n < time.time() + 32 * 86400:
                return int(n) + 2
        except (TypeError, ValueError, OverflowError):
            pass
    return 0


class Stream:
    """Translate the two event formats. Discard reasoning, tool arguments and raw tool output."""

    def __init__(self, name):
        self.name = name
        self.result = ""
        self.fault = ""
        self.success = False
        self.rejected = False
        self.reset = 0
        self.open_tools = set()
        self.denied = False

    def fail(self, info):
        if isinstance(info, dict):
            self.reset = reset_epoch(info) or self.reset
            info = " ".join(str(info.get(k, "")) for k in ("type", "code", "message", "error"))
        self.fault = (self.fault + " " + (str(info)[:4000] or "error"))[-12000:]

    def message(self, msg, emit):
        if not isinstance(msg, str) or not msg.strip():
            return
        lines = []
        for line in msg.splitlines():
            line = line.rstrip()
            if line.lstrip().startswith("CHECKPOINT "):
                try:
                    data = json.loads(line.lstrip()[11:])
                    point = {
                        k: clean(data[k])[:1500]
                        for k in ("done", "next", "evidence")
                        if isinstance(data.get(k), str) and data[k].strip()
                    }
                    if point:
                        emit("point", point)
                except (ValueError, AttributeError):
                    pass
            else:
                lines.append(line)
        self.result = clean("\n".join(lines).strip())

    def event(self, obj, emit):
        kind = obj.get("type")
        if self.name == "codex":
            item = obj.get("item") or {}
            key = item.get("id", "?")
            typ = item.get("type")
            if kind in ("turn.failed", "error"):
                self.fail(obj.get("error") or obj.get("message") or "error")
            elif kind == "turn.completed":
                self.success = True
                self.fault = ""
            elif kind == "item.completed" and typ == "agent_message":
                self.result = ""
                self.message(item.get("text"), emit)
                if item.get("phase") == "commentary":
                    self.result = ""
            elif typ in ("command_execution", "file_change", "mcp_tool_call", "tool_call"):
                if kind == "item.started":
                    self.open_tools.add(key)
                elif kind == "item.completed":
                    self.open_tools.discard(key)
                    if item.get("status") in ("declined", "denied"):
                        self.denied = True
                    if typ == "file_change":
                        for f in item.get("changes", [])[:50]:
                            if f.get("path"):
                                emit("file", clean(f["path"])[:500])
                    emit("tool", typ)
            return
        if kind == "rate_limit_event":
            i = obj.get("rate_limit_info") or {}
            if i.get("status") == "rejected":
                self.rejected = i.get("errorCode") == "credits_required" or i.get(
                    "rateLimitType"
                ) in (
                    "five_hour",
                    "seven_day",
                    "seven_day_opus",
                    "seven_day_sonnet",
                    "seven_day_oauth_apps",
                    "overage",
                )
                self.reset = reset_epoch(i)
        elif kind == "assistant":
            for part in (obj.get("message") or {}).get("content", []):
                if not isinstance(part, dict):
                    continue
                if part.get("type") == "text":
                    if obj.get("error"):
                        self.fail(part.get("text", "error"))
                    else:
                        self.message(part.get("text"), emit)
                elif part.get("type") == "tool_use":
                    self.open_tools.add(part.get("id", "?"))
                    if part.get("name") in ("Write", "Edit"):
                        path = (part.get("input") or {}).get("file_path", "")
                        if path:
                            emit("file", clean(path)[:500])
        elif kind == "user":
            for part in (obj.get("message") or {}).get("content", []):
                if isinstance(part, dict) and part.get("type") == "tool_result":
                    self.open_tools.discard(part.get("tool_use_id"))
                    emit("tool", "tool_result")
        elif kind == "result":
            self.denied = self.denied or bool(obj.get("permission_denials"))
            if obj.get("is_error") or obj.get("subtype") != "success":
                self.fail(obj.get("result") or obj.get("errors") or self.fault or "error")
            else:
                self.success = True
                self.fault = ""
                self.result = ""
                self.message(obj.get("result"), emit)
        elif kind == "error":
            self.fail(obj.get("error") or obj.get("message") or "error")

    def outcome(self, returncode):
        if self.denied:
            return "permission"
        if self.success and returncode == 0 and not self.fault:
            return "ok" if self.result else "incomplete"
        if self.fault:
            kind = failure_kind(self.fault)
            if self.rejected and kind in ("rate", "error"):
                return "quota"
            return kind
        return "quota" if self.rejected else "interrupted"


def bind_job(proc):
    """On Windows a supervisor crash must close the entire worker tree."""
    if os.name != "nt":
        return lambda: None
    from ctypes import wintypes as wt

    class Limits(ctypes.Structure):
        _fields_ = [
            ("process", ctypes.c_longlong),
            ("job", ctypes.c_longlong),
            ("flags", wt.DWORD),
            ("min", ctypes.c_size_t),
            ("max", ctypes.c_size_t),
            ("active", wt.DWORD),
            ("affinity", ctypes.c_size_t),
            ("priority", wt.DWORD),
            ("sched", wt.DWORD),
            ("io", ctypes.c_ulonglong * 6),
            ("mem", ctypes.c_size_t * 4),
        ]

    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.CreateJobObjectW.restype = wt.HANDLE
    kernel.CloseHandle.argtypes = [wt.HANDLE]
    kernel.AssignProcessToJobObject.argtypes = [wt.HANDLE, wt.HANDLE]
    kernel.SetInformationJobObject.argtypes = [wt.HANDLE, ctypes.c_int, wt.LPVOID, wt.DWORD]
    h = kernel.CreateJobObjectW(None, None)
    info = Limits(flags=0x2000)
    if (
        not h
        or not kernel.SetInformationJobObject(h, 9, ctypes.byref(info), ctypes.sizeof(info))
        or not kernel.AssignProcessToJobObject(h, proc._handle)
    ):
        if h:
            kernel.CloseHandle(h)
        raise OSError("worker isolation")
    return lambda: kernel.CloseHandle(h)
