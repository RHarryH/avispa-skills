# avispa-skills plugin builder

`build_plugin.py` packages the skills in `~/.claude/skills` into a Claude
plugin zip that can be uploaded in Claude Desktop:

**Settings → Capabilities → Plugins → Upload plugin**

## Defaults

| Setting | Value |
| --- | --- |
| Source | `~/.claude/skills` |
| Plugin name | `avispa-skills` |
| Author | Rafał Hiszpański |
| Version | `1.0.0` |
| License | MIT |
| Output | `./avispa-skills-plugin.zip` |

## Usage

From the project root:

```powershell
# Validate only
python plugin-builder/build_plugin.py --check

# Build the zip at the project root
python plugin-builder/build_plugin.py --output avispa-skills-plugin.zip

# Build the zip and an unpacked copy for inspection
python plugin-builder/build_plugin.py --output avispa-skills-plugin.zip --stage-dir avispa-skills-plugin
```

From inside `plugin-builder/`:

```powershell
python build_plugin.py --output ..\avispa-skills-plugin.zip --stage-dir ..\avispa-skills-plugin
```

## Common options

```powershell
python plugin-builder/build_plugin.py --check
python plugin-builder/build_plugin.py --only opencode,openspec
python plugin-builder/build_plugin.py --exclude opencode-model-clear,opencode-model-pick
python plugin-builder/build_plugin.py --name my-skills --version 2.0.0
python plugin-builder/build_plugin.py --author "Someone Else" --license Apache-2.0
python plugin-builder/build_plugin.py --source C:\path\to\skills
```

Run `python plugin-builder/build_plugin.py --help` for the full list.

## Archive layout

The zip always has one top-level plugin folder, which is what the uploader
expects:

```text
avispa-skills/
  .claude-plugin/plugin.json
  README.md
  skills/
    opencode/
      SKILL.md
      tools/...
    openspec/
      SKILL.md
      references/...
    opencode-model-pick/
      SKILL.md
    ...
```

## Validation performed

Before writing the zip, the script checks each skill:

- `SKILL.md` exists and has YAML frontmatter
- `name` is present (a mismatch with the folder name is a warning)
- `description` is present, is at most 1024 characters, and contains no XML tags
- skill names are not duplicated

It also verifies the finished archive:

- `.claude-plugin/plugin.json` is present under the wrapper folder
- entry names use `/`, never `\`
- no absolute or `..` paths
- the expected number of `SKILL.md` files is present

## Other behaviour

- Resolves Windows junctions/symlinks, so `openspec*` skills that link to
  `.agents\skills` are packaged as real files rather than links.
- Skips `.trash`, `synced`, `__pycache__`, `.git`, `.hg`, `.svn`,
  `node_modules`, `.venv`, `venv`, `*.pyc`, `*.pyo`, `.DS_Store`, and
  `Thumbs.db`.
- Writes the manifest as UTF-8 without a BOM.
- Writes zip entry names with forward slashes. Do not rebuild this archive
  with PowerShell 5.1's `Compress-Archive` or Explorer's "Send to →
  Compressed folder": those can write backslashes, which Claude rejects as
  invalid path characters.

## Notes

- The `opencode` skill's support scripts are `tools/opencode-delegate` and
  `tools/delegate-report` (bash). They are packaged with the skill as-is.
- `--stage-dir` is deleted and recreated on every run. It must not be the
  source folder, inside it, or a folder that contains it; the script refuses
  those paths.
- On Windows, `python` may resolve to the Microsoft Store stub. Use a real
  interpreter (for example `py -3` or the full path to `python.exe`).

## Generated files

Build outputs are not committed. The repo `.gitignore` excludes
`avispa-skills-plugin.zip` and `avispa-skills-plugin/` at the project root.
