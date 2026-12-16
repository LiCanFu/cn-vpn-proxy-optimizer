#!/usr/bin/env bash
set -euo pipefail

SKILL_NAME="cn-vpn-proxy-optimizer"
SRC_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
MODE="copy"

usage() {
  echo "Usage: $0 [--copy | --link]" >&2
}

if [ $# -gt 1 ]; then
  usage
  exit 1
elif [ $# -eq 1 ]; then
  case "$1" in
    --link)
      MODE="link"
      ;;
    --copy)
      MODE="copy"
      ;;
    -h|--help)
      usage
      exit 0
      ;;
    *)
      echo "❌ 未知参数: $1" >&2
      usage
      exit 1
      ;;
  esac
fi

install_to() {
  local dest_root="$1"
  local label="$2"
  local target="$dest_root/$SKILL_NAME"

  if [ -e "$target" ] && [ "$target" -ef "$SRC_DIR" ]; then
    echo "✅ $label 已直接指向当前源码目录（跳过覆盖）: $target"
    return 0
  fi

  if [ "$MODE" = "link" ]; then
    mkdir -p "$dest_root"
    if [ -L "$target" ]; then
      rm -f "$target"
    elif [ -e "$target" ]; then
      rm -rf "${target:?}"
    fi
    ln -s "$SRC_DIR" "$target"
    chmod +x "$SRC_DIR/scripts/"*.py
    echo "✅ 已软链到 $label: $target -> $SRC_DIR"
    return 0
  fi

  if [ -L "$target" ]; then
    rm -f "$target"
  fi
  mkdir -p "$target"
  rm -rf "${target:?}/SKILL.md" "${target:?}/README.md" "${target:?}/scripts" "${target:?}/references"
  cp "$SRC_DIR/SKILL.md" "$SRC_DIR/README.md" "$target/"
  cp -R "$SRC_DIR/scripts" "$SRC_DIR/references" "$target/"
  chmod +x "$target/scripts/"*.py
  echo "✅ 已安装到 $label: $target"
}

INSTALLED=0

if [ -d "$HOME/.gemini" ]; then
  install_to "$HOME/.gemini/config/skills" "Antigravity (AGY)"
  INSTALLED=1
fi

if [ -d "$HOME/.claude" ]; then
  install_to "$HOME/.claude/skills" "Claude Code"
  INSTALLED=1
fi

if [ -d "$HOME/.codex" ]; then
  install_to "$HOME/.codex/skills" "Codex"
  INSTALLED=1
fi

if [ "$INSTALLED" -eq 0 ]; then
  install_to "$HOME/.gemini/config/skills" "Antigravity (AGY 默认路径)"
fi

echo ""
echo "🎉 安装完成！现在可以在 AI Agent 对话中直接输入："
echo "   「帮我检查并优化当前电脑的 Clash 与 VPN 分流配置」"
