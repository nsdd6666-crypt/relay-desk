"""Relay local service. No remote web assets or third-party Python packages."""

import argparse
import json
import os
import secrets
import socket
import tempfile
import threading
import time
import urllib.request
import webbrowser
from contextlib import ExitStack
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from adapters import HERE
from engine import Problem, Supervisor

HOST = "127.0.0.1"
TOKEN = secrets.token_urlsafe(32)
FILES = {
    "/": ("index.html", "text/html"),
    "/app.js": ("app.js", "text/javascript"),
    "/style.css": ("style.css", "text/css"),
    "/mark.svg": ("mark.svg", "image/svg+xml"),
}
PICKER = threading.Lock()


def picker():
    if not PICKER.acquire(blocking=False):
        raise Problem("文件夹选择窗口已打开。")
    try:
        import tkinter as tk
        from tkinter.filedialog import askdirectory

        window = tk.Tk()
        window.withdraw()
        window.attributes("-topmost", True)
        try:
            return askdirectory(parent=window, title="选择可信项目目录", mustexist=True)
        finally:
            window.destroy()
    except Exception:
        raise Problem("无法显示系统选择框，请直接输入项目路径。")
    finally:
        PICKER.release()


class Server(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = False

    def __init__(self, port, demo=False):
        self.service = "relay-desk-demo" if demo else "relay-desk"
        super().__init__((HOST, port), Handler)
        self.address = f"{HOST}:{self.server_port}"
        self.url = "http://" + self.address

    def server_bind(self):
        if os.name == "nt":
            self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        super().server_bind()


class Handler(BaseHTTPRequestHandler):
    server_version = "Relay/1"

    def log_message(self, *args):
        pass

    def setup(self):
        super().setup()
        self.connection.settimeout(15)

    def send(self, code, data, mime="application/json"):
        if not isinstance(data, bytes):
            data = json.dumps(data, ensure_ascii=False).encode("utf8")
        self.send_response(code)
        self.send_header("Content-Type", mime + "; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Cross-Origin-Resource-Policy", "same-origin")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header(
            "Content-Security-Policy",
            "default-src 'self'; object-src 'none'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'",
        )
        self.end_headers()
        self.wfile.write(data)

    def valid(self):
        return self.headers.get("Host") == self.server.address and self.headers.get(
            "Sec-Fetch-Site", "none"
        ) in ("same-origin", "none")

    def do_GET(self):
        direct_page = (
            self.path == "/"
            and self.headers.get("Host") == self.server.address
            and self.headers.get("Sec-Fetch-Mode") == "navigate"
            and self.headers.get("Sec-Fetch-Dest") == "document"
        )
        if not (self.valid() or direct_page):
            return self.send(403, {})
        if self.path == "/health":
            return self.send(200, {"service": self.server.service})
        if self.path not in FILES:
            return self.send(404, {})
        name, mime = FILES[self.path]
        data = (HERE / "web" / name).read_bytes()
        if name == "index.html":
            data = data.replace(b"__TOKEN__", TOKEN.encode("ascii"))
        self.send(200, data, mime)

    def do_POST(self):
        if (
            not self.valid()
            or self.path != "/api"
            or self.headers.get("Origin") != self.server.url
            or self.headers.get("Content-Type") != "application/json"
            or self.headers.get("X-Relay") != TOKEN
        ):
            return self.send(403, {"error": "连接已失效，请刷新页面。"})
        try:
            size = int(self.headers.get("Content-Length", "0"))
            if not 0 < size <= 300000:
                return self.send(413, {"error": "输入太长。"})
            data = json.loads(self.rfile.read(size))
            if not isinstance(data, dict):
                raise Problem("请求格式错误。")
            s = self.server.supervisor
            op = data.get("op")
            if op == "state":
                result = s.summary(data.get("id"), str(data.get("version", "")))
            elif op == "history":
                result = s.history(data["id"], int(data["run"]))
            elif op == "folder":
                if s.offline:
                    raise Problem("演练环境不会读取本机项目。")
                result = {"folder": picker()}
            elif op == "shutdown":
                with s.lock:
                    if any(
                        t["stage"] in ("running", "stopping", "waiting") for t in s.tasks.values()
                    ):
                        raise Problem("请先暂停所有运行或等待中的任务。")
                    s.closed = True
                result = {}
                threading.Thread(target=self.server.shutdown, daemon=True).start()
            else:
                result = s.action(data)
            self.send(200, result)
        except Problem as e:
            self.send(400, {"error": str(e)})
        except (ValueError, KeyError, TypeError):
            self.send(400, {"error": "请求参数有误。"})
        except (BrokenPipeError, ConnectionResetError):
            pass
        except Exception:
            self.send(500, {"error": "本地操作失败，请检查目录权限、磁盘和客户端。"})


def data_path():
    if os.name == "nt" and os.environ.get("LOCALAPPDATA"):
        return Path(os.environ["LOCALAPPDATA"]) / "RelayDesk"
    return Path(os.getenv("XDG_DATA_HOME") or Path.home() / ".local" / "share") / "relay-desk"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--open", action="store_true", help="Open the local dashboard in your browser"
    )
    parser.add_argument(
        "--demo", action="store_true", help="Use temporary data and offline simulators only"
    )
    args = parser.parse_args()
    port = 17839 if args.demo else 17838
    url = f"http://{HOST}:{port}"
    try:
        http = Server(port, args.demo)
    except OSError:
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        try:
            with opener.open(url + "/health", timeout=2) as r:
                known = json.load(r).get("service") == (
                    "relay-desk-demo" if args.demo else "relay-desk"
                )
            if known:
                if args.open:
                    webbrowser.open(url)
                print("Relay Desk · " + url, flush=True)
                return
        except Exception:
            pass
        raise SystemExit(f"端口 {port} 已被其他程序占用。")
    with http, ExitStack() as stack:
        store = (
            stack.enter_context(tempfile.TemporaryDirectory(prefix="relay-demo-"))
            if args.demo
            else data_path()
        )
        Path(store).mkdir(mode=0o700, parents=True, exist_ok=True)
        s = http.supervisor = Supervisor(store, offline=args.demo)
        s.refresh()

        def scheduler():
            while not s.closed:
                time.sleep(1)
                s.tick()

        threading.Thread(target=scheduler, daemon=True).start()
        print("Relay Desk · " + url, flush=True)
        if args.open:
            webbrowser.open(url)
        try:
            http.serve_forever(poll_interval=0.3)
        except KeyboardInterrupt:
            pass
        finally:
            s.close()


if __name__ == "__main__":
    main()
