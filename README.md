# Sol–Grok Handoff

[中文](#中文) | [English](#english)

## 中文

`sol-grok-handoff` 是一个面向 Codex 的文件式交接技能，用于让 Sol 与 Grok 在不同会话中协作完成固定写入范围的开发任务：

- Grok 作为 `[W]` 实现者；
- Sol 作为 `[S]` 独立审核者；
- 使用 `.agent-handoffs/NEXT.md` 记录下一位执行者；
- 使用 `TASK.md`、`GROK-HANDOFF.md` 和 `SOL-REVIEW.md` 持久化任务、实现证据和审核结论；
- 新会话只需说“继续”，即可从文件恢复上下文；
- 附带 CLI、模板、协议说明和自动化测试。

### 安装

PowerShell：

```powershell
git clone https://github.com/jhyStone/sol-grok-handoff.git "$env:USERPROFILE\.codex\skills\sol-grok-handoff"
```

macOS / Linux：

```bash
git clone https://github.com/jhyStone/sol-grok-handoff.git "${CODEX_HOME:-$HOME/.codex}/skills/sol-grok-handoff"
```

重新启动 Codex 或开启新会话，让技能被重新发现。

### 初始化交接包

```powershell
python scripts/handoff.py init `
  --repo PATH_TO_REPO `
  --package PACKAGE_ID `
  --openspec RELATIVE_SPEC_PATH `
  --objective "Single bounded objective"
```

确保项目中的交接目录不会进入 Git：

```gitignore
.agent-handoffs/
```

查看当前路由：

```powershell
python scripts/handoff.py show --repo PATH_TO_REPO
```

检查交接文件：

```powershell
python scripts/handoff.py validate --repo PATH_TO_REPO
```

详细角色约束和状态流转见 [`SKILL.md`](SKILL.md) 与 [`references/protocol.md`](references/protocol.md)。

### 测试

```powershell
python -X utf8 -m unittest discover -s scripts -p "test_*.py" -v
```

### 安全边界

交接文件只记录变量名、脱敏标识、状态码和哈希。不要写入密码、OTP、JWT、Cookie、连接字符串、私钥或原始 HAR 内容。

## English

`sol-grok-handoff` is a file-based Codex skill for coordinating fixed-write-set development work between Sol and Grok across separate conversations.

- Grok acts as the `[W]` implementer.
- Sol acts as the independent `[S]` reviewer.
- `.agent-handoffs/NEXT.md` identifies the next actor.
- Structured task, implementation, and review documents preserve context.
- A fresh conversation can resume from the word `继续` (“continue”).
- The repository includes a CLI, templates, protocol documentation, and tests.

Install the repository into your Codex skills directory, start a new Codex session, initialize a handoff package with `scripts/handoff.py init`, and keep the generated `.agent-handoffs/` directory out of Git.

See [`SKILL.md`](SKILL.md) for the complete workflow.

## License

[MIT](LICENSE)
