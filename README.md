<p align="center">
  <img src="docs/assets/cover.svg" width="100%" alt="Relay Desk · Claude Code 与 Codex 的任务接力台，作者 nsdd6666-crypt">
</p>

<p align="center">
  <strong>中文</strong>　·　<a href="README.en.md">English</a>　·　<a href="https://github.com/nsdd6666-crypt/relay-desk/releases/latest">下载</a>　·　<a href="docs/guide.md">使用指南</a>　·　<a href="CITATION.cff">引用</a>
</p>

<p align="center">
  <a href="https://github.com/nsdd6666-crypt/relay-desk/actions/workflows/tests.yml"><img alt="离线测试" src="https://github.com/nsdd6666-crypt/relay-desk/actions/workflows/tests.yml/badge.svg"></a>
  <img alt="Python 3.11 或以上" src="https://img.shields.io/badge/Python-3.11%2B-4B66B0?style=flat">
  <a href="LICENSE"><img alt="MIT" src="https://img.shields.io/badge/license-MIT-6A53DC?style=flat"></a>
</p>

**Relay Desk** 是一个本地运行的 AI 任务管理器。Claude Code 或 Codex 执行到一半用完额度时，它可以把**原始目标、后续决定、验收标准和最近进度**交给另一方。你可以逐轮查看实际输入，决定从哪里继续，以及什么时候算完成。

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/dark.png">
  <img alt="离线演练中，Claude Code 整理报告后退出，Codex 接手核对 150 项用例" src="docs/assets/light.png" width="100%">
</picture>

## 先试一次接力

安装 Python 3.11 或以上版本，下载源码并解压。在项目目录运行以下命令。演练无需账号、API 密钥或第三方 Python 包。

```sh
python app.py --demo --open
```

浏览器会打开 [离线演练](http://127.0.0.1:17839/)。点 **选择演练**，试试单方额度耗尽、双方耗尽、临时限流和进程中断。点击 **查看交接包**，可以核对第二个进程收到了哪些进度。退出服务会清除演练数据。

## 接入自己的项目

```sh
python app.py --open
```

Windows 也可以双击 `start.cmd`。系统使用 `python3` 命令时，将上面的 `python` 换成 `python3`。

1. 在 [工作台](http://127.0.0.1:17838/) 检查两个客户端的登录状态。真实任务需要在本机安装并登录所用的 [Codex CLI](https://github.com/openai/codex) 和 [Claude Code](https://code.claude.com/docs/en/overview)。
2. **新建任务**，选一个可信目录，写下目标、约束和验收标准。默认只读。已有项目可以在根目录放置 `STATE.md` 记录进度。
3. 在 **预览并启动** 中核对输入。开启自动接力后，两家服务都可能收到任务和项目资料。请移除机密内容，确认授权后再启动。
4. 要改变要求，点 **追加决定**。当前进程会停止，新决定留在下一个版本中。交付后可以请另一模型只读复核，最终由你确认完成。

| 遇到的情况 | 接力台如何处理 |
| --- | --- |
| 客户端明确报告额度耗尽 | 旧进程退出后，在授权范围内换模型。同一项目只允许一个受管执行者。 |
| 普通 429、身份失效、网络故障、写入未确认 | 暂停并保留进度，由你核实后继续。 |
| 两方均已耗尽 | 默认等待人工处理。若你已开启重试并且有可靠的重置时间，到时只再试一次。 |
| 原始目标很长或多次修改过要求 | 每轮都保留原文和决定顺序。超出交接长度上限时暂停。 |

> [!IMPORTANT]
> 接力台只管理从这里启动的任务，不能接管已有聊天。真实任务使用各自客户端的额度。任务输入和答复以明文保存到本机用户数据目录。离线测试覆盖模拟交接，真实服务的故障信号会随客户端版本而变化。

[工作原理与数据边界](docs/guide.md) · [本地测试与贡献](CONTRIBUTING.md) · [设计参考](docs/guide.md#设计参考)

## 作者与引用

由 [@nsdd6666-crypt](https://github.com/nsdd6666-crypt) 创建，采用 [MIT 许可证](LICENSE)。分发软件副本或实质性部分时请保留版权和许可声明。如果你用它做了项目、工具或教程，欢迎链接回本仓库。GitHub 的 **Cite this repository** 可生成引用。
