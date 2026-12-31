# Contributing to Relay Desk

Start from a clean checkout with Python 3.11 or newer. No model login or third-party Python package is needed for these checks.

```sh
python -B -X utf8 -m unittest -v
python app.py --demo --open
```

The tests exercise simulated CLI processes, SQLite state, handoff integrity and permission boundaries. The browser demo runs on loopback port 17839. Use the sidebar power button to close it. For frontend edits, run `node --check web/app.js` and inspect the demo in both themes.

## Before opening a pull request

- Keep the execution permission scope unchanged on handoff. Never treat missing state, a denied edit or a generic rate limit as approval to rerun.
- For changes to client adapters, include a synthetic event and a regression test. Cover a successful run as well as the failure case.
- Use fictional project data in screenshots and bug reports. Never post raw prompts, private paths, account information, session logs, credentials or SQLite files.
- State which platforms you checked and whether you used the offline simulators or a real client.

Contributions are welcome in English or Chinese. Please keep the [MIT license](LICENSE) and the attribution to [@nsdd6666-crypt](https://github.com/nsdd6666-crypt) intact.

欢迎使用中文或英文提交问题和改进。复现问题时请使用虚构数据，仅展示必要的配置与错误类别。
