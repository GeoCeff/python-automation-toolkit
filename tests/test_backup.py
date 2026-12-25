from __future__ import annotations

import errno
import os
import tempfile
import unittest
from datetime import datetime
from pathlib import Path
from unittest import mock
from zipfile import ZipFile

from autotutor.backup import _publish_archive, _safe_unlink, create_backup


class BackupTests(unittest.TestCase):
    def _create_temp_dir(self) -> tempfile.TemporaryDirectory[str]:
        return tempfile.TemporaryDirectory()

    def test_creates_zip_with_expected_contents(self) -> None:
        with self._create_temp_dir() as tmp:
            root = Path(tmp)
            source = root / "notes"
            (source / "sub").mkdir(parents=True)
            (source / "a.txt").write_text("alpha", encoding="utf-8")
            (source / "sub" / "b.txt").write_text("beta", encoding="utf-8")
            backups = root / "backups"

            zip_path = create_backup(source, backups)

            self.assertEqual(zip_path.parent, backups.resolve())
            self.assertTrue(zip_path.is_file())
            self.assertTrue(zip_path.name.startswith("notes_"))
            self.assertTrue(zip_path.name.endswith(".zip"))
            self.assertEqual(list(backups.glob("*.tmp")), [])
            with ZipFile(zip_path, "r") as archive:
                self.assertEqual(sorted(archive.namelist()), ["a.txt", "sub/b.txt"])
                self.assertEqual(archive.read("a.txt").decode("utf-8"), "alpha")
                self.assertEqual(archive.read("sub/b.txt").decode("utf-8"), "beta")

    def test_rejects_missing_source_and_file_source(self) -> None:
        with self._create_temp_dir() as tmp:
            root = Path(tmp)
            backups = root / "backups"
            missing = root / "does_not_exist"
            with self.assertRaises(FileNotFoundError):
                create_backup(missing, backups)

            file_source = root / "file.txt"
            file_source.write_text("not a dir", encoding="utf-8")
            with self.assertRaises(NotADirectoryError):
                create_backup(file_source, backups)

    def test_rejects_same_directory_as_destination(self) -> None:
        with self._create_temp_dir() as tmp:
            source = Path(tmp) / "source"
            source.mkdir()
            (source / "keep.txt").write_text("data", encoding="utf-8")

            with self.assertRaises(ValueError):
                create_backup(source, source)
            with self.assertRaises(ValueError):
                create_backup(source, source / ".")

            self.assertEqual(list(source.glob("*.zip")), [])
            self.assertEqual(list(source.glob("*.tmp")), [])

    def test_rejects_nested_destination_without_creating_it(self) -> None:
        with self._create_temp_dir() as tmp:
            source = Path(tmp) / "source"
            source.mkdir()
            (source / "keep.txt").write_text("data", encoding="utf-8")

            for candidate in (
                source / "backups",
                source / "a" / "b",
                source / "sub" / ".." / "backups",
            ):
                with self.subTest(candidate=candidate):
                    with self.assertRaises(ValueError):
                        create_backup(source, candidate)

            self.assertFalse((source / "backups").exists())
            self.assertFalse((source / "a").exists())

    def test_rejects_symlink_destination_pointing_inside_source(self) -> None:
        with self._create_temp_dir() as tmp:
            root = Path(tmp)
            source = root / "source"
            source.mkdir()
            (source / "keep.txt").write_text("data", encoding="utf-8")

            link_to_source = root / "link_to_source"
            try:
                link_to_source.symlink_to(source, target_is_directory=True)
            except (OSError, NotImplementedError) as exc:
                self.skipTest(f"Symlinks unavailable in this environment: {exc}")

            with self.assertRaises(ValueError):
                create_backup(source, link_to_source)
            with self.assertRaises(ValueError):
                create_backup(source, link_to_source / "nested")
            self.assertFalse((source / "nested").exists())

    def test_rejects_destination_that_is_existing_file(self) -> None:
        with self._create_temp_dir() as tmp:
            root = Path(tmp)
            source = root / "source"
            source.mkdir()
            dest_file = root / "not_a_dir"
            dest_file.write_text("file", encoding="utf-8")

            with self.assertRaises(NotADirectoryError):
                create_backup(source, dest_file)

    def test_sibling_directory_with_matching_prefix_is_allowed(self) -> None:
        with self._create_temp_dir() as tmp:
            root = Path(tmp)
            source = root / "data"
            source.mkdir()
            (source / "item.txt").write_text("ok", encoding="utf-8")
            backups = root / "data_backups"

            zip_path = create_backup(source, backups)

            self.assertTrue(zip_path.is_file())
            self.assertEqual(zip_path.parent, backups.resolve())

    def test_timestamp_collision_preserves_old_archive_and_creates_unique_names(self) -> None:
        with self._create_temp_dir() as tmp:
            root = Path(tmp)
            source = root / "proj"
            source.mkdir()
            target_file = source / "value.txt"
            backups = root / "backups"
            fixed_now = datetime(2026, 12, 26, 5, 24, 28)

            with mock.patch("autotutor.backup.datetime") as mock_dt:
                mock_dt.now.return_value = fixed_now

                target_file.write_text("v1", encoding="utf-8")
                first = create_backup(source, backups)

                target_file.write_text("v2", encoding="utf-8")
                second = create_backup(source, backups)

                target_file.write_text("v3", encoding="utf-8")
                third = create_backup(source, backups)

            self.assertEqual(first.name, "proj_20261226_052428.zip")
            self.assertEqual(second.name, "proj_20261226_052428_1.zip")
            self.assertEqual(third.name, "proj_20261226_052428_2.zip")
            self.assertEqual(len({first, second, third}), 3)
            self.assertEqual(list(backups.glob("*.tmp")), [])

            for path, expected in ((first, "v1"), (second, "v2"), (third, "v3")):
                with ZipFile(path, "r") as archive:
                    self.assertEqual(archive.read("value.txt").decode("utf-8"), expected)

    def test_publish_archive_windows_fallback_when_hardlink_unsupported(self) -> None:
        with self._create_temp_dir() as tmp:
            root = Path(tmp)
            source = root / "proj"
            source.mkdir()
            target_file = source / "value.txt"
            backups = root / "backups"
            fixed_now = datetime(2026, 12, 26, 5, 24, 28)

            real_rename = os.rename
            attempted_targets: list[str] = []

            def windows_like_rename(src: str | os.PathLike[str], dst: str | os.PathLike[str]) -> None:
                dst_path = Path(dst)
                attempted_targets.append(dst_path.name)
                # Verify source is already a complete zip before publishing.
                with ZipFile(src, "r") as archive:
                    self.assertEqual(archive.read("value.txt").decode("utf-8"), "v2")
                # Simulate Windows no-overwrite semantics if running tests on POSIX.
                if os.name != "nt" and dst_path.exists():
                    raise FileExistsError(errno.EEXIST, "destination exists", str(dst_path))
                real_rename(src, dst)

            with mock.patch("autotutor.backup.datetime") as mock_dt:
                mock_dt.now.return_value = fixed_now

                target_file.write_text("v1", encoding="utf-8")
                first = create_backup(source, backups)

                target_file.write_text("v2", encoding="utf-8")
                with (
                    mock.patch("autotutor.backup._is_windows", return_value=True),
                    mock.patch(
                        "autotutor.backup.os.link",
                        side_effect=OSError(errno.ENOTSUP, "hard links unsupported"),
                    ),
                    mock.patch("autotutor.backup.os.rename", side_effect=windows_like_rename),
                ):
                    second = create_backup(source, backups)

            self.assertEqual(first.name, "proj_20261226_052428.zip")
            self.assertEqual(second.name, "proj_20261226_052428_1.zip")
            self.assertEqual(
                attempted_targets,
                ["proj_20261226_052428.zip", "proj_20261226_052428_1.zip"],
            )
            self.assertEqual(list(backups.glob("*.tmp")), [])
            with ZipFile(first, "r") as archive:
                self.assertEqual(archive.read("value.txt").decode("utf-8"), "v1")
            with ZipFile(second, "r") as archive:
                self.assertEqual(archive.read("value.txt").decode("utf-8"), "v2")

    def test_publish_archive_windows_fallback_skips_duplicates_without_o_excl(self) -> None:
        with self._create_temp_dir() as tmp:
            destination = Path(tmp).resolve()
            (destination / "proj_20261226_052428.zip").write_bytes(b"existing-0")
            (destination / "proj_20261226_052428_1.zip").write_bytes(b"existing-1")
            temp_path = destination / ".proj_20261226_052428_abc.zip.tmp"
            temp_path.write_bytes(b"complete-payload")

            real_rename = os.rename

            def windows_like_rename(src: str | os.PathLike[str], dst: str | os.PathLike[str]) -> None:
                if os.name != "nt" and Path(dst).exists():
                    raise FileExistsError(errno.EEXIST, "destination exists", str(dst))
                real_rename(src, dst)

            with (
                mock.patch("autotutor.backup._is_windows", return_value=True),
                mock.patch(
                    "autotutor.backup.os.link",
                    side_effect=NotImplementedError("hard links unavailable"),
                ),
                mock.patch(
                    "autotutor.backup.os.open",
                    side_effect=AssertionError("os.open placeholder must not be used"),
                ),
                mock.patch("autotutor.backup.os.rename", side_effect=windows_like_rename),
            ):
                published = _publish_archive(
                    temp_path, destination, "proj", "20261226_052428"
                )

            self.assertEqual(published.name, "proj_20261226_052428_2.zip")
            self.assertFalse(temp_path.exists())
            self.assertEqual(
                (destination / "proj_20261226_052428.zip").read_bytes(), b"existing-0"
            )
            self.assertEqual(
                (destination / "proj_20261226_052428_1.zip").read_bytes(), b"existing-1"
            )
            self.assertEqual(published.read_bytes(), b"complete-payload")

    def test_publish_archive_windows_fallback_exception_cleans_temp_file(self) -> None:
        with self._create_temp_dir() as tmp:
            root = Path(tmp)
            source = root / "proj"
            source.mkdir()
            (source / "value.txt").write_text("v1", encoding="utf-8")
            backups = root / "backups"
            fixed_now = datetime(2026, 12, 26, 5, 24, 28)

            with (
                mock.patch("autotutor.backup.datetime") as mock_dt,
                mock.patch("autotutor.backup._is_windows", return_value=True),
                mock.patch(
                    "autotutor.backup.os.link",
                    side_effect=OSError(errno.ENOTSUP, "hard links unsupported"),
                ),
                mock.patch(
                    "autotutor.backup.os.rename",
                    side_effect=OSError(errno.EACCES, "rename denied"),
                ),
            ):
                mock_dt.now.return_value = fixed_now
                with self.assertRaises(OSError) as ctx:
                    create_backup(source, backups)

            self.assertEqual(ctx.exception.errno, errno.EACCES)
            self.assertEqual(list(backups.iterdir()), [])

    def test_publish_archive_posix_fallback_fails_explicitly_without_publishing(self) -> None:
        for link_error in (
            OSError(errno.ENOTSUP, "hard links unsupported"),
            NotImplementedError("hard links unavailable"),
        ):
            with self.subTest(link_error=type(link_error).__name__):
                with self._create_temp_dir() as tmp:
                    root = Path(tmp)
                    source = root / "proj"
                    source.mkdir()
                    (source / "value.txt").write_text("v2", encoding="utf-8")
                    backups = root / "backups"
                    backups.mkdir()
                    existing = backups / "proj_20261226_052428.zip"
                    existing.write_bytes(b"keep-existing")
                    fixed_now = datetime(2026, 12, 26, 5, 24, 28)

                    with (
                        mock.patch("autotutor.backup.datetime") as mock_dt,
                        mock.patch("autotutor.backup._is_windows", return_value=False),
                        mock.patch("autotutor.backup.os.link", side_effect=link_error),
                        mock.patch(
                            "autotutor.backup.os.rename",
                            side_effect=AssertionError("os.rename must not run on POSIX fallback"),
                        ),
                    ):
                        mock_dt.now.return_value = fixed_now
                        with self.assertRaises(RuntimeError) as ctx:
                            create_backup(source, backups)

                    self.assertIs(ctx.exception.__cause__, link_error)
                    self.assertEqual(sorted(p.name for p in backups.iterdir()), [existing.name])
                    self.assertEqual(existing.read_bytes(), b"keep-existing")

    def test_publish_archive_posix_refuses_without_placeholder_direct(self) -> None:
        with self._create_temp_dir() as tmp:
            destination = Path(tmp).resolve()
            temp_path = destination / ".proj_20261226_052428_abc.zip.tmp"
            temp_path.write_bytes(b"complete-payload")

            with (
                mock.patch("autotutor.backup._is_windows", return_value=False),
                mock.patch(
                    "autotutor.backup.os.link",
                    side_effect=OSError(errno.EOPNOTSUPP, "hard links unsupported"),
                ),
                mock.patch(
                    "autotutor.backup.os.open",
                    side_effect=AssertionError("os.open placeholder must not be used"),
                ),
                mock.patch(
                    "autotutor.backup.os.replace",
                    side_effect=AssertionError("os.replace must not be used"),
                ),
            ):
                with self.assertRaises(RuntimeError):
                    _publish_archive(temp_path, destination, "proj", "20261226_052428")

            self.assertEqual([p.name for p in destination.iterdir()], [temp_path.name])

    def test_publish_archive_non_unsupported_oserror_does_not_use_fallback(self) -> None:
        with self._create_temp_dir() as tmp:
            root = Path(tmp)
            source = root / "proj"
            source.mkdir()
            (source / "value.txt").write_text("v1", encoding="utf-8")
            backups = root / "backups"

            with (
                mock.patch("autotutor.backup._is_windows", return_value=True),
                mock.patch(
                    "autotutor.backup.os.link",
                    side_effect=OSError(errno.EACCES, "permission denied"),
                ),
                mock.patch(
                    "autotutor.backup.os.rename",
                    side_effect=AssertionError("fallback must not run for unrelated errors"),
                ),
            ):
                with self.assertRaises(OSError) as ctx:
                    create_backup(source, backups)

            self.assertEqual(ctx.exception.errno, errno.EACCES)
            self.assertEqual(list(backups.iterdir()), [])

    def test_failed_backup_publishes_no_archive_and_cleans_temp_file(self) -> None:
        with self._create_temp_dir() as tmp:
            root = Path(tmp)
            source = root / "proj"
            source.mkdir()
            (source / "a.txt").write_text("one", encoding="utf-8")
            (source / "b.txt").write_text("two", encoding="utf-8")
            backups = root / "backups"

            original_write = ZipFile.write
            calls = 0

            def failing_write(self_zip: ZipFile, *args: object, **kwargs: object) -> None:
                nonlocal calls
                calls += 1
                if calls == 2:
                    raise RuntimeError("simulated write failure")
                original_write(self_zip, *args, **kwargs)

            with mock.patch("zipfile.ZipFile.write", new=failing_write):
                with self.assertRaisesRegex(RuntimeError, "simulated write failure"):
                    create_backup(source, backups)

            self.assertEqual(list(backups.iterdir()), [])

    def test_safe_unlink_verifies_directory_type_and_inode(self) -> None:
        with self._create_temp_dir() as tmp:
            root = Path(tmp)
            expected_dir = (root / "expected").resolve()
            expected_dir.mkdir()
            other_dir = (root / "other").resolve()
            other_dir.mkdir()

            outside_file = other_dir / "outside.tmp"
            outside_file.write_text("outside", encoding="utf-8")
            _safe_unlink(outside_file, expected_dir)
            self.assertTrue(outside_file.exists())

            subdir = expected_dir / "subdir"
            subdir.mkdir()
            _safe_unlink(subdir, expected_dir)
            self.assertTrue(subdir.exists())

            original = expected_dir / "temp.zip.tmp"
            original.write_text("original", encoding="utf-8")
            original_stat = original.lstat()

            other = expected_dir / "other.zip.tmp"
            other.write_text("other", encoding="utf-8")
            other_stat = other.lstat()
            if original_stat.st_ino != 0 and other_stat.st_ino != 0:
                _safe_unlink(other, expected_dir, original_stat)
                self.assertTrue(other.exists())

            _safe_unlink(other, expected_dir, other_stat)
            self.assertFalse(other.exists())
            _safe_unlink(original, expected_dir, original_stat)
            self.assertFalse(original.exists())

    def test_safe_unlink_refuses_symlink(self) -> None:
        with self._create_temp_dir() as tmp:
            root = Path(tmp)
            expected_dir = (root / "expected").resolve()
            expected_dir.mkdir()
            target = root / "target.txt"
            target.write_text("keep", encoding="utf-8")
            link = expected_dir / "fake.zip.tmp"
            try:
                link.symlink_to(target)
            except (OSError, NotImplementedError) as exc:
                self.skipTest(f"Symlinks unavailable in this environment: {exc}")

            _safe_unlink(link, expected_dir)
            self.assertTrue(link.is_symlink())
            self.assertTrue(target.exists())

    def test_skips_symlinks_pointing_outside_source(self) -> None:
        with self._create_temp_dir() as tmp:
            root = Path(tmp)
            source = root / "source"
            source.mkdir()
            (source / "keep.txt").write_text("safe", encoding="utf-8")

            outside = root / "outside"
            outside.mkdir()
            outside_file = outside / "secret.txt"
            outside_file.write_text("secret", encoding="utf-8")

            try:
                (source / "outside_file.txt").symlink_to(outside_file)
                (source / "outside_dir").symlink_to(outside, target_is_directory=True)
                (source / "broken.txt").symlink_to(root / "missing.txt")
            except (OSError, NotImplementedError) as exc:
                self.skipTest(f"Symlinks unavailable in this environment: {exc}")

            zip_path = create_backup(source, root / "backups")

            with ZipFile(zip_path, "r") as archive:
                self.assertEqual(archive.namelist(), ["keep.txt"])
                self.assertEqual(archive.read("keep.txt").decode("utf-8"), "safe")

    def test_empty_source_creates_empty_valid_zip(self) -> None:
        with self._create_temp_dir() as tmp:
            root = Path(tmp)
            source = root / "empty"
            source.mkdir()
            backups = root / "backups"

            zip_path = create_backup(source, backups)

            self.assertTrue(zip_path.is_file())
            self.assertEqual(list(backups.glob("*.tmp")), [])
            with ZipFile(zip_path, "r") as archive:
                self.assertEqual(archive.namelist(), [])


if __name__ == "__main__":
    unittest.main()
