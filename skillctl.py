#!/usr/bin/env python3
"""
Skill management CLI for syncing and exporting SKILL packs.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tarfile
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from urllib.request import urlopen

DEFAULT_CONFIG = "skills.config.json"
DEFAULT_SKILLS_DIR = "skills"
DEFAULT_CACHE_DIR = ".skill-cache"
DEFAULT_EXPORT_DIR = "exports"

VERSION_RE = re.compile(r"[0-9]+")


def log(message: str) -> None:
    print(message, file=sys.stderr)


def die(message: str, code: int = 2) -> None:
    log(message)
    raise SystemExit(code)


def iso_now() -> str:
    return (
        datetime.now(timezone.utc)
        .replace(microsecond=0)
        .isoformat()
        .replace("+00:00", "Z")
    )


def parse_iso(value: str | None) -> float | None:
    if not value:
        return None
    try:
        normalized = value.replace("Z", "+00:00")
        return datetime.fromisoformat(normalized).timestamp()
    except ValueError:
        return None


def parse_version(value: str | None) -> tuple[int, ...]:
    if not value:
        return (0,)
    parts = [int(p) for p in VERSION_RE.findall(str(value))]
    return tuple(parts) if parts else (0,)


def slugify(value: str) -> str:
    if not value:
        return "skill"
    lowered = str(value).lower()
    output = []
    for char in lowered:
        if char.isalnum() or char in ("-", "_", "."):
            output.append(char)
        else:
            output.append("-")
    slug = "".join(output)
    while "--" in slug:
        slug = slug.replace("--", "-")
    return slug.strip("-") or "skill"


def run_command(command: list[str], cwd: Path | None = None, check: bool = True) -> None:
    result = subprocess.run(
        command,
        cwd=str(cwd) if cwd else None,
        capture_output=True,
        text=True,
    )
    if check and result.returncode != 0:
        log(result.stdout.strip())
        log(result.stderr.strip())
        raise RuntimeError(f"Command failed: {' '.join(command)}")


def load_config(config_path: Path) -> dict:
    if not config_path.exists():
        die(f"Missing config file: {config_path}")
    try:
        return json.loads(config_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        die(f"Invalid JSON in {config_path}: {exc}")


def ensure_dir(path: Path) -> None:
    path.mkdir(parents=True, exist_ok=True)


def download_url(url: str, destination: Path) -> None:
    ensure_dir(destination.parent)
    with urlopen(url) as response, destination.open("wb") as handle:
        while True:
            chunk = response.read(1024 * 64)
            if not chunk:
                break
            handle.write(chunk)


def _is_within_directory(directory: str, target: str) -> bool:
    abs_directory = os.path.abspath(directory)
    abs_target = os.path.abspath(target)
    return os.path.commonpath([abs_directory]) == os.path.commonpath(
        [abs_directory, abs_target]
    )


def _safe_extract_zip(zip_ref: zipfile.ZipFile, destination: Path) -> None:
    for member in zip_ref.infolist():
        member_path = os.path.join(str(destination), member.filename)
        if not _is_within_directory(str(destination), member_path):
            raise RuntimeError("Unsafe path in zip archive")
    zip_ref.extractall(destination)


def _safe_extract_tar(tar_ref: tarfile.TarFile, destination: Path) -> None:
    for member in tar_ref.getmembers():
        member_path = os.path.join(str(destination), member.name)
        if not _is_within_directory(str(destination), member_path):
            raise RuntimeError("Unsafe path in tar archive")
    tar_ref.extractall(destination)


def extract_archive(archive_path: Path, destination: Path) -> None:
    suffixes = "".join(archive_path.suffixes).lower()
    if suffixes.endswith(".zip"):
        with zipfile.ZipFile(archive_path, "r") as zip_ref:
            _safe_extract_zip(zip_ref, destination)
        return
    if suffixes.endswith(".tar.gz") or suffixes.endswith(".tgz") or suffixes.endswith(".tar"):
        with tarfile.open(archive_path, "r:*") as tar_ref:
            _safe_extract_tar(tar_ref, destination)
        return
    raise RuntimeError(f"Unsupported archive format: {archive_path.name}")


def resolve_local_source(source: dict, repo_root: Path) -> Path:
    path = source.get("path")
    if not path:
        raise RuntimeError("Local source missing path")
    return (repo_root / path).resolve()


def resolve_git_source(source: dict, cache_root: Path) -> Path:
    repo = source.get("repo")
    if not repo:
        raise RuntimeError("Git source missing repo")
    name = source.get("name") or slugify(Path(repo).stem)
    dest = cache_root / "git" / name
    if not dest.exists():
        ensure_dir(dest.parent)
        run_command(["git", "clone", "--depth", "1", repo, str(dest)])
    else:
        run_command(["git", "-C", str(dest), "fetch", "--prune", "origin"], check=False)
    ref = source.get("ref")
    if ref:
        run_command(["git", "-C", str(dest), "checkout", ref], check=False)
    else:
        run_command(["git", "-C", str(dest), "pull", "--ff-only"], check=False)
    return dest


def resolve_http_source(source: dict, cache_root: Path) -> Path:
    url = source.get("url")
    if not url:
        raise RuntimeError("HTTP source missing url")
    name = source.get("name") or slugify(Path(url).stem)
    dest_root = cache_root / "http" / name
    archive_path = cache_root / "http" / f"{name}.download"
    if dest_root.exists():
        shutil.rmtree(dest_root)
    ensure_dir(dest_root)
    download_url(url, archive_path)
    extract_archive(archive_path, dest_root)
    subdir = source.get("extract_subdir")
    if subdir:
        return (dest_root / subdir).resolve()
    return dest_root.resolve()


def resolve_source(source: dict, repo_root: Path, cache_root: Path) -> Path:
    source_type = source.get("type")
    if source_type == "local":
        return resolve_local_source(source, repo_root)
    if source_type == "git":
        return resolve_git_source(source, cache_root)
    if source_type == "http":
        return resolve_http_source(source, cache_root)
    raise RuntimeError(f"Unknown source type: {source_type}")


def is_enabled(source: dict) -> bool:
    return source.get("enabled", True)


def read_skill(skill_dir: Path) -> tuple[dict, str] | None:
    meta_path = skill_dir / "skill.json"
    content_path = skill_dir / "content.md"
    if not meta_path.exists() or not content_path.exists():
        return None
    try:
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        log(f"Invalid JSON: {meta_path}")
        return None
    skill_id = meta.get("id") or skill_dir.name
    skill_name = meta.get("name") or skill_id.replace("-", " ").title()
    meta["id"] = skill_id
    meta["name"] = skill_name
    content = content_path.read_text(encoding="utf-8")
    return meta, content


def collect_skills_from_root(
    skills_root: Path, source: dict, source_index: int
) -> list[dict]:
    entries: list[dict] = []
    if not skills_root.exists():
        log(f"Skipping missing skills dir: {skills_root}")
        return entries
    for skill_dir in sorted(skills_root.iterdir()):
        if not skill_dir.is_dir():
            continue
        result = read_skill(skill_dir)
        if not result:
            log(f"Skipping invalid skill: {skill_dir}")
            continue
        meta, content = result
        entries.append(
            {
                "id": meta["id"],
                "meta": meta,
                "content": content,
                "skill_dir": skill_dir,
                "source": source.get("name", "unknown"),
                "source_priority": source.get("priority", 0),
                "source_index": source_index,
            }
        )
    return entries


def sort_key(entry: dict, strategy: str) -> tuple:
    priority = entry.get("source_priority", 0)
    index = entry.get("source_index", 0)
    if strategy == "updated_at":
        timestamp = parse_iso(entry["meta"].get("updated_at")) or 0.0
        return (timestamp, priority, -index)
    if strategy == "version":
        version = parse_version(entry["meta"].get("version"))
        return (version, priority, -index)
    return (priority, -index)


def resolve_conflicts(entries: list[dict], strategy: str) -> list[dict]:
    resolved: dict[str, dict] = {}
    for entry in entries:
        skill_id = entry["id"]
        if skill_id not in resolved:
            resolved[skill_id] = entry
            continue
        current = resolved[skill_id]
        if sort_key(entry, strategy) > sort_key(current, strategy):
            resolved[skill_id] = entry
    return list(resolved.values())


def write_manifest(
    output_dir: Path, entries: list[dict], strategy: str, sources: list[dict]
) -> None:
    manifest_path = output_dir / "manifest.json"
    skills_payload = []
    for entry in sorted(entries, key=lambda item: item["id"]):
        meta = entry["meta"]
        skills_payload.append(
            {
                "id": meta.get("id"),
                "name": meta.get("name"),
                "description": meta.get("description"),
                "tags": meta.get("tags", []),
                "version": meta.get("version"),
                "updated_at": meta.get("updated_at"),
                "source": entry.get("source"),
            }
        )
    payload = {
        "generated_at": iso_now(),
        "strategy": strategy,
        "sources": [source.get("name", "unknown") for source in sources],
        "count": len(skills_payload),
        "skills": skills_payload,
    }
    manifest_path.write_text(
        json.dumps(payload, indent=2, sort_keys=True), encoding="utf-8"
    )


def sync_skills(config: dict, clean: bool = False) -> None:
    repo_root = Path.cwd()
    output_config = config.get("output", {})
    cache_dir = repo_root / output_config.get("cache_dir", DEFAULT_CACHE_DIR)
    skills_dir = repo_root / output_config.get("skills_dir", DEFAULT_SKILLS_DIR)
    sources = [source for source in config.get("sources", []) if is_enabled(source)]
    if not sources:
        die("No enabled sources configured.")
    ensure_dir(cache_dir)

    all_entries: list[dict] = []
    for index, source in enumerate(sources):
        try:
            source_root = resolve_source(source, repo_root, cache_dir)
        except RuntimeError as exc:
            log(f"Failed to resolve source {source.get('name')}: {exc}")
            continue
        skills_root = source_root / source.get("skills_dir", DEFAULT_SKILLS_DIR)
        all_entries.extend(collect_skills_from_root(skills_root, source, index))

    strategy = config.get("resolve", {}).get("strategy", "source_priority")
    resolved = resolve_conflicts(all_entries, strategy)

    if clean and skills_dir.exists():
        shutil.rmtree(skills_dir)
    ensure_dir(skills_dir)

    for entry in resolved:
        dest_dir = skills_dir / entry["id"]
        src_dir = entry["skill_dir"]
        if dest_dir.resolve() == src_dir.resolve():
            continue
        if dest_dir.exists():
            shutil.rmtree(dest_dir)
        shutil.copytree(src_dir, dest_dir)

    write_manifest(skills_dir, resolved, strategy, sources)
    log(f"Synced {len(resolved)} skills into {skills_dir}")


def render_metadata_block(meta: dict) -> str:
    return "<!--\n" + json.dumps(meta, indent=2, sort_keys=True) + "\n-->\n\n"


def render_skill(entry: dict, format_name: str, include_metadata: bool) -> str:
    meta = entry["meta"]
    content = entry["content"].rstrip() + "\n"
    if format_name == "json":
        payload = dict(meta)
        payload["content"] = entry["content"]
        return json.dumps(payload, indent=2, sort_keys=True) + "\n"
    header = render_metadata_block(meta) if include_metadata else ""
    if format_name == "cursor_rules":
        title = f"# {meta.get('name')}\n\n"
        return f"{header}{title}{content}"
    return f"{header}{content}"


def export_skills(config: dict, target_name: str | None) -> None:
    repo_root = Path.cwd()
    output_config = config.get("output", {})
    skills_dir = repo_root / output_config.get("skills_dir", DEFAULT_SKILLS_DIR)
    if not skills_dir.exists():
        die(f"Missing skills directory: {skills_dir}")
    targets = config.get("targets", [])
    if target_name:
        targets = [t for t in targets if t.get("name") == target_name]
    if not targets:
        die("No matching targets configured.")

    entries = collect_skills_from_root(skills_dir, {"name": "canonical"}, 0)

    for target in targets:
        output_dir = target.get("output_dir")
        if output_dir:
            target_dir = (repo_root / output_dir).resolve()
        else:
            export_dir = repo_root / output_config.get("export_dir", DEFAULT_EXPORT_DIR)
            target_dir = export_dir / target.get("name", "default")
        ensure_dir(target_dir)
        format_name = target.get("format", "plain_markdown")
        include_metadata = target.get("include_metadata", False)
        filename_template = target.get("file_name_template", "{id}")
        extension = target.get("file_extension", ".md")
        for entry in entries:
            meta = dict(entry["meta"])
            meta["slug"] = slugify(meta.get("id", "skill"))
            rendered = render_skill(entry, format_name, include_metadata)
            filename = filename_template.format(**meta)
            if not filename.endswith(extension):
                filename = f"{filename}{extension}"
            destination = target_dir / filename
            destination.write_text(rendered, encoding="utf-8")
        log(f"Exported {len(entries)} skills to {target_dir}")


def list_skills(config: dict) -> None:
    repo_root = Path.cwd()
    output_config = config.get("output", {})
    skills_dir = repo_root / output_config.get("skills_dir", DEFAULT_SKILLS_DIR)
    if not skills_dir.exists():
        die(f"Missing skills directory: {skills_dir}")
    entries = collect_skills_from_root(skills_dir, {"name": "canonical"}, 0)
    for entry in sorted(entries, key=lambda item: item["id"]):
        meta = entry["meta"]
        print(f"{meta.get('id')}\t{meta.get('name')}")


def validate_skills(config: dict) -> None:
    repo_root = Path.cwd()
    output_config = config.get("output", {})
    skills_dir = repo_root / output_config.get("skills_dir", DEFAULT_SKILLS_DIR)
    if not skills_dir.exists():
        die(f"Missing skills directory: {skills_dir}")
    entries = collect_skills_from_root(skills_dir, {"name": "canonical"}, 0)
    errors = 0
    for entry in entries:
        meta = entry["meta"]
        if not meta.get("id"):
            log(f"Missing id in {entry['skill_dir']}")
            errors += 1
        if not meta.get("name"):
            log(f"Missing name in {entry['skill_dir']}")
            errors += 1
    if errors:
        die(f"Validation failed: {errors} errors")
    log(f"Validated {len(entries)} skills")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="SKILL management CLI")
    parser.add_argument(
        "--config",
        default=DEFAULT_CONFIG,
        help="Path to skills.config.json",
    )
    subparsers = parser.add_subparsers(dest="command")

    sync_parser = subparsers.add_parser("sync", help="Sync skills from sources")
    sync_parser.add_argument(
        "--clean", action="store_true", help="Clean output skills dir first"
    )

    export_parser = subparsers.add_parser("export", help="Export skills to targets")
    export_parser.add_argument("--target", help="Target name to export")

    subparsers.add_parser("list", help="List skills in the canonical directory")
    subparsers.add_parser("validate", help="Validate skill metadata")
    return parser


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()
    if not args.command:
        parser.print_help()
        return
    config = load_config(Path(args.config))
    if args.command == "sync":
        sync_skills(config, clean=args.clean)
        return
    if args.command == "export":
        export_skills(config, target_name=args.target)
        return
    if args.command == "list":
        list_skills(config)
        return
    if args.command == "validate":
        validate_skills(config)
        return
    die(f"Unknown command: {args.command}")


if __name__ == "__main__":
    main()
