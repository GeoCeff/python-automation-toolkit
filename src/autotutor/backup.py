from __future__ import annotations

import errno
import os
import stat
import tempfile
from datetime import datetime
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile


def _is_reparse_link(path: Path) -> bool:
    if path.is_symlink():
        return True
    is_junction = getattr(path, "is_junction", None)
    if is_junction is not None and is_junction():
        return True
    return False


def _iter_source_files(source: Path) -> list[tuple[Path, Path]]:
    files: list[tuple[Path, Path]] = []
    for root, dirnames, filenames in os.walk(source, followlinks=False):
        root_path = Path(root)
        safe_dirnames: list[str] = []
        for dirname in sorted(dirnames):
            dir_path = root_path / dirname
            if _is_reparse_link(dir_path):
                continue
            try:
                resolved_dir = dir_path.resolve(strict=True)
            except (OSError, RuntimeError):
                continue
            if not resolved_dir.is_relative_to(source):
                continue
            safe_dirnames.append(dirname)
        dirnames[:] = safe_dirnames

        for filename in sorted(filenames):
            file_path = root_path / filename
            try:
                resolved_file = file_path.resolve(strict=True)
            except (OSError, RuntimeError):
                continue
            if not resolved_file.is_relative_to(source):
                continue
            if not resolved_file.is_file():
                continue
            files.append((resolved_file, file_path.relative_to(source)))

    files.sort(key=lambda item: item[1].as_posix())
    return files


def _safe_unlink(
    path: Path,
    expected_dir: Path,
    expected_stat: os.stat_result | None = None,
) -> None:
    if path.parent.resolve(strict=False) != expected_dir:
        return
    if not path.resolve(strict=False).is_relative_to(expected_dir):
        return
    try:
        current_stat = path.lstat()
    except FileNotFoundError:
        return
    if stat.S_ISLNK(current_stat.st_mode) or not stat.S_ISREG(current_stat.st_mode):
        return
    if (
        expected_stat is not None
        and expected_stat.st_ino != 0
        and current_stat.st_ino != 0
        and not os.path.samestat(expected_stat, current_stat)
    ):
        return
    path.unlink(missing_ok=True)


def _is_windows() -> bool:
    return os.name == "nt"


def _publish_archive(
    temp_path: Path,
    destination: Path,
    archive_stem: str,
    timestamp: str,
) -> Path:
    unsupported_errnos = {
        errno.EPERM,
        errno.ENOTSUP,
        errno.EOPNOTSUPP,
        errno.ENOSYS,
        errno.EINVAL,
        errno.EXDEV,
    }
    counter = 0
    while True:
        suffix = "" if counter == 0 else f"_{counter}"
        candidate = destination / f"{archive_stem}_{timestamp}{suffix}.zip"
        try:
            os.link(temp_path, candidate)
            return candidate
        except FileExistsError:
            counter += 1
        except (NotImplementedError, OSError) as exc:
            if not isinstance(exc, NotImplementedError) and exc.errno not in unsupported_errnos:
                raise
            if not _is_windows():
                raise RuntimeError(
                    "Cannot safely publish backup archive on POSIX without hard-link support "
                    "(refusing to overwrite an existing archive or expose an incomplete file)."
                ) from exc
            # On Windows, os.rename in the same directory is atomic and fails with
            # FileExistsError when the target already exists, avoiding both overwrite
            # and any empty placeholder file at the final archive path.
            while True:
                suffix = "" if counter == 0 else f"_{counter}"
                candidate = destination / f"{archive_stem}_{timestamp}{suffix}.zip"
                try:
                    os.rename(temp_path, candidate)
                    return candidate
                except FileExistsError:
                    counter += 1


def create_backup(source_dir: str | Path, backup_dir: str | Path) -> Path:
    """Create a timestamped zip backup of a folder."""
    source_input = Path(source_dir)
    if not source_input.exists():
        raise FileNotFoundError(f"Folder not found: {source_input}")
    if not source_input.is_dir():
        raise NotADirectoryError(f"Expected a folder: {source_input}")
    source = source_input.resolve(strict=True)

    destination = Path(backup_dir).resolve(strict=False)
    if destination.is_relative_to(source):
        raise ValueError(
            f"Backup directory cannot be the same as or inside source directory: {destination}"
        )
    if destination.exists() and not destination.is_dir():
        raise NotADirectoryError(f"Expected a folder: {destination}")

    destination.mkdir(parents=True, exist_ok=True)
    destination = destination.resolve(strict=True)
    if destination.is_relative_to(source):
        raise ValueError(
            f"Backup directory cannot be the same as or inside source directory: {destination}"
        )

    source_files = _iter_source_files(source)
    archive_stem = source.name or "backup"
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

    fd, raw_temp_path = tempfile.mkstemp(
        prefix=f".{archive_stem}_{timestamp}_",
        suffix=".zip.tmp",
        dir=destination,
    )
    temp_path = Path(raw_temp_path)
    temp_stat = os.fstat(fd)
    try:
        temp_file = os.fdopen(fd, "wb")
    except BaseException:
        os.close(fd)
        _safe_unlink(temp_path, destination, temp_stat)
        raise

    published = False
    try:
        with temp_file:
            with ZipFile(temp_file, mode="w", compression=ZIP_DEFLATED) as archive:
                for file_path, arcname in source_files:
                    archive.write(file_path, arcname)
            temp_file.flush()
            os.fsync(temp_file.fileno())

        zip_path = _publish_archive(temp_path, destination, archive_stem, timestamp)
        published = True
        return zip_path
    finally:
        if not published or temp_path.exists() or temp_path.is_symlink():
            _safe_unlink(temp_path, destination, temp_stat)

