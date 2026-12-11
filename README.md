# avispa-skills

![MIT License](https://img.shields.io/badge/license-MIT-blue.svg)

A collection of agent skills for [Claude Code](https://claude.ai/code) and [OpenCode](https://opencode.ai).

## Skills

| Skill | What it does |
|-------|--------------|
| [`opencode`](skills/opencode/SKILL.md) | `/opencode <instruction>`: Claude orchestrates, OpenCode codes, you review the diff |
| [`opencodeon`](skills/opencodeon/SKILL.md) | Turn auto-delegate mode on |
| [`opencodeoff`](skills/opencodeoff/SKILL.md) | Turn auto-delegate mode off |
| [`opencodestatus`](skills/opencodestatus/SKILL.md) | Show whether auto-delegate mode is on |
| [`opencode-model-pick`](skills/opencode-model-pick/SKILL.md) | Override the model used for delegation |
| [`opencode-model-clear`](skills/opencode-model-clear/SKILL.md) | Return to the default model |
| [`openspec-brownfield-baseline`](skills/openspec-brownfield-baseline/README.md) | Derive an OpenSpec baseline from an existing codebase. Adapted from [tumf/skills](https://github.com/tumf/skills/blob/main/openspec-brownfield-baseline/README.md) |
| [`writing-spring-tests`](skills/writing-spring-tests/SKILL.md) | Rules for JUnit, Mockito and AssertJ tests in Spring Boot projects |

## Layout

```
skills/
  <name>/SKILL.md      one folder per skill
  opencode/tools/      helper scripts used by the opencode skill
install.sh             installer for Linux, macOS, WSL, Git Bash
install.ps1            installer for Windows PowerShell
plugin-builder/        packages the skills into a Claude plugin zip (see below)
```

## Plugin packaging

`plugin-builder/build_plugin.py` turns a skills folder into a Claude plugin zip that can be
uploaded in Claude Desktop (**Settings → Capabilities → Plugins → Upload plugin**). It
validates each `SKILL.md` first, then verifies the finished archive. Details and options
are in [plugin-builder/README.md](plugin-builder/README.md).

```powershell
py -3 plugin-builder\build_plugin.py --check
py -3 plugin-builder\build_plugin.py --source skills --output avispa-skills-plugin.zip
```

Generated zips and unpacked copies at the project root are git-ignored.

## Installation

```bash
git clone https://github.com/RHarryH/avispa-skills.git
cd avispa-skills
```

Linux, macOS, WSL or Git Bash:

```bash
./install.sh                          # every skill
./install.sh writing-spring-tests     # only the ones you name
```

Windows PowerShell:

```powershell
powershell -ExecutionPolicy Bypass -File .\install.ps1
```

```powershell
powershell -ExecutionPolicy Bypass -File .\install.ps1 writing-spring-tests
```

Skills are copied to `~/.claude/skills/<name>/`. To install elsewhere, set `SKILLS_DIR`
for `install.sh` or pass `-SkillsDir` to `install.ps1`. The `opencode` skill expects the
default location.

To update, run `git pull` and then the installer again.

## OpenCode delegation

When you type `/opencode <instruction>` in Claude Code, the skill:

1. splits the task into atomic sub-tasks if needed
2. writes a self-contained prompt for OpenCode
3. runs `opencode-delegate`, which launches OpenCode CLI non-interactively
4. streams `[read]`, `[edit]`, `[write]`, `[search]`, `[shell]` and `[opencode]` events
5. syntax-checks the changed files and prints the git diff summary
6. appends a JSON entry (tokens, cost, duration, exit code) to `~/.local/share/delegate-runs.jsonl`

### Requirements

- OpenCode CLI **v2** (v1 is rejected). `--auto` is always passed, so every tool call is auto-approved. Review the diff.
- bash (on Windows: Git Bash or WSL)
- `python3` and GNU `timeout` (macOS: `brew install coreutils`)
- a git repository to work in

### Verify

```bash
opencode --version
~/.claude/skills/opencode/tools/opencode-delegate /path/to/repo "Say hello in one sentence." 60
```

### Auto-delegate mode

`/opencodeon`, `/opencodeoff` and `/opencodestatus` toggle and report a flag file. To make
Claude act on it, add this to `~/.claude/CLAUDE.md`:

```markdown
# opencode auto-mode
At the start of every user request that involves writing, editing, or fixing code:
1. Run `test -f ~/.local/share/opencode-auto.flag` (silent, no output to user).
2. If the flag exists → invoke the `opencode` skill as if the user had typed `/opencode <their full instruction>`. Do NOT ask first.
3. If the flag is absent → proceed normally.
```

### Models and cost

The default model is `opencode/deepseek-v4.1-flash-free` (free, may queue at peak times).
Change it with `/opencode-model-pick <model>`. OpenCode's tool calls use OpenCode tokens,
not Claude tokens.

### Run report

```bash
~/.claude/skills/opencode/tools/delegate-report            # full report
~/.claude/skills/opencode/tools/delegate-report --since 7  # last 7 days
~/.claude/skills/opencode/tools/delegate-report --fails    # failures only
```

## Credits

- The OpenCode delegation skills started as [pcx-wave/opencode-skill](https://github.com/pcx-wave/opencode-skill) (MIT).
- `openspec-brownfield-baseline` is adapted from [tumf/skills](https://github.com/tumf/skills/blob/main/openspec-brownfield-baseline/README.md) (MIT, © tumf). See its [LICENSE](skills/openspec-brownfield-baseline/LICENSE).

## License

[MIT](LICENSE). Third-party parts keep their own copyright notices, listed under Credits.
