<p align="center">
  <img src="docs/assets/cover.svg" width="100%" alt="Relay Desk by nsdd6666-crypt">
</p>

<p align="center">
  <a href="README.md">中文</a>　·　<strong>English</strong>　·　<a href="https://github.com/nsdd6666-crypt/relay-desk/releases/latest">Download</a>　·　<a href="CONTRIBUTING.md">Contribute</a>　·　<a href="CITATION.cff">Cite</a>
</p>

**Relay Desk** is a local dashboard for handing off work between Claude Code and Codex. When one CLI reports an exhausted quota, the other can pick up the original goal, later decisions, acceptance criteria and last checkpoint. You can inspect the actual input for each run and decide when the work is done.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/dark.png">
  <img src="docs/assets/light.png" alt="Offline handoff between simulated Claude Code and Codex workers" width="100%">
</picture>

## Try the offline demo

Download and extract the source. Run this command in the project directory with Python 3.11 or newer. The dashboard is currently in Simplified Chinese. The demo needs no account, API key or third-party Python dependency.

```sh
python app.py --demo --open
```

The [demo dashboard](http://127.0.0.1:17839/) uses two local processes and temporary storage. **选择演练** selects a quota failure, both quotas exhausted, a transient rate limit or a crash. **查看交接包** shows the input passed to the latest process. Shut down the service with the power button to remove the temporary data.

## Use your own clients

Install and sign in to [Codex CLI](https://github.com/openai/codex) and [Claude Code](https://code.claude.com/docs/en/overview) for two-way handoffs. Use `python3` if that is the name of your interpreter. On Windows, `start.cmd` also starts the standard dashboard.

```sh
python app.py --open
```

1. Open the [standard dashboard](http://127.0.0.1:17838/). Check the CLI status under **模型接入**. If browser-based sign-in is unavailable, sign in from a terminal and refresh.
2. **新建任务** creates a draft. Choose a trusted directory and record your goal, constraints and acceptance criteria. The default permission is read-only.
3. **预览并启动** shows the prompt and permission scope. Enabling automatic handoff authorizes both providers to process relevant project material. Each new run reads the current `STATE.md` if present, plus `HANDOFF.md` if selected.
4. **追加决定** stops the current run and appends a revision. Verify the files before resuming. **交叉复核** requests a read-only review from the other CLI. **确认完成** accepts the result.

The supervisor waits for the previous process to exit before starting another. A generic HTTP 429, a crash or an unconfirmed write pauses execution. When both providers are out of quota, an optional one-time retry needs a known reset time. The original instructions are preserved across revisions. Oversized inputs stop the run.

## Data and limitations

- Standard mode stores prompts and responses in an unencrypted SQLite database under `%LOCALAPPDATA%\RelayDesk` on Windows or `$XDG_DATA_HOME/relay-desk` on Unix, falling back to `~/.local/share/relay-desk`. The HTTP server binds to IPv4 loopback. Use it on a trusted single-user machine.
- Real CLI calls consume your own quota. Review the project and remove secrets before authorizing. CLI tools may read more files than those shown in the input preview. A process stop cannot undo earlier writes.
- Only tasks launched here are managed. Other chat sessions and external processes are outside its control. Tests use synthetic CLI events. Actual provider behavior depends on your installed CLI versions.
- See the [technical guide and prior art](docs/guide.md) in Chinese or [run the offline tests](CONTRIBUTING.md).

Created by [@nsdd6666-crypt](https://github.com/nsdd6666-crypt). Distributed under the [MIT License](LICENSE). Please retain the copyright and permission notice in copies or substantial portions. If you build on Relay Desk, a link back or [citation](CITATION.cff) is appreciated.
