# Codex Remote Workflow

把本地电脑的 Clash 代理、VS Code Remote-SSH、远程 Linux 服务器和 Codex CLI/插件串起来，实现“在服务器上使用 Codex，但网络出口走本地可用代理”的工作流。

![Codex Remote Workflow poster](assets/poster.png)

## 适用场景

- 本地电脑可以访问 OpenAI/ChatGPT，但远程服务器无法直接访问。
- 希望在 VS Code 远程窗口中编辑服务器文件，并使用 Codex 插件或 Codex CLI。
- 希望复用本地 Clash 的 `127.0.0.1:7890` 代理，而不是在服务器上单独配置代理软件。

## 核心方案

通过 SSH RemoteForward 把服务器上的 `127.0.0.1:9999` 转发到本地电脑的 `127.0.0.1:7890`：

```sshconfig
Host server-codex-example
    HostName 203.0.113.10
    User remoteuser
    IdentityFile ~/.ssh/id_ed25519_codex_remote
    IdentitiesOnly yes
    RemoteForward 9999 127.0.0.1:7890
    ServerAliveInterval 60
    ServerAliveCountMax 3
```

远程服务器上的 Codex 只需要使用：

```bash
export HTTP_PROXY=http://127.0.0.1:9999
export HTTPS_PROXY=http://127.0.0.1:9999
export ALL_PROXY=http://127.0.0.1:9999
```

## 文档

- 详细 PDF：[docs/codex_remote_workflow.pdf](docs/codex_remote_workflow.pdf)
- Markdown 源文档：[docs/guide.md](docs/guide.md)
- PDF 生成脚本：[scripts/build_pdf.py](scripts/build_pdf.py)

## 快速使用

1. 确认本地 Clash 代理监听 `127.0.0.1:7890`。
2. 配置 SSH host alias，并加入 `RemoteForward 9999 127.0.0.1:7890`。
3. 用 `ssh-copy-id` 把本地公钥安装到服务器。
4. 在服务器用户目录安装 Node.js 和 Codex CLI。
5. 在远端 shell 中设置代理环境变量。
6. 运行 `codex login --device-auth` 完成登录。
7. 在 VS Code 中用 Remote-SSH 连接同一个 host alias。
8. 在远程 VS Code 窗口中使用 Codex 插件或终端里的 `codex`。

## 本项目包含

- 一份可直接分享的 PDF 教程。
- 一张用于介绍页的海报图。
- 可复用的 SSH、shell、VS Code 配置说明。
- 常见问题排查：端口占用、设备码登录、地域限制、Windows/WSL 双 SSH 配置。

