from __future__ import annotations

import errno
import os
import stat
from dataclasses import dataclass
from pathlib import Path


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


def _is_windows() -> bool:
    return os.name == "nt"


def _is_reparse_link(path: Path) -> bool:
    if path.is_symlink():
        return True
    is_junction = getattr(path, "is_junction", None)
    if is_junction is not None and is_junction():
        return True
    reparse_flag = getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0)
    if reparse_flag:
        try:
            attrs = getattr(path.lstat(), "st_file_attributes", 0)
        except OSError:
            return False
        return bool(attrs & reparse_flag)
    return False


def _validate_category(category: str) -> str:
    if not isinstance(category, str) or not category.strip():
        raise ValueError(f"Invalid category folder name: {category!r}")
    if "\x00" in category or "/" in category or "\\" in category:
        raise ValueError(f"Invalid category folder name: {category!r}")
    if category in {".", ".."}:
        raise ValueError(f"Invalid category folder name: {category!r}")
    path = Path(category)
    if (
        path.is_absolute()
        or path.drive
        or path.root
        or len(path.parts) != 1
        or path.name != category
    ):
        raise ValueError(f"Invalid category folder name: {category!r}")
    return category


def _validate_destination_parent(
    source_root: Path,
    category_dir: Path,
    *,
    strict: bool = False,
) -> Path:
    if _is_reparse_link(category_dir):
        raise ValueError(
            f"Category directory cannot be a symlink or reparse point: {category_dir}"
        )
    if category_dir.exists() and not category_dir.is_dir():
        raise NotADirectoryError(f"Expected a folder: {category_dir}")
    resolved_parent = category_dir.resolve(strict=strict)
    if not resolved_parent.is_relative_to(source_root) or resolved_parent == source_root:
        raise ValueError(
            f"Destination directory must be inside source directory: {category_dir}"
        )
    return resolved_parent


def _is_same_path(source: Path, destination: Path) -> bool:
    """Return whether an existing source file and a destination resolve alike."""
    resolved_source = source.resolve()
    try:
        destination.lstat()
    except FileNotFoundError:
        # With no entry at the destination, it cannot name the existing source,
        # so the costly non-strict resolve of a missing path is unnecessary.
        return False
    except OSError:
        pass  # Inconclusive: let resolve() decide or raise.
    return resolved_source == destination.resolve()


def _move_without_overwrite(source: Path, destination: Path) -> None:
    unsupported_errnos = {
        errno.EPERM,
        errno.ENOTSUP,
        errno.EOPNOTSUPP,
        errno.ENOSYS,
        errno.EINVAL,
        errno.EXDEV,
    }
    try:
        os.link(source, destination)
    except FileExistsError:
        raise
    except (NotImplementedError, OSError) as exc:
        if not isinstance(exc, NotImplementedError) and exc.errno not in unsupported_errnos:
            raise
        if _is_windows():
            os.rename(source, destination)
            return
        raise RuntimeError(
            "Cannot safely move file without overwriting an existing destination "
            "because hard links are unsupported on this filesystem."
        ) from exc
    else:
        try:
            os.unlink(source)
        except BaseException:
            try:
                os.unlink(destination)
            except OSError:
                pass
            raise


def category_for_file(path: Path, category_map: dict[str, str] | None = None) -> str:
    """Return the folder category for a file path."""
    rules = DEFAULT_CATEGORY_MAP if category_map is None else category_map
    return _validate_category(rules.get(path.suffix.lower(), "Other"))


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

    source_root = folder.resolve(strict=True)
    plans: list[MovePlan] = []
    reserved_destinations: set[Path] = set()
    for item in sorted(folder.iterdir()):
        if not item.is_file():
            continue

        category = category_for_file(item, category_map)
        category_dir = folder / category
        _validate_destination_parent(source_root, category_dir)
        destination = unique_destination(category_dir / item.name, reserved_destinations)
        if _is_same_path(item, destination):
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
        source_root = Path(source_dir).resolve(strict=True)
        for plan in plans:
            _validate_destination_parent(source_root, plan.destination.parent)

        for plan in plans:
            category_dir = plan.destination.parent
            _validate_destination_parent(source_root, category_dir)
            category_dir.mkdir(parents=False, exist_ok=True)
            _validate_destination_parent(source_root, category_dir, strict=True)
            _move_without_overwrite(plan.source, plan.destination)

    return plans
