# 本地 Clash + VS Code Remote-SSH + 远程服务器 Codex 工作流

## 目标

本项目记录一次完整配置过程：本地电脑运行 Clash，VS Code 通过 Remote-SSH 登录远程 Linux 服务器，服务器上的 Codex CLI 和 VS Code Codex 插件通过 SSH 远程端口转发使用本地代理，从而在服务器环境中稳定使用 Codex。

最终效果：

- 本地电脑保持 Clash 正常运行，代理地址为 `127.0.0.1:7890`。
- VS Code 可以通过 `server-codex-example` 登录远程服务器。
- 远程服务器可以运行 `codex`。
- 远程 VS Code 窗口可以使用 Codex 插件。
- 服务器不需要单独安装 Clash，也不需要暴露额外公网代理端口。

## 架构说明

链路如下：

```text
本地电脑
  Clash: 127.0.0.1:7890
        ^
        |
SSH RemoteForward
        |
        v
远程服务器
  127.0.0.1:9999 -> 本地 127.0.0.1:7890
  Codex CLI / VS Code Codex 插件
```

关键点是 SSH 的 `RemoteForward`：

```sshconfig
RemoteForward 9999 127.0.0.1:7890
```

含义是：在远程服务器上监听 `127.0.0.1:9999`，所有发到这个端口的请求，通过 SSH 隧道转发到本地电脑的 `127.0.0.1:7890`。因此服务器上的 Codex 只需要把代理设置成 `http://127.0.0.1:9999`。

## 环境约定

本次配置使用的环境：

| 项目 | 值 |
| --- | --- |
| 本地系统 | Windows + WSL |
| 本地代理 | Clash，监听 `127.0.0.1:7890` |
| 远程服务器 | Ubuntu Linux |
| 远程账号 | `remoteuser@203.0.113.10` |
| SSH 别名 | `server-codex-example` |
| 远程代理端口 | `9999` |
| Codex CLI | npm 安装的 `@openai/codex` |
| VS Code 扩展 | Remote-SSH、Codex/OpenAI 扩展 |

实际使用时，只需要替换服务器地址、用户名和本地代理端口。

## 步骤 1：确认本地 Clash 代理

先确认 Clash 在本机监听：

```bash
curl -I -x http://127.0.0.1:7890 https://openai.com
```

如果本地系统是 Windows，而命令在 WSL 中运行，需要确认 WSL 里的 `127.0.0.1:7890` 能访问到 Windows Clash。大多数新版 WSL 可以直接访问；如果不行，需要在 Clash 中允许 LAN 或改用 Windows 主机 IP。

## 步骤 2：生成专用 SSH 密钥

建议为 Codex/远程服务器单独准备一把密钥：

```bash
ssh-keygen -t ed25519 -N '' -f ~/.ssh/id_ed25519_codex_remote -C 'codex-remote-workflow'
```

生成后会得到：

```text
~/.ssh/id_ed25519_codex_remote
~/.ssh/id_ed25519_codex_remote.pub
```

私钥不要上传到 GitHub，不要发给别人。

## 步骤 3：配置本机 SSH

在 `~/.ssh/config` 加入：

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

检查解析结果：

```bash
ssh -G server-codex-example | sed -n '/^hostname /p;/^user /p;/^remoteforward /p'
```

应能看到：

```text
user remoteuser
hostname 203.0.113.10
remoteforward 9999 [127.0.0.1]:7890
```

## 步骤 4：安装公钥到服务器

运行：

```bash
ssh-copy-id -i ~/.ssh/id_ed25519_codex_remote.pub server-codex-example
```

输入服务器账号密码后，测试免密登录：

```bash
ssh server-codex-example 'echo SSH_OK && hostname'
```

看到 `SSH_OK` 即说明 SSH 登录已通。

## 步骤 5：确认远程代理转发生效

连接服务器后测试：

```bash
ssh server-codex-example
curl -I -x http://127.0.0.1:9999 https://nodejs.org
```

如果返回 HTTP 响应，说明远程服务器已经可以通过本地 Clash 访问外网。

也可以查看出口地区：

```bash
curl -fsS -x http://127.0.0.1:9999 https://ipinfo.io/json
```

注意：出口地区由本地 Clash 当前节点决定，不由远程服务器所在地决定。

## 步骤 6：在服务器用户目录安装 Node.js

如果服务器没有 Node.js，可以安装到用户目录，不需要 sudo：

```bash
NODE_VERSION=v24.15.0
NODE_DIR="$HOME/.local/node-$NODE_VERSION-linux-x64"
mkdir -p "$HOME/.local/src" "$HOME/.local/bin"
cd "$HOME/.local/src"

curl -fsSLO "https://nodejs.org/dist/$NODE_VERSION/node-$NODE_VERSION-linux-x64.tar.xz"
tar -xJf "node-$NODE_VERSION-linux-x64.tar.xz" -C "$HOME/.local"

ln -sfn "$NODE_DIR" "$HOME/.local/node"
ln -sfn "$HOME/.local/node/bin/node" "$HOME/.local/bin/node"
ln -sfn "$HOME/.local/node/bin/npm" "$HOME/.local/bin/npm"
```

把路径写入 `~/.bashrc`：

```bash
cat >> ~/.bashrc <<'EOF'

# Codex CLI user PATH
export PATH="$HOME/.local/bin:$HOME/.local/node/bin:$PATH"
EOF
```

重新进入 shell 后检查：

```bash
node --version
npm --version
```

## 步骤 7：安装 Codex CLI

在服务器上运行：

```bash
export HTTP_PROXY=http://127.0.0.1:9999
export HTTPS_PROXY=http://127.0.0.1:9999
export ALL_PROXY=http://127.0.0.1:9999

npm install -g @openai/codex
codex --version
```

本次配置中远程服务器安装后显示：

```text
codex-cli 0.134.0
```

版本号会随官方发布变化，不必强求完全一致。

## 步骤 8：让服务器 shell 自动使用代理

为了让每次 SSH 登录后自动设置代理，可以在远程服务器的 `~/.bashrc` 加入：

```bash
# Codex SSH proxy
if timeout 0.2 bash -c '</dev/tcp/127.0.0.1/9999' 2>/dev/null; then
  export HTTP_PROXY="http://127.0.0.1:9999"
  export HTTPS_PROXY="http://127.0.0.1:9999"
  export ALL_PROXY="http://127.0.0.1:9999"
  export NO_PROXY="localhost,127.0.0.1,::1"
fi
```

这个写法会先检测远程 `9999` 端口是否存在，只有 SSH 转发已经建立时才导出代理变量，避免在普通登录或转发失败时污染环境。

检查：

```bash
bash -ic 'env | grep -E "^(HTTP_PROXY|HTTPS_PROXY|ALL_PROXY|NO_PROXY)=" | sort'
```

## 步骤 9：登录 Codex

在服务器上运行：

```bash
codex login --device-auth
```

终端会显示一个网页地址和一次性设备码。用浏览器打开页面，登录 ChatGPT/OpenAI 账号并输入设备码。

如果提示需要先启用 device code authorization，需要到 ChatGPT 安全设置中开启 Codex 的设备代码授权，然后重新运行：

```bash
codex login --device-auth
```

检查登录状态：

```bash
codex login status
```

成功后即可在服务器上运行：

```bash
codex
```

## 步骤 10：配置 VS Code Remote-SSH

本次环境里，VS Code 是 Windows 版，从 WSL 调用。因此有两个 SSH 配置位置：

| 场景 | 配置文件 |
| --- | --- |
| WSL 终端里的 `ssh` | `~/.ssh/config` |
| Windows VS Code Remote-SSH | `C:\Users\YourName\.ssh\config` |

如果 VS Code Remote-SSH 读取的是 Windows 配置，需要把同样的 host alias 写到 Windows 侧：

```sshconfig
Host server-codex-example
  HostName 203.0.113.10
  User remoteuser
  IdentityFile C:/Users/YourName/.ssh/id_ed25519_codex_remote
  IdentitiesOnly yes
  RemoteForward 9999 127.0.0.1:7890
  ServerAliveInterval 60
  ServerAliveCountMax 3
```

同时把私钥复制到 Windows 用户 `.ssh`：

```bash
cp ~/.ssh/id_ed25519_codex_remote /mnt/c/Users/YourName/.ssh/id_ed25519_codex_remote
cp ~/.ssh/id_ed25519_codex_remote.pub /mnt/c/Users/YourName/.ssh/id_ed25519_codex_remote.pub
```

测试 Windows OpenSSH：

```bash
/mnt/c/Windows/System32/OpenSSH/ssh.exe server-codex-example "echo SSH_OK && hostname"
```

## 步骤 11：安装 VS Code 扩展

本机 VS Code 需要：

- Remote-SSH：`ms-vscode-remote.remote-ssh`
- Codex/OpenAI 扩展：`openai.chatgpt`

可以用命令安装：

```bash
code --install-extension ms-vscode-remote.remote-ssh
code --install-extension openai.chatgpt
```

然后在 VS Code 中：

1. 点击左下角远程连接按钮。
2. 选择 `Connect to Host...`。
3. 选择 `server-codex-example`。
4. 打开远程文件夹，例如 `~`。
5. 在远程窗口中打开 Codex 插件面板，或在终端运行 `codex`。

也可以直接启动：

```bash
code --remote ssh-remote+server-codex-example ~
```

## 常见问题

### 1. remote port forwarding failed for listen port 9999

含义：远程服务器的 `9999` 端口已经被占用。常见原因是已经有一个 SSH 会话建立了同样的 `RemoteForward`。

处理方式：

- 关闭其它 `ssh server-codex-example` 终端后重连。
- 或者换一个远程端口，例如 `RemoteForward 19999 127.0.0.1:7890`，并把远程代理变量改成 `127.0.0.1:19999`。

### 2. Codex 登录时出现 403 Forbidden: Country, region, or territory not supported

这不是 SSH 或 Codex 安装问题，而是 OpenAI 登录或 token exchange 阶段的地区限制。

排查：

```bash
curl -fsS -x http://127.0.0.1:9999 https://ipinfo.io/json
```

确认出口地区是否为受支持地区。也要确认浏览器端完成 device code 授权时使用的网络同样可用。

### 3. VS Code 可以连服务器，但 Codex 插件无法联网

检查远程 VS Code 终端：

```bash
env | grep -E '^(HTTP_PROXY|HTTPS_PROXY|ALL_PROXY)='
curl -I https://nodejs.org
```

如果没有代理变量，说明 VS Code 启动的远程 shell 没有加载 `~/.bashrc`，可以在 VS Code 远程终端中手动运行：

```bash
export HTTP_PROXY=http://127.0.0.1:9999
export HTTPS_PROXY=http://127.0.0.1:9999
export ALL_PROXY=http://127.0.0.1:9999
```

### 4. WSL 里 SSH 能连，但 VS Code 连不上

VS Code Remote-SSH 多数情况下使用 Windows 侧 OpenSSH，因此要检查：

```text
C:\Users\YourName\.ssh\config
C:\Users\YourName\.ssh\id_ed25519_codex_remote
```

不要只改 WSL 的 `~/.ssh/config`。

## 安全注意事项

- 不要把 SSH 私钥提交到 GitHub。
- 不要把 OpenAI API key 写进 README、脚本或 shell 历史。
- `RemoteForward 9999 127.0.0.1:7890` 默认只在服务器本机使用，不会向公网开放代理端口。
- 如果改成 `GatewayPorts yes` 或监听 `0.0.0.0`，会带来代理暴露风险，不建议这样做。
- 如果多人共用服务器，建议使用不容易冲突的远程端口，例如 `19999`。

## 验收清单

- `ssh server-codex-example` 可以免密登录。
- 服务器上 `curl -I -x http://127.0.0.1:9999 https://nodejs.org` 有响应。
- 服务器上 `codex --version` 有输出。
- `codex login status` 显示已登录。
- VS Code Remote-SSH 可以连接 `server-codex-example`。
- 远程 VS Code 终端里 `codex` 可运行。
- Codex 插件在远程窗口中可用。

## 一句话总结

这个方案的本质是：用 SSH 把远程服务器的本地端口反向转发到本地 Clash，让服务器上的 Codex 认为自己正在使用 `127.0.0.1` 代理，从而把网络能力交给本地电脑处理。

