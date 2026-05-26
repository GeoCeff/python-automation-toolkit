from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from shutil import move


DEFAULT_CATEGORY_MAP = {
    ".csv": "Data",
    ".doc": "Documents",
    ".docx": "Documents",
    ".jpg": "Images",
    ".jpeg": "Images",
    ".md": "Documents",
    ".pdf": "Documents",
    ".png": "Images",
    ".txt": "Documents",
    ".xlsx": "Data",
    ".zip": "Archives",
}


@dataclass(frozen=True)
class MovePlan:
    source: Path
    destination: Path


def category_for_file(path: Path, category_map: dict[str, str] | None = None) -> str:
    """Return the folder category for a file path."""
    rules = DEFAULT_CATEGORY_MAP if category_map is None else category_map
    return rules.get(path.suffix.lower(), "Other")


def unique_destination(destination: Path, reserved: set[Path] | None = None) -> Path:
    """Return a destination path that does not overwrite an existing file."""
    reserved_paths = reserved or set()
    if not destination.exists() and destination not in reserved_paths:
        return destination

    counter = 2
    while True:
        candidate = destination.with_name(f"{destination.stem}_{counter}{destination.suffix}")
        if not candidate.exists() and candidate not in reserved_paths:
            return candidate
        counter += 1


def plan_file_moves(
    source_dir: str | Path,
    category_map: dict[str, str] | None = None,
) -> list[MovePlan]:
    """Build a list of file moves without changing the filesystem."""
    folder = Path(source_dir)
    if not folder.exists():
        raise FileNotFoundError(f"Folder not found: {folder}")
    if not folder.is_dir():
        raise NotADirectoryError(f"Expected a folder: {folder}")

    plans: list[MovePlan] = []
    reserved_destinations: set[Path] = set()
    for item in sorted(folder.iterdir()):
        if not item.is_file():
            continue

        category = category_for_file(item, category_map)
        destination = unique_destination(folder / category / item.name, reserved_destinations)
        if item.resolve() == destination.resolve():
            continue
        reserved_destinations.add(destination)
        plans.append(MovePlan(source=item, destination=destination))

    return plans


def organize_files(
    source_dir: str | Path,
    apply_changes: bool = False,
    category_map: dict[str, str] | None = None,
) -> list[MovePlan]:
    """Organize files by category, or return the plan when dry-running."""
    plans = plan_file_moves(source_dir, category_map)

    if apply_changes:
        for plan in plans:
            plan.destination.parent.mkdir(parents=True, exist_ok=True)
            move(str(plan.source), str(plan.destination))

    return plans
