from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from autotutor.file_organizer import organize_files, plan_file_moves, unique_destination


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
