import errno
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase, mock

from autotutor.file_organizer import (
    _move_without_overwrite,
    _validate_destination_parent,
    category_for_file,
    organize_files,
    plan_file_moves,
    unique_destination,
)


class FileOrganizerTests(TestCase):
    def test_plan_file_moves_groups_files_by_extension(self) -> None:
        with TemporaryDirectory() as temp_dir:
            folder = Path(temp_dir)
            notes = folder / "notes.txt"
            photo = folder / "photo.jpg"
            notes.write_text("hello", encoding="utf-8")
            photo.write_text("image placeholder", encoding="utf-8")

            plans = plan_file_moves(folder)

            destinations = {plan.source.name: plan.destination for plan in plans}
            self.assertEqual(destinations["notes.txt"], folder / "Documents" / "notes.txt")
            self.assertEqual(destinations["photo.jpg"], folder / "Images" / "photo.jpg")

    def test_organize_files_dry_run_does_not_move_files(self) -> None:
        with TemporaryDirectory() as temp_dir:
            folder = Path(temp_dir)
            notes = folder / "notes.txt"
            notes.write_text("hello", encoding="utf-8")

            organize_files(folder, apply_changes=False)

            self.assertTrue(notes.exists())
            self.assertFalse((folder / "Documents" / "notes.txt").exists())

    def test_organize_files_apply_moves_files(self) -> None:
        with TemporaryDirectory() as temp_dir:
            folder = Path(temp_dir)
            notes = folder / "notes.txt"
            notes.write_text("hello", encoding="utf-8")

            organize_files(folder, apply_changes=True)

            self.assertFalse(notes.exists())
            self.assertTrue((folder / "Documents" / "notes.txt").exists())

    def test_unique_destination_avoids_existing_files(self) -> None:
        with TemporaryDirectory() as temp_dir:
            folder = Path(temp_dir)
            destination = folder / "Documents" / "notes.txt"
            destination.parent.mkdir()
            destination.write_text("existing", encoding="utf-8")

            result = unique_destination(destination)

            self.assertEqual(result, folder / "Documents" / "notes_2.txt")

    def test_rejects_invalid_custom_category_paths(self) -> None:
        invalid_categories = (
            "",
            "   ",
            ".",
            "..",
            "../outside",
            "sub/nested",
            "sub\\nested",
            "/abs",
            "C:\\abs",
            "bad\x00name",
        )
        with TemporaryDirectory() as temp_dir:
            folder = Path(temp_dir)
            notes = folder / "notes.txt"
            notes.write_text("hello", encoding="utf-8")

            for bad_category in invalid_categories:
                with self.subTest(category=bad_category):
                    rules = {".txt": bad_category}
                    with self.assertRaises(ValueError):
                        category_for_file(notes, rules)
                    with self.assertRaises(ValueError):
                        organize_files(folder, apply_changes=True, category_map=rules)
                    self.assertTrue(notes.exists())

    def test_rejects_symlink_category_dir_pointing_outside_root(self) -> None:
        with TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            folder = root / "source"
            outside = root / "outside"
            folder.mkdir()
            outside.mkdir()
            notes = folder / "notes.txt"
            photo = folder / "photo.jpg"
            notes.write_text("hello", encoding="utf-8")
            photo.write_text("image", encoding="utf-8")

            docs_link = folder / "Documents"
            try:
                docs_link.symlink_to(outside, target_is_directory=True)
            except (OSError, NotImplementedError) as exc:
                self.skipTest(f"Symlinks unavailable in this environment: {exc}")

            with self.assertRaises(ValueError):
                plan_file_moves(folder)
            with self.assertRaises(ValueError):
                organize_files(folder, apply_changes=True)

            self.assertTrue(notes.exists())
            self.assertTrue(photo.exists())
            self.assertFalse((folder / "Images").exists())
            self.assertEqual(list(outside.iterdir()), [])

    def test_rejects_reparse_category_dir_before_any_move(self) -> None:
        with TemporaryDirectory() as temp_dir:
            folder = Path(temp_dir)
            notes = folder / "notes.txt"
            photo = folder / "photo.jpg"
            notes.write_text("hello", encoding="utf-8")
            photo.write_text("image", encoding="utf-8")

            def fake_reparse(path: Path) -> bool:
                return path.name == "Images"

            with mock.patch(
                "autotutor.file_organizer._is_reparse_link", side_effect=fake_reparse
            ):
                with self.assertRaises(ValueError):
                    organize_files(folder, apply_changes=True)

            self.assertTrue(notes.exists())
            self.assertTrue(photo.exists())
            self.assertFalse((folder / "Documents").exists())
            self.assertFalse((folder / "Images").exists())

    def test_rejects_category_dir_becoming_reparse_after_plan(self) -> None:
        with TemporaryDirectory() as temp_dir:
            folder = Path(temp_dir)
            notes = folder / "notes.txt"
            photo = folder / "photo.jpg"
            notes.write_text("hello", encoding="utf-8")
            photo.write_text("image", encoding="utf-8")

            planned = plan_file_moves(folder)

            def fake_reparse(path: Path) -> bool:
                return path.name == "Images"

            with (
                mock.patch("autotutor.file_organizer.plan_file_moves", return_value=planned),
                mock.patch("autotutor.file_organizer._is_reparse_link", side_effect=fake_reparse),
            ):
                with self.assertRaises(ValueError):
                    organize_files(folder, apply_changes=True)

            self.assertTrue(notes.exists())
            self.assertTrue(photo.exists())
            self.assertFalse((folder / "Documents").exists())
            self.assertFalse((folder / "Images").exists())

    def test_validate_destination_parent_rejects_resolved_path_outside_root(self) -> None:
        with TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            source_root = (root / "source").resolve()
            outside = (root / "outside").resolve()
            source_root.mkdir()
            outside.mkdir()

            with self.assertRaises(ValueError):
                _validate_destination_parent(source_root, outside)
            with self.assertRaises(ValueError):
                _validate_destination_parent(source_root, source_root)

    def test_post_plan_destination_collision_does_not_overwrite(self) -> None:
        with TemporaryDirectory() as temp_dir:
            folder = Path(temp_dir)
            notes = folder / "notes.txt"
            notes.write_text("new", encoding="utf-8")

            planned = plan_file_moves(folder)
            destination = folder / "Documents" / "notes.txt"
            destination.parent.mkdir()
            destination.write_text("existing", encoding="utf-8")

            with mock.patch("autotutor.file_organizer.plan_file_moves", return_value=planned):
                with self.assertRaises(FileExistsError):
                    organize_files(folder, apply_changes=True)

            self.assertEqual(destination.read_text(encoding="utf-8"), "existing")
            self.assertEqual(notes.read_text(encoding="utf-8"), "new")

    def test_move_without_overwrite_fallback_respects_platform(self) -> None:
        with TemporaryDirectory() as temp_dir:
            folder = Path(temp_dir)
            source = folder / "notes.txt"
            dest_dir = folder / "Documents"
            dest_dir.mkdir()
            destination = dest_dir / "notes.txt"
            source.write_text("new", encoding="utf-8")
            destination.write_text("existing", encoding="utf-8")

            with (
                mock.patch("autotutor.file_organizer._is_windows", return_value=False),
                mock.patch(
                    "autotutor.file_organizer.os.link",
                    side_effect=OSError(errno.ENOTSUP, "hard links unsupported"),
                ),
                mock.patch(
                    "autotutor.file_organizer.os.rename",
                    side_effect=AssertionError("os.rename must not run on POSIX fallback"),
                ),
            ):
                with self.assertRaises(RuntimeError):
                    _move_without_overwrite(source, destination)

            self.assertEqual(destination.read_text(encoding="utf-8"), "existing")
            self.assertEqual(source.read_text(encoding="utf-8"), "new")

            real_rename = os.rename

            def windows_like_rename(
                src: str | os.PathLike[str], dst: str | os.PathLike[str]
            ) -> None:
                if os.name != "nt" and Path(dst).exists():
                    raise FileExistsError(errno.EEXIST, "destination exists", str(dst))
                real_rename(src, dst)

            with (
                mock.patch("autotutor.file_organizer._is_windows", return_value=True),
                mock.patch(
                    "autotutor.file_organizer.os.link",
                    side_effect=OSError(errno.ENOTSUP, "hard links unsupported"),
                ),
                mock.patch(
                    "autotutor.file_organizer.os.rename", side_effect=windows_like_rename
                ),
            ):
                with self.assertRaises(FileExistsError):
                    _move_without_overwrite(source, destination)

            self.assertEqual(destination.read_text(encoding="utf-8"), "existing")
            self.assertEqual(source.read_text(encoding="utf-8"), "new")

            destination.unlink()
            with (
                mock.patch("autotutor.file_organizer._is_windows", return_value=True),
                mock.patch(
                    "autotutor.file_organizer.os.link",
                    side_effect=OSError(errno.ENOTSUP, "hard links unsupported"),
                ),
                mock.patch(
                    "autotutor.file_organizer.os.rename", side_effect=windows_like_rename
                ),
            ):
                _move_without_overwrite(source, destination)

            self.assertFalse(source.exists())
            self.assertEqual(destination.read_text(encoding="utf-8"), "new")

    def test_organize_files_dry_run_returns_plan_without_creating_dirs(self) -> None:
        with TemporaryDirectory() as temp_dir:
            folder = Path(temp_dir)
            notes = folder / "notes.txt"
            photo = folder / "photo.jpg"
            notes.write_text("hello", encoding="utf-8")
            photo.write_text("image", encoding="utf-8")

            plans = organize_files(folder, apply_changes=False)

            self.assertEqual(
                [(p.source, p.destination) for p in plans],
                [
                    (notes, folder / "Documents" / "notes.txt"),
                    (photo, folder / "Images" / "photo.jpg"),
                ],
            )
            self.assertTrue(notes.exists())
            self.assertTrue(photo.exists())
            self.assertFalse((folder / "Documents").exists())
            self.assertFalse((folder / "Images").exists())
