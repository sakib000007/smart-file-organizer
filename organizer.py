"""Smart File Organizer: preview-first file organization utilities."""
from __future__ import annotations

import argparse
import errno
import hashlib
import os
from pathlib import Path
import shutil
import sys
from collections import defaultdict
from dataclasses import dataclass

CATEGORIES = {
    "Recordings": {".mp3", ".wav", ".m4a", ".aac", ".flac", ".ogg", ".aiff", ".opus"},
    "Videos": {".mp4", ".mov", ".mkv", ".avi", ".webm", ".wmv", ".m4v"},
    "Documents": {".pdf", ".doc", ".docx", ".txt", ".md", ".rtf", ".odt", ".csv", ".xlsx", ".pptx"},
    "Images": {".jpg", ".jpeg", ".png", ".gif", ".webp", ".svg", ".heic"},
    "Archives": {".zip", ".7z", ".rar", ".tar", ".gz"},
}
EXTENSIONS = {ext: category for category, extensions in CATEGORIES.items() for ext in extensions}


@dataclass(frozen=True)
class Move:
    source: Path
    destination: Path


def files_in(root: Path, excluded: Path | None = None):
    """Walk without following symlinks, skipping hidden files and directories."""
    if excluded is not None:
        excluded = excluded.resolve()
    for directory, dirs, files in os.walk(root, followlinks=False):
        base = Path(directory)
        dirs[:] = sorted(d for d in dirs if not d.startswith(".")
                         and not (base / d).is_symlink()
                         and (excluded is None or (base / d).resolve() != excluded))
        for name in sorted(files):
            path = base / name
            if not name.startswith(".") and not path.is_symlink() and path.is_file():
                yield path


def available_path(path: Path, reserved: set[str]) -> Path:
    candidate = path
    number = 1
    while candidate.exists() or candidate.is_symlink() or str(candidate).casefold() in reserved:
        candidate = path.with_name(f"{path.stem} ({number}){path.suffix}")
        number += 1
    reserved.add(str(candidate).casefold())
    return candidate


def organize_plan(root: Path, destination: Path) -> list[Move]:
    reserved: set[str] = set()
    plan = []
    for source in files_in(root, destination):
        category = EXTENSIONS.get(source.suffix.lower(), "Other")
        target = available_path(destination / category / source.name, reserved)
        plan.append(Move(source, target))
    return plan


def rename_plan(root: Path, prefix: str) -> list[Move]:
    if not prefix or any(c in prefix for c in '<>:"/\\|?*') or any(ord(c) < 32 for c in prefix) or prefix.endswith((" ", ".")):
        raise ValueError("Prefix must be a valid filename component without trailing spaces or dots.")
    reserved: set[str] = set()
    plan = []
    sources = sorted((p for p in root.iterdir() if p.is_file() and not p.is_symlink()
                      and not p.name.startswith(".")), key=lambda p: p.name.casefold())
    for index, source in enumerate(sources, 1):
        target = available_path(root / f"{prefix}_{index:03d}{source.suffix}", reserved)
        plan.append(Move(source, target))
    return plan


def digest(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def duplicates(root: Path) -> list[list[Path]]:
    sizes = defaultdict(list)
    for path in files_in(root):
        sizes[path.stat().st_size].append(path)
    groups = []
    for paths in sizes.values():
        if len(paths) < 2:
            continue
        hashes = defaultdict(list)
        for path in paths:
            hashes[digest(path)].append(path)
        groups.extend(group for group in hashes.values() if len(group) > 1)
    return groups


def move_exclusive(move: Move) -> None:
    """Move without overwriting an existing destination."""
    source, target = move.source, move.destination
    target.parent.mkdir(parents=True, exist_ok=True)
    try:
        os.link(source, target)
    except OSError as exc:
        if exc.errno == errno.EEXIST:
            raise
        # Filesystems without hard links, or moves across volumes.
        created = False
        try:
            with source.open("rb") as src, target.open("xb") as dst:
                created = True
                shutil.copyfileobj(src, dst, 1024 * 1024)
            shutil.copystat(source, target)
        except BaseException:
            if created:
                target.unlink(missing_ok=True)
            raise
    source.unlink()


def parser() -> argparse.ArgumentParser:
    cli = argparse.ArgumentParser(description="Preview and organize files safely.")
    sub = cli.add_subparsers(dest="command", required=True)
    org = sub.add_parser("organize", help="Categorize files recursively")
    org.add_argument("folder", type=Path)
    org.add_argument("--destination", type=Path, help="Output folder inside the source folder (default: Organized)")
    org.add_argument("--apply", action="store_true", help="Perform the previewed moves")
    ren = sub.add_parser("rename", help="Batch rename files in the selected folder")
    ren.add_argument("folder", type=Path)
    ren.add_argument("--prefix", required=True)
    ren.add_argument("--apply", action="store_true", help="Perform the previewed renames")
    dup = sub.add_parser("duplicates", help="Report exact duplicate files recursively")
    dup.add_argument("folder", type=Path)
    return cli


def main(argv=None) -> int:
    args = parser().parse_args(argv)
    root = args.folder.resolve()
    if not root.is_dir():
        print(f"Error: not a directory: {root}", file=sys.stderr)
        return 1
    try:
        if args.command == "duplicates":
            groups = duplicates(root)
            for index, group in enumerate(groups, 1):
                print(f"Group {index}")
                for path in group:
                    print(f"  {path}")
            print(f"{len(groups)} duplicate group(s). No files changed.")
            return 0
        if args.command == "organize":
            dest = (root / "Organized" if args.destination is None else args.destination).resolve()
            if dest == root or root not in dest.parents:
                raise ValueError("Destination must be a subfolder of the source folder.")
            plan = organize_plan(root, dest)
        else:
            plan = rename_plan(root, args.prefix)
        for move in plan:
            print(f"{move.source} -> {move.destination}")
        if not args.apply:
            print(f"Preview: {len(plan)} file(s). Use --apply to make changes.")
            return 0
        completed = 0
        for move in plan:
            move_exclusive(move)
            completed += 1
        print(f"Completed {completed} file(s).")
        return 0
    except (OSError, ValueError) as exc:
        print(f"Error: {exc}. Earlier moves, if any, remain in place.", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
