#!/usr/bin/env python3
"""Build a Claude plugin zip from a directory of skills.

Defaults are set up for the local ``~/.claude/skills`` folder, but every
important value can be overridden from the command line.

The generated archive is structured so Claude Desktop recognises it:

    <plugin-name>/
      .claude-plugin/plugin.json
      README.md
      skills/<skill>/SKILL.md
      skills/<skill>/...

It also:

* dereferences junctions/symlinks in the skill folders,
* writes forward-slash entry names (never Windows backslashes),
* validates skill frontmatter before writing anything,
* refuses descriptions containing XML tags or longer than 1024 characters.

Usage:
    python build_plugin.py
    python build_plugin.py --output dist/avispa-skills-plugin.zip
    python build_plugin.py --only opencode,openspec --check
    python build_plugin.py --stage-dir build/avispa-skills
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import sys
import time
import zipfile
from pathlib import Path
from typing import Iterable

DEFAULT_SOURCE = Path.home() / ".claude" / "skills"
DEFAULT_NAME = "avispa-skills"
DEFAULT_AUTHOR = "Rafał Hiszpański"
DEFAULT_VERSION = "1.0.0"
DEFAULT_LICENSE = "MIT"

SKIP_DIR_NAMES = {".trash", "synced"}
SKIP_TREE_DIRS = {"__pycache__", ".git", ".hg", ".svn", "node_modules", ".venv", "venv"}
SKIP_FILE_NAMES = {".DS_Store", "Thumbs.db"}
SKIP_FILE_SUFFIXES = (".pyc", ".pyo")
FRONTMATTER_RE = re.compile(r"^---\s*\r?\n(.*?)\r?\n---", re.S)
DESCRIPTION_RE = re.compile(r"(?ms)^description:\s*(.*?)(?=^[A-Za-z0-9_-]+:|\Z)")
XML_TAG_RE = re.compile(r"<\s*/?\s*[A-Za-z][^>]*>")
PLUGIN_NAME_RE = re.compile(r"^[a-z0-9][a-z0-9-]*$")

MAX_DESCRIPTION_LEN = 1024


def parse_frontmatter(text: str) -> str | None:
    match = FRONTMATTER_RE.match(text)
    return match.group(1) if match else None


def frontmatter_description(frontmatter: str) -> str | None:
    match = DESCRIPTION_RE.search(frontmatter)
    if match is None:
        return None
    value = match.group(1)
    # Strip a YAML block scalar marker (">", "|", ">-", "|+", ...) and trim.
    value = re.sub(r"^[>|][+-]?\s*", "", value).strip()
    return value


def frontmatter_name(frontmatter: str) -> str | None:
    match = re.search(r"(?m)^name:\s*(.+?)\s*$", frontmatter)
    if match is None:
        return None
    return match.group(1).strip().strip("'\"")


def detect_skills(source: Path, only: set[str] | None, exclude: set[str]) -> tuple[list[Path], list[str]]:
    """Return skill directories and skip messages."""
    if not source.is_dir():
        raise SystemExit(f"Skills directory not found: {source}")

    skills: list[Path] = []
    skipped: list[str] = []
    for child in sorted(source.iterdir()):
        if not child.is_dir():
            continue
        if child.name in SKIP_DIR_NAMES:
            skipped.append(f"skipped {child.name}/ (managed directory)")
            continue
        if only is not None and child.name not in only:
            continue
        if child.name in exclude:
            skipped.append(f"skipped {child.name}/ (--exclude)")
            continue
        if not (child / "SKILL.md").is_file():
            skipped.append(f"skipped {child.name}/ (no SKILL.md)")
            continue
        skills.append(child)

    if only is not None:
        found = {skill.name for skill in skills}
        missing = sorted(only - found)
        if missing:
            raise SystemExit("Unknown skill(s) in --only: " + ", ".join(missing))

    return skills, skipped


def iter_skill_files(skill_dir: Path) -> Iterable[tuple[Path, str]]:
    """Yield (source file, path relative to the skill root).

    os.path.realpath resolves Windows junctions, so the zip gets real files,
    not links to .agents\\skills.
    """
    real_root = Path(os.path.realpath(skill_dir))
    for dirpath, dirnames, filenames in os.walk(real_root):
        dirnames[:] = sorted(d for d in dirnames if d not in SKIP_TREE_DIRS)
        filenames = sorted(f for f in filenames if f not in SKIP_FILE_NAMES and not f.endswith(SKIP_FILE_SUFFIXES))
        for filename in filenames:
            full = Path(dirpath) / filename
            rel = full.relative_to(real_root).as_posix()
            yield full, rel


def validate_skills(skills: list[Path]) -> list[str]:
    errors: list[str] = []
    seen_names: dict[str, str] = {}

    for skill_dir in skills:
        skill_md = skill_dir / "SKILL.md"
        try:
            text = skill_md.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError) as exc:
            errors.append(f"{skill_dir.name}: cannot read SKILL.md ({exc})")
            continue

        frontmatter = parse_frontmatter(text)
        if frontmatter is None:
            errors.append(f"{skill_dir.name}: SKILL.md has no YAML frontmatter")
            continue

        declared_name = frontmatter_name(frontmatter)
        if declared_name is None:
            errors.append(f"{skill_dir.name}: frontmatter has no name")
        elif declared_name != skill_dir.name:
            # Keep this a warning rather than an error: Claude Code may use
            # the directory name, but a mismatch is almost always a mistake.
            print(
                f"warning: {skill_dir.name}: frontmatter name is {declared_name!r}",
                file=sys.stderr,
            )
        if declared_name:
            previous = seen_names.get(declared_name)
            if previous is not None:
                errors.append(
                    f"{skill_dir.name}: duplicate skill name {declared_name!r} "
                    f"(also used by {previous})"
                )
            else:
                seen_names[declared_name] = skill_dir.name

        description = frontmatter_description(frontmatter)
        if description is None or description == "":
            errors.append(f"{skill_dir.name}: frontmatter has no description")
            continue
        if len(description) > MAX_DESCRIPTION_LEN:
            errors.append(
                f"{skill_dir.name}: description is {len(description)} characters "
                f"(max {MAX_DESCRIPTION_LEN})"
            )
        tags = XML_TAG_RE.findall(description)
        if tags:
            errors.append(
                f"{skill_dir.name}: description contains XML tag(s): "
                + ", ".join(sorted(set(tags)))
            )

    return errors


def build_entries(skills: list[Path], manifest: dict, readme: str) -> list[tuple[str, Path | bytes]]:
    """Build the file list relative to the plugin root."""
    entries: list[tuple[str, Path | bytes]] = []

    for skill_dir in skills:
        for source_file, rel in iter_skill_files(skill_dir):
            entries.append((f"skills/{skill_dir.name}/{rel}", source_file))

    manifest_bytes = json.dumps(manifest, ensure_ascii=False, indent=2).encode("utf-8") + b"\n"
    entries.append((".claude-plugin/plugin.json", manifest_bytes))
    entries.append(("README.md", readme.encode("utf-8")))

    # Deterministic ordering makes rebuilds easier to compare.
    entries.sort(key=lambda item: item[0])
    return entries


def stage_package(stage_dir: Path, entries: list[tuple[str, Path | bytes]]) -> None:
    stage_dir = stage_dir.resolve()
    if stage_dir.exists():
        shutil.rmtree(stage_dir)  # guarded by main(): never overlaps the source
    for rel, source in entries:
        target = stage_dir / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        if isinstance(source, bytes):
            target.write_bytes(source)
        else:
            shutil.copy2(source, target)


def write_zip(output: Path, wrapper: str, entries: list[tuple[str, Path | bytes]]) -> None:
    output.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(output, "w", zipfile.ZIP_DEFLATED, strict_timestamps=False) as archive:
        # A single top-level folder lets the uploader strip it and find the
        # plugin manifest reliably, including on Windows.
        dir_info = zipfile.ZipInfo(wrapper + "/")
        dir_info.date_time = time.localtime()[:6]
        dir_info.external_attr = (0o40755 << 16) | 0x10
        dir_info.compress_type = zipfile.ZIP_STORED
        archive.writestr(dir_info, b"")

        for rel, source in entries:
            arcname = f"{wrapper}/{rel}"
            if isinstance(source, bytes):
                archive.writestr(arcname, source)
            else:
                archive.write(source, arcname)


def verify_zip(output: Path, wrapper: str, expected_skills: int) -> list[str]:
    errors: list[str] = []
    with zipfile.ZipFile(output) as archive:
        names = archive.namelist()
        if any("\\" in name for name in names):
            errors.append("archive contains backslash path separators")
        if any(name.startswith("/") or ".." in name.split("/") for name in names):
            errors.append("archive contains absolute or parent-relative paths")
        manifest = f"{wrapper}/.claude-plugin/plugin.json"
        if manifest not in names:
            errors.append(f"missing {manifest}")
        skill_count = sum(name.endswith("/SKILL.md") for name in names)
        if skill_count != expected_skills:
            errors.append(f"archive has {skill_count} SKILL.md files, expected {expected_skills}")
    return errors


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Build a Claude plugin zip from skill folders.")
    parser.add_argument("--source", type=Path, default=DEFAULT_SOURCE, help="Skills directory (default: ~/.claude/skills)")
    parser.add_argument("--output", type=Path, default=None, help="Output zip (default: ./<name>-plugin.zip)")
    parser.add_argument("--stage-dir", type=Path, default=None, help="Also write an unpacked copy here")
    parser.add_argument("--name", default=DEFAULT_NAME, help="Plugin name (default: avispa-skills)")
    parser.add_argument("--author", default=DEFAULT_AUTHOR, help="Plugin author")
    parser.add_argument("--version", default=DEFAULT_VERSION, help="Plugin version")
    parser.add_argument("--license", default=DEFAULT_LICENSE, help="Plugin license")
    parser.add_argument("--description", default=None, help="Plugin description")
    parser.add_argument("--only", default=None, help="Comma-separated skill names to include")
    parser.add_argument("--exclude", default=None, help="Comma-separated skill names to leave out")
    parser.add_argument("--check", action="store_true", help="Validate only; do not write the zip")
    args = parser.parse_args(argv)

    source = args.source.expanduser().resolve()
    if not PLUGIN_NAME_RE.match(args.name):
        parser.error("--name must be lowercase letters, digits and hyphens (e.g. avispa-skills)")

    only = {item.strip() for item in args.only.split(",") if item.strip()} if args.only else None
    exclude = {item.strip() for item in args.exclude.split(",") if item.strip()} if args.exclude else set()

    stage_dir = args.stage_dir.expanduser().resolve() if args.stage_dir is not None else None
    # stage_package() deletes stage_dir before writing, so it must never be the
    # source, a folder inside it, or a folder that contains it.
    if stage_dir is not None and (
        stage_dir == source or source in stage_dir.parents or stage_dir in source.parents
    ):
        parser.error("--stage-dir must not overlap the source skills directory (it is deleted before writing)")

    skills, skipped = detect_skills(source, only, exclude)
    if not skills:
        raise SystemExit(f"No skills found in {source}")

    for message in skipped:
        print(message)

    errors = validate_skills(skills)
    if errors:
        print("\nValidation failed:", file=sys.stderr)
        for error in errors:
            print(f"  - {error}", file=sys.stderr)
        return 1

    description = args.description or f"Skills packaged from {source}"
    manifest = {
        "name": args.name,
        "description": description,
        "version": args.version,
        "author": {"name": args.author},
        "license": args.license,
    }

    skill_list = "\n".join(f"- `{skill.name}`" for skill in skills)
    readme = (
        f"# {args.name}\n\n"
        f"Plugin packaging of the skills in `{source}`.\n\n"
        f"## Skills\n\n{skill_list}\n"
    )

    entries = build_entries(skills, manifest, readme)

    if args.check:
        print(f"Validated {len(skills)} skill(s): {', '.join(skill.name for skill in skills)}")
        return 0

    output = args.output.expanduser() if args.output else Path.cwd() / f"{args.name}-plugin.zip"
    if output.suffix.lower() != ".zip":
        output = output.with_name(output.name + ".zip")
    output = output.resolve()

    if stage_dir is not None:
        stage_package(stage_dir, entries)
        print(f"Staged: {stage_dir}")

    write_zip(output, args.name, entries)

    verify_errors = verify_zip(output, args.name, len(skills))
    if verify_errors:
        print("\nArchive verification failed:", file=sys.stderr)
        for error in verify_errors:
            print(f"  - {error}", file=sys.stderr)
        return 1

    size_kb = output.stat().st_size / 1024
    print(f"Built: {output} ({size_kb:.1f} KB)")
    print(f"  plugin:  {args.name} {args.version}")
    print(f"  wrapper: {args.name}/")
    print(f"  skills:  {len(skills)} ({', '.join(skill.name for skill in skills)})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
