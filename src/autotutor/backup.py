from __future__ import annotations

from datetime import datetime
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile


def create_backup(source_dir: str | Path, backup_dir: str | Path) -> Path:
    """Create a timestamped zip backup of a folder."""
    source = Path(source_dir)
    if not source.exists():
        raise FileNotFoundError(f"Folder not found: {source}")
    if not source.is_dir():
        raise NotADirectoryError(f"Expected a folder: {source}")

    destination_dir = Path(backup_dir)
    destination_dir.mkdir(parents=True, exist_ok=True)

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    zip_path = destination_dir / f"{source.name}_{timestamp}.zip"

    with ZipFile(zip_path, mode="w", compression=ZIP_DEFLATED) as archive:
        for path in sorted(source.rglob("*")):
            if path.is_file():
                archive.write(path, path.relative_to(source))

    return zip_path

