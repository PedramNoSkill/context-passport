# Context Passport

**切换 AI 编程工具，不必从头解释。**

[![CI](https://github.com/PedramNoSkill/context-passport/actions/workflows/ci.yml/badge.svg)](https://github.com/PedramNoSkill/context-passport/actions/workflows/ci.yml)
[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/license-MIT-3ccfa0)](LICENSE)

[English](README.md) · [简体中文](README.zh-CN.md) · [Русский](README.ru.md) · [隐私模型](docs/PRIVACY.md) · [格式说明](docs/FORMATS.md)

<p align="center">
  <img src="docs/assets/review-preview.png" alt="Context Passport 离线 HTML 审查页预览" width="900">
</p>

Context Passport 将你的 Claude Code、Codex、Claude 网页版、ChatGPT 或 Markdown 对话整理成可审查的工作交接包：目标、决策、已完成事项、阻碍、下一步、记录中的测试退出码，以及可选的 Git 快照——每一条都附带原始消息引用。

运行时完全离线，**零第三方依赖**（仅使用 Python 标准库），无需 API Key、账号或云服务。

## 快速开始

需要 Python 3.10+（仅在使用 `--repo` 采集 Git 状态时需要 Git）。

```bash
pip install "git+https://github.com/PedramNoSkill/context-passport.git"
passport demo --out ./passport-demo
```

用浏览器打开 `passport-demo/review.html` 即可离线预览。

### 一条命令交接最近的本地会话

```bash
# 查看最近的本地 Claude Code / Codex 会话（仅按需扫描元数据）
passport sessions

# 打包最新的 Claude Code 会话 + 当前 Git 变更，生成给 Codex 的交接并复制到剪贴板
passport create --latest claude-code --repo . --target codex --out ./handoff --copy
```

或者明确指定任意导出文件：

```bash
passport create \
  --from ./session.jsonl \
  --repo ./my-project \
  --target cursor \
  --title "继续完成本地搜索" \
  --next "修复空结果提示，然后重新运行测试。" \
  --out ./my-passport
```

输出三个文件：

- `HANDOFF.md`：可直接粘贴或附加给 Claude、Codex、Cursor 或 Gemini。
- `review.html`：离线审查页面，支持搜索证据与查看 Git diff。
- `passport.json`：带版本和 Schema 校验的结构化交接数据。

```bash
passport inspect ./my-passport
passport prompt ./my-passport --target gemini --copy
passport conversations ./conversations.json
```

## v0.2 核心特性

- **按需本地会话发现：** `passport sessions` 与 `--latest` 可直接定位 `~/.claude/projects` 和 `~/.codex/sessions` 中的最新会话；不使用时绝不扫描主目录。
- **智能原句提取 + `--strict` 模式：** 除显式 `Goal:`、`Decision:`、`Done:`、`Next:`、`Blocked:`（及中文 `目标:`、`决定:`、`完成:`、`下一步:`、`阻塞:`）标签外，还能从普通对话和 Markdown 复选框中提取原句并保留证据引用；传入 `--strict` 可切回纯标签模式。
- **真实测试记录与口头声明分离：** 只有关联了工具调用与退出码的测试命令才会进入 Verification 区块。
- **只读 Git 快照与敏感信息脱敏：** 自动排除 `.env` / 私钥文件并脱敏常见 API Token；脱敏为尽力检测，分享前请查看输出文件，详见 [docs/PRIVACY.md](docs/PRIVACY.md)。

由 [PedramNoSkill](https://github.com/PedramNoSkill) 构建 · MIT 许可证。
