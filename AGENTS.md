# AGENTS.md

- 本仓库是 `cn-vpn-proxy-optimizer` Skill 的唯一真源（SSOT）。
- 本机维护环境下 AGY / Claude Code / Codex 均通过 symlink 直接指向本仓库，修改即生效；**禁止在本机开发会话中拷贝多副本或覆盖软链**。
- 禁止在 `~/.gemini/antigravity/scratch/` 或其他目录另建本 Skill 副本。
- 任何对 `install.sh` 的修改必须保留同源保护（`[ "$target" -ef "$SRC_DIR" ]`）与 `--link` 模式，严禁引入软链穿透删除风险。
