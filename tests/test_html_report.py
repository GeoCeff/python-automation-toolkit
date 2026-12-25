import base64
from contextlib import redirect_stderr, redirect_stdout
from hashlib import sha256
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase, mock

from autotutor.cli import main
from autotutor.file_organizer import MovePlan
from autotutor.html_report import render_organize_html_report, summarize_move_plans


class HtmlReportTests(TestCase):
    def test_summarize_move_plans_tracks_relative_names_counts_and_conflicts(self) -> None:
        plans = [
            MovePlan(
                source=Path("/synthetic/source/notes.txt"),
                destination=Path("/synthetic/source/Documents/notes.txt"),
            ),
            MovePlan(
                source=Path("/synthetic/source/report.txt"),
                destination=Path("/synthetic/source/Documents/report_2.txt"),
            ),
            MovePlan(
                source=Path("/synthetic/source/photo.jpg"),
                destination=Path("/synthetic/source/Images/photo.jpg"),
            ),
        ]

        summary = summarize_move_plans(plans)

        self.assertEqual(summary.total_count, 3)
        self.assertEqual(summary.category_counts, {"Documents": 2, "Images": 1})
        self.assertEqual(summary.renamed_count, 1)
        self.assertEqual(summary.entries[0].source_name, "notes.txt")
        self.assertEqual(summary.entries[0].category, "Documents")
        self.assertEqual(summary.entries[0].destination_name, "notes.txt")
        self.assertFalse(summary.entries[0].renamed)
        self.assertEqual(summary.entries[1].relative_destination, "Documents/report_2.txt")
        self.assertTrue(summary.entries[1].renamed)

    def test_render_html_report_escapes_dynamic_fields_and_hides_absolute_paths(self) -> None:
        secret_root = Path("/private/user/secret_folder")
        evil_name = '<img src=x onerror=alert("xss")>&quote\'.txt'
        evil_dest = '<img src=x onerror=alert("xss")>&quote\'_2.txt'
        evil_category = 'Docs & <Notes> "1"'
        plans = [
            MovePlan(
                source=secret_root / evil_name,
                destination=secret_root / evil_category / evil_dest,
            ),
            MovePlan(
                source=secret_root / "photo.jpg",
                destination=secret_root / "Images" / "photo.jpg",
            ),
        ]

        html = render_organize_html_report(plans)

        self.assertIn("<!DOCTYPE html>", html)
        self.assertIn('<html lang="en">', html)
        self.assertIn("Read-only preview", html)
        self.assertIn("Renamed (conflict)", html)
        self.assertIn("Images", html)
        self.assertNotIn(str(secret_root), html)
        self.assertNotIn("secret_folder", html)
        self.assertNotIn(evil_name, html)
        self.assertNotIn(evil_dest, html)
        self.assertNotIn(evil_category, html)
        self.assertIn(
            "&lt;img src=x onerror=alert(&quot;xss&quot;)&gt;&amp;quote&#x27;.txt",
            html,
        )
        self.assertIn(
            "&lt;img src=x onerror=alert(&quot;xss&quot;)&gt;&amp;quote&#x27;_2.txt",
            html,
        )
        self.assertIn(
            "Docs &amp; &lt;Notes&gt; &quot;1&quot;",
            html,
        )
        self.assertIn('id="search-input"', html)
        self.assertIn('id="category-filter"', html)
        self.assertIn('id="reset-filters"', html)
        self.assertIn('id="filter-empty-state"', html)
        self.assertIn("default-src 'none'", html)
        self.assertIn("script-src 'sha256-", html)
        self.assertNotIn("http://", html)
        self.assertNotIn("https://", html)
        self.assertNotIn("fetch(", html)
        self.assertNotIn("XMLHttpRequest", html)

    def test_render_html_report_sort_control_is_labelled_and_hidden_without_js(self) -> None:
        html = render_organize_html_report(
            [
                MovePlan(
                    source=Path("/synthetic/source/notes.txt"),
                    destination=Path("/synthetic/source/Documents/notes.txt"),
                )
            ]
        )

        self.assertIn('<div id="sort-field" class="field" hidden>', html)
        self.assertIn('<label for="sort-order">Sort preview</label>', html)
        self.assertIn('<select id="sort-order" aria-describedby="sort-help">', html)
        self.assertIn('<p id="sort-help" class="sort-help" hidden>', html)
        self.assertIn("It never moves files or changes the plan.", html)
        options = [
            '<option value="">Plan order (default)</option>',
            '<option value="renamed">Conflict-renamed first</option>',
            '<option value="filename">Source filename (A to Z)</option>',
            '<option value="category">Category (A to Z)</option>',
        ]
        positions = [html.index(option) for option in options]
        self.assertEqual(positions, sorted(positions))

    def test_render_html_report_keeps_plan_order_and_csp_matches_script(self) -> None:
        plans = [
            MovePlan(
                source=Path("/synthetic/source/zebra.txt"),
                destination=Path("/synthetic/source/Documents/zebra.txt"),
            ),
            MovePlan(
                source=Path("/synthetic/source/apple.jpg"),
                destination=Path("/synthetic/source/Images/apple_1.jpg"),
            ),
        ]
        original_plans = list(plans)

        html = render_organize_html_report(plans)

        self.assertEqual(plans, original_plans)
        self.assertLess(
            html.index('data-source="zebra.txt"'),
            html.index('data-source="apple.jpg"'),
        )
        script = html.split("<script>", 1)[1].split("</script>", 1)[0]
        digest = base64.b64encode(sha256(script.encode("utf-8")).digest()).decode("ascii")
        self.assertIn(f"script-src 'sha256-{digest}'", html)
        for forbidden in ("localStorage", "sessionStorage", "fetch(", "XMLHttpRequest"):
            self.assertNotIn(forbidden, script)

    def test_render_html_report_handles_empty_plan(self) -> None:
        html = render_organize_html_report([])

        self.assertIn("No files to organize", html)
        self.assertIn("Showing 0 of 0 planned moves.", html)
        self.assertIn('id="moves-table-wrap"', html)
        self.assertIn("hidden", html)

    def test_cli_organize_html_prints_report_without_moving_files(self) -> None:
        with TemporaryDirectory() as temp_dir:
            folder = Path(temp_dir)
            docs_dir = folder / "Documents"
            docs_dir.mkdir()
            (docs_dir / "notes.txt").write_text("existing", encoding="utf-8")
            notes = folder / "notes.txt"
            photo = folder / "photo.jpg"
            notes.write_text("new notes", encoding="utf-8")
            photo.write_text("image", encoding="utf-8")

            stdout = StringIO()
            with redirect_stdout(stdout):
                exit_code = main(["organize", str(folder), "--format", "html"])

            output = stdout.getvalue()
            self.assertEqual(exit_code, 0)
            self.assertIn("<!DOCTYPE html>", output)
            self.assertIn("notes.txt", output)
            self.assertIn("Documents/notes_2.txt", output)
            self.assertIn("Renamed (conflict)", output)
            self.assertIn("Images/photo.jpg", output)
            self.assertNotIn(str(folder), output)
            self.assertNotIn(folder.name, output)
            self.assertTrue(notes.exists())
            self.assertTrue(photo.exists())
            self.assertFalse((folder / "Images").exists())
            self.assertEqual((docs_dir / "notes.txt").read_text(encoding="utf-8"), "existing")

    def test_cli_organize_html_empty_folder_prints_empty_state_html(self) -> None:
        with TemporaryDirectory() as temp_dir:
            folder = Path(temp_dir)

            stdout = StringIO()
            with redirect_stdout(stdout):
                exit_code = main(["organize", str(folder), "--format", "html"])

            output = stdout.getvalue()
            self.assertEqual(exit_code, 0)
            self.assertIn("<!DOCTYPE html>", output)
            self.assertIn("No files to organize", output)
            self.assertNotIn(str(folder), output)

    def test_cli_rejects_html_format_with_apply_before_any_move(self) -> None:
        with TemporaryDirectory() as temp_dir:
            folder = Path(temp_dir)
            notes = folder / "notes.txt"
            notes.write_text("hello", encoding="utf-8")

            stderr = StringIO()
            with (
                mock.patch("autotutor.cli.organize_files") as mock_organize,
                redirect_stderr(stderr),
            ):
                with self.assertRaises(SystemExit) as raised:
                    main(["organize", str(folder), "--format", "html", "--apply"])

            self.assertEqual(raised.exception.code, 2)
            self.assertIn("--format html cannot be used with --apply", stderr.getvalue())
            mock_organize.assert_not_called()
            self.assertTrue(notes.exists())
            self.assertFalse((folder / "Documents").exists())

    def test_cli_default_text_and_apply_behavior_unchanged(self) -> None:
        with TemporaryDirectory() as temp_dir:
            folder = Path(temp_dir)
            notes = folder / "notes.txt"
            notes.write_text("hello", encoding="utf-8")

            dry_out = StringIO()
            with redirect_stdout(dry_out):
                exit_code = main(["organize", str(folder)])

            self.assertEqual(exit_code, 0)
            self.assertIn("Would move:", dry_out.getvalue())
            self.assertTrue(notes.exists())

            apply_out = StringIO()
            with redirect_stdout(apply_out):
                exit_code = main(["organize", str(folder), "--apply"])

            self.assertEqual(exit_code, 0)
            self.assertIn("Moved:", apply_out.getvalue())
            self.assertFalse(notes.exists())
            self.assertTrue((folder / "Documents" / "notes.txt").exists())

    def test_cli_html_preserves_security_checks(self) -> None:
        with TemporaryDirectory() as temp_dir:
            folder = Path(temp_dir)
            notes = folder / "notes.txt"
            notes.write_text("hello", encoding="utf-8")

            def fake_reparse(path: Path) -> bool:
                return path.name == "Documents"

            with mock.patch(
                "autotutor.file_organizer._is_reparse_link", side_effect=fake_reparse
            ):
                with self.assertRaises(ValueError):
                    main(["organize", str(folder), "--format", "html"])

            self.assertTrue(notes.exists())
