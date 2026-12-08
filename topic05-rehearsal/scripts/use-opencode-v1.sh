#!/usr/bin/env bash
# [VERIFY] Use only if `opencode --version` reports 1.x. Swaps in the V1-format config and agents.
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p .opencode/v2-backup && cp -n .opencode/agents/*.md .opencode/v2-backup/
cp compat/opencode-v1/agents/*.md .opencode/agents/
cp compat/opencode-v1/opencode.json ./opencode.json && mv opencode.jsonc .opencode/v2-backup/opencode.jsonc.inactive
echo "Switched to OpenCode V1 format. Skills and commands are shared and unchanged."
