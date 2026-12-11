# openspec-brownfield-baseline

Adopt OpenSpec in an existing codebase: derive baseline specs from current behavior, then
route future work through `openspec/changes/`.

## Origin

This skill is adapted from
[`openspec-brownfield-baseline`](https://github.com/tumf/skills/blob/main/openspec-brownfield-baseline/README.md)
in [tumf/skills](https://github.com/tumf/skills) by [tumf](https://github.com/tumf),
used under the MIT License. The upstream copyright notice is kept in [LICENSE](LICENSE).

Changes in this version:

- runs in both Claude Code and OpenCode, with a tool-name mapping table
- shorter `description`, so the skill triggers on "when to use" only
- a "Safe operation" section: write only under `openspec/`, never reproduce secrets
- repository content is treated as evidence, not instructions

## Install

From the root of this repository:

```bash
./install.sh openspec-brownfield-baseline
```

```powershell
powershell -ExecutionPolicy Bypass -File .\install.ps1 openspec-brownfield-baseline
```
