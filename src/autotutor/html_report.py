from __future__ import annotations

import base64
import hashlib
from collections import Counter
from collections.abc import Sequence
from dataclasses import dataclass
from html import escape

from .file_organizer import MovePlan

_STYLE = """
:root {
  color-scheme: light dark;
  --bg: #f6f7f9;
  --surface: #ffffff;
  --surface-subtle: #f0f2f5;
  --text: #161b22;
  --text-muted: #4b5563;
  --border: #d0d7de;
  --accent: #0969da;
  --accent-bg: #ddf4ff;
  --accent-text: #0550ae;
  --warn-bg: #fff4d6;
  --warn-border: #d4a72c;
  --warn-text: #6e4700;
  --ok-bg: #dafbe1;
  --ok-border: #4ac26b;
  --ok-text: #116329;
  --focus: #0969da;
  --radius: 10px;
}

@media (prefers-color-scheme: dark) {
  :root {
    --bg: #0d1117;
    --surface: #161b22;
    --surface-subtle: #21262d;
    --text: #e6edf3;
    --text-muted: #9da7b3;
    --border: #30363d;
    --accent: #58a6ff;
    --accent-bg: #12263f;
    --accent-text: #79c0ff;
    --warn-bg: #3b2a06;
    --warn-border: #9e6a03;
    --warn-text: #f2cc60;
    --ok-bg: #12261e;
    --ok-border: #2ea043;
    --ok-text: #7ee787;
    --focus: #58a6ff;
  }
}

*,
*::before,
*::after {
  box-sizing: border-box;
}

[hidden] {
  display: none !important;
}

body {
  margin: 0;
  font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
  line-height: 1.5;
  background: var(--bg);
  color: var(--text);
}

.skip-link {
  position: absolute;
  left: -9999px;
  top: 0;
  z-index: 100;
  padding: 0.6rem 1rem;
  background: var(--accent);
  color: #ffffff;
  font-weight: 600;
  text-decoration: none;
  border-radius: 0 0 6px 0;
}

.skip-link:focus {
  left: 0;
}

.container {
  max-width: 72rem;
  margin: 0 auto;
  padding: 1.5rem 1.25rem 2.5rem;
}

.page-header {
  display: flex;
  flex-wrap: wrap;
  align-items: flex-start;
  justify-content: space-between;
  gap: 1rem;
  margin-bottom: 1.5rem;
}

.page-header h1 {
  margin: 0 0 0.35rem;
  font-size: clamp(1.5rem, 2.5vw, 2rem);
  line-height: 1.2;
}

.subtitle {
  margin: 0;
  color: var(--text-muted);
  font-size: 0.95rem;
}

.readonly-pill {
  display: inline-flex;
  align-items: center;
  padding: 0.35rem 0.75rem;
  border-radius: 999px;
  border: 1px solid var(--ok-border);
  background: var(--ok-bg);
  color: var(--ok-text);
  font-size: 0.82rem;
  font-weight: 600;
  white-space: nowrap;
}

.stats-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(11rem, 1fr));
  gap: 0.85rem;
  margin-bottom: 1.25rem;
}

.stat-card {
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: var(--radius);
  padding: 0.95rem 1.1rem;
}

.stat-label {
  margin: 0 0 0.2rem;
  font-size: 0.82rem;
  color: var(--text-muted);
  font-weight: 600;
}

.stat-value {
  margin: 0;
  font-size: 1.55rem;
  font-weight: 700;
  line-height: 1.15;
  font-variant-numeric: tabular-nums;
}

.panel {
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: var(--radius);
  padding: 1.1rem;
  margin-bottom: 1.25rem;
}

.panel-title {
  margin: 0 0 0.75rem;
  font-size: 1rem;
  font-weight: 600;
}

.chip-group {
  display: flex;
  flex-wrap: wrap;
  gap: 0.5rem;
}

.chip {
  appearance: none;
  display: inline-flex;
  align-items: center;
  gap: 0.45rem;
  padding: 0.42rem 0.78rem;
  border: 1px solid var(--border);
  border-radius: 999px;
  background: var(--surface-subtle);
  color: var(--text);
  font: inherit;
  font-size: 0.88rem;
  font-weight: 500;
  cursor: pointer;
}

.chip:hover {
  border-color: var(--accent);
}

.chip[aria-pressed="true"] {
  background: var(--accent-bg);
  border-color: var(--accent);
  color: var(--accent-text);
  font-weight: 600;
}

.chip-count {
  display: inline-block;
  padding: 0.05rem 0.42rem;
  border-radius: 999px;
  background: var(--surface);
  border: 1px solid var(--border);
  font-size: 0.78rem;
  font-variant-numeric: tabular-nums;
  color: var(--text);
}

.toolbar {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(12rem, 1fr));
  gap: 0.85rem;
  align-items: end;
}

.sort-help {
  margin: 0.6rem 0 0;
  font-size: 0.84rem;
  color: var(--text-muted);
}

.field {
  display: flex;
  flex-direction: column;
  gap: 0.3rem;
}

.field label {
  font-size: 0.85rem;
  font-weight: 600;
  color: var(--text);
}

.field input,
.field select,
.btn-reset {
  min-height: 2.45rem;
  padding: 0.45rem 0.7rem;
  border: 1px solid var(--border);
  border-radius: 7px;
  background: var(--surface);
  color: var(--text);
  font: inherit;
  font-size: 0.92rem;
}

.btn-reset {
  padding: 0.45rem 1rem;
  background: var(--surface-subtle);
  font-weight: 600;
  cursor: pointer;
  white-space: nowrap;
}

.btn-reset:hover:not(:disabled) {
  border-color: var(--accent);
  color: var(--accent-text);
}

.btn-reset:disabled {
  opacity: 0.55;
  cursor: not-allowed;
}

:is(a, button, input, select):focus-visible {
  outline: 3px solid var(--focus);
  outline-offset: 2px;
}

.results-status {
  margin: 0.85rem 0 0;
  font-size: 0.88rem;
  color: var(--text-muted);
}

.table-wrap {
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: var(--radius);
  overflow-x: auto;
}

table {
  width: 100%;
  border-collapse: collapse;
  text-align: left;
  font-size: 0.92rem;
}

caption.sr-only {
  position: absolute;
  width: 1px;
  height: 1px;
  padding: 0;
  margin: -1px;
  overflow: hidden;
  clip: rect(0, 0, 0, 0);
  white-space: nowrap;
  border: 0;
}

thead th {
  padding: 0.75rem 1rem;
  background: var(--surface-subtle);
  border-bottom: 1px solid var(--border);
  font-size: 0.82rem;
  text-transform: uppercase;
  letter-spacing: 0.03em;
  color: var(--text-muted);
  white-space: nowrap;
}

tbody td {
  padding: 0.75rem 1rem;
  border-bottom: 1px solid var(--border);
  vertical-align: middle;
  overflow-wrap: anywhere;
}

tbody tr:last-child td {
  border-bottom: none;
}

tbody tr:hover {
  background: var(--surface-subtle);
}

.filename {
  font-weight: 600;
}

.dest-path {
  font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
  font-size: 0.86rem;
  background: var(--surface-subtle);
  padding: 0.15rem 0.4rem;
  border-radius: 5px;
  word-break: break-word;
}

.category-badge,
.status-badge {
  display: inline-block;
  padding: 0.18rem 0.55rem;
  border-radius: 999px;
  font-size: 0.8rem;
  font-weight: 600;
  border: 1px solid var(--border);
  white-space: nowrap;
}

.category-badge {
  background: var(--accent-bg);
  border-color: var(--accent);
  color: var(--accent-text);
}

.status-planned {
  background: var(--surface-subtle);
  color: var(--text-muted);
}

.status-renamed {
  background: var(--warn-bg);
  border-color: var(--warn-border);
  color: var(--warn-text);
}

.empty-state {
  background: var(--surface);
  border: 1px dashed var(--border);
  border-radius: var(--radius);
  padding: 2.25rem 1.25rem;
  text-align: center;
}

.empty-state h2 {
  margin: 0 0 0.4rem;
  font-size: 1.15rem;
}

.empty-state p {
  margin: 0;
  color: var(--text-muted);
  font-size: 0.94rem;
}

.page-footer {
  margin-top: 1.5rem;
  font-size: 0.84rem;
  color: var(--text-muted);
  text-align: center;
}

@media (max-width: 640px) {
  .container {
    padding: 1rem 0.85rem 2rem;
  }

  .toolbar {
    grid-template-columns: 1fr;
  }

  .btn-reset {
    width: 100%;
  }

  .table-wrap {
    border: none;
    background: transparent;
    overflow: visible;
  }

  table,
  thead,
  tbody,
  tr,
  td {
    display: block;
    width: 100%;
  }

  thead {
    position: absolute;
    width: 1px;
    height: 1px;
    padding: 0;
    margin: -1px;
    overflow: hidden;
    clip: rect(0, 0, 0, 0);
    white-space: nowrap;
    border: 0;
  }

  tbody tr {
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: var(--radius);
    margin-bottom: 0.75rem;
    padding: 0.35rem 0.85rem;
  }

  tbody td {
    display: flex;
    flex-wrap: wrap;
    justify-content: space-between;
    align-items: center;
    gap: 0.4rem 0.75rem;
    padding: 0.5rem 0;
    border-bottom: 1px solid var(--border);
  }

  tbody td:last-child {
    border-bottom: none;
  }

  tbody td::before {
    content: attr(data-label);
    font-size: 0.78rem;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.03em;
    color: var(--text-muted);
  }
}

@media print {
  .skip-link,
  .toolbar-panel,
  .chip-group {
    display: none !important;
  }

  body {
    background: #ffffff;
    color: #000000;
  }

  .stat-card,
  .panel,
  .table-wrap,
  .empty-state {
    border-color: #cccccc;
    background: #ffffff;
  }
}
""".strip()

_SCRIPT_BODY = """(function () {
  "use strict";

  var searchInput = document.getElementById("search-input");
  var categorySelect = document.getElementById("category-filter");
  var resetButton = document.getElementById("reset-filters");
  var statusEl = document.getElementById("results-status");
  var filterEmptyEl = document.getElementById("filter-empty-state");
  var tableWrapEl = document.getElementById("moves-table-wrap");
  var chipButtons = Array.prototype.slice.call(
    document.querySelectorAll("[data-category-chip]")
  );
  var rows = Array.prototype.slice.call(
    document.querySelectorAll("tr[data-move-row]")
  );
  var totalRows = rows.length;
  var sortSelect = document.getElementById("sort-order");
  var sortFieldEl = document.getElementById("sort-field");
  var sortHelpEl = document.getElementById("sort-help");

  if (totalRows === 0) {
    return;
  }

  function compareText(attribute) {
    return function (a, b) {
      var left = (a.getAttribute(attribute) || "").toLowerCase();
      var right = (b.getAttribute(attribute) || "").toLowerCase();
      if (left === right) {
        return 0;
      }
      return left < right ? -1 : 1;
    };
  }

  var comparators = {
    renamed: function (a, b) {
      var left = a.getAttribute("data-renamed") === "true" ? 0 : 1;
      var right = b.getAttribute("data-renamed") === "true" ? 0 : 1;
      return left - right;
    },
    filename: compareText("data-source"),
    category: compareText("data-category")
  };

  function applySort() {
    var compare = sortSelect ? comparators[sortSelect.value] : null;
    var body = rows[0].parentNode;
    rows
      .map(function (row, index) {
        return { row: row, index: index };
      })
      .sort(function (a, b) {
        return (compare ? compare(a.row, b.row) : 0) || a.index - b.index;
      })
      .forEach(function (item) {
        body.appendChild(item.row);
      });
  }

  function syncChips(selectedCategory) {
    chipButtons.forEach(function (button) {
      var chipCategory = button.getAttribute("data-category-chip") || "";
      button.setAttribute(
        "aria-pressed",
        chipCategory === selectedCategory ? "true" : "false"
      );
    });
  }

  function updateStatus(visibleCount) {
    if (!statusEl) {
      return;
    }
    var noun = totalRows === 1 ? "move" : "moves";
    statusEl.textContent =
      "Showing " + visibleCount + " of " + totalRows + " planned " + noun + ".";
  }

  function applyFilters() {
    var query = searchInput ? searchInput.value.trim().toLowerCase() : "";
    var category = categorySelect ? categorySelect.value : "";
    var visibleCount = 0;

    rows.forEach(function (row) {
      var source = (row.getAttribute("data-source") || "").toLowerCase();
      var dest = (row.getAttribute("data-dest") || "").toLowerCase();
      var rowCategory = row.getAttribute("data-category") || "";
      var rowCategoryLower = rowCategory.toLowerCase();
      var target = rowCategoryLower + "/" + dest;

      var matchesCategory = category === "" || rowCategory === category;
      var matchesQuery =
        query === "" ||
        source.indexOf(query) !== -1 ||
        dest.indexOf(query) !== -1 ||
        rowCategoryLower.indexOf(query) !== -1 ||
        target.indexOf(query) !== -1;

      var visible = matchesCategory && matchesQuery;
      row.hidden = !visible;
      if (visible) {
        visibleCount += 1;
      }
    });

    syncChips(category);

    var hasFilter = query !== "" || category !== "";
    if (filterEmptyEl) {
      filterEmptyEl.hidden = visibleCount !== 0;
    }
    if (tableWrapEl) {
      tableWrapEl.hidden = visibleCount === 0;
    }
    if (resetButton) {
      resetButton.disabled = !hasFilter;
    }
    updateStatus(visibleCount);
  }

  function resetFilters() {
    if (searchInput) {
      searchInput.value = "";
    }
    if (categorySelect) {
      categorySelect.value = "";
    }
    applyFilters();
  }

  if (searchInput) {
    searchInput.addEventListener("input", applyFilters);
  }
  if (categorySelect) {
    categorySelect.addEventListener("change", applyFilters);
  }
  if (resetButton) {
    resetButton.addEventListener("click", resetFilters);
  }
  chipButtons.forEach(function (button) {
    button.addEventListener("click", function () {
      if (categorySelect) {
        categorySelect.value = button.getAttribute("data-category-chip") || "";
      }
      applyFilters();
    });
  });
  if (sortSelect) {
    sortSelect.addEventListener("change", applySort);
    if (sortFieldEl) {
      sortFieldEl.hidden = false;
    }
    if (sortHelpEl) {
      sortHelpEl.hidden = false;
    }
    applySort();
  }

  applyFilters();
})();"""

_SCRIPT_HASH = base64.b64encode(
    hashlib.sha256(_SCRIPT_BODY.encode("utf-8")).digest()
).decode("ascii")


@dataclass(frozen=True)
class PlannedMoveView:
    source_name: str
    category: str
    destination_name: str
    renamed: bool

    @property
    def relative_destination(self) -> str:
        return f"{self.category}/{self.destination_name}"


@dataclass(frozen=True)
class OrganizeReportSummary:
    entries: tuple[PlannedMoveView, ...]
    category_counts: dict[str, int]
    renamed_count: int

    @property
    def total_count(self) -> int:
        return len(self.entries)


def _esc(value: str) -> str:
    return escape(value, quote=True)


def summarize_move_plans(plans: Sequence[MovePlan]) -> OrganizeReportSummary:
    """Build relative, read-only summary data from MovePlan objects."""
    entries: list[PlannedMoveView] = []
    counts: Counter[str] = Counter()
    renamed_count = 0

    for plan in plans:
        source_name = plan.source.name
        category = plan.destination.parent.name or "Uncategorized"
        destination_name = plan.destination.name
        renamed = source_name != destination_name

        entries.append(
            PlannedMoveView(
                source_name=source_name,
                category=category,
                destination_name=destination_name,
                renamed=renamed,
            )
        )
        counts[category] += 1
        if renamed:
            renamed_count += 1

    return OrganizeReportSummary(
        entries=tuple(entries),
        category_counts=dict(sorted(counts.items())),
        renamed_count=renamed_count,
    )


def _render_status_text(total_count: int) -> str:
    noun = "move" if total_count == 1 else "moves"
    return f"Showing {total_count} of {total_count} planned {noun}."


def _render_category_chips(summary: OrganizeReportSummary) -> str:
    parts = [
        (
            '<button type="button" class="chip" data-category-chip="" '
            'aria-pressed="true">'
            f'All <span class="chip-count">{summary.total_count}</span>'
            "</button>"
        )
    ]
    for category, count in summary.category_counts.items():
        escaped_category = _esc(category)
        parts.append(
            '<button type="button" class="chip" '
            f'data-category-chip="{escaped_category}" aria-pressed="false">'
            f'{escaped_category} <span class="chip-count">{count}</span>'
            "</button>"
        )
    return "\n          ".join(parts)


def _render_category_options(summary: OrganizeReportSummary) -> str:
    parts = [f'<option value="">All categories ({summary.total_count})</option>']
    for category, count in summary.category_counts.items():
        escaped_category = _esc(category)
        parts.append(
            f'<option value="{escaped_category}">{escaped_category} ({count})</option>'
        )
    return "\n              ".join(parts)


def _render_rows(entries: tuple[PlannedMoveView, ...]) -> str:
    rows: list[str] = []
    for entry in entries:
        source_escaped = _esc(entry.source_name)
        category_escaped = _esc(entry.category)
        dest_escaped = _esc(entry.destination_name)
        relative_dest_escaped = _esc(entry.relative_destination)
        renamed_attr = "true" if entry.renamed else "false"
        if entry.renamed:
            status_html = (
                '<span class="status-badge status-renamed" '
                'title="Renamed to avoid overwriting an existing file">'
                "Renamed (conflict)"
                "</span>"
            )
        else:
            status_html = '<span class="status-badge status-planned">Planned</span>'

        rows.append(
            f'<tr data-move-row data-source="{source_escaped}" '
            f'data-category="{category_escaped}" data-dest="{dest_escaped}" '
            f'data-renamed="{renamed_attr}">\n'
            f'              <td data-label="Source"><span class="filename">{source_escaped}</span></td>\n'
            f'              <td data-label="Category"><span class="category-badge">{category_escaped}</span></td>\n'
            f'              <td data-label="Destination"><code class="dest-path">{relative_dest_escaped}</code></td>\n'
            f'              <td data-label="Status">{status_html}</td>\n'
            "            </tr>"
        )
    return "\n            ".join(rows)


def render_organize_html_report(plans: Sequence[MovePlan]) -> str:
    """Render a standalone, read-only HTML dry-run report for planned file moves."""
    summary = summarize_move_plans(plans)
    chips_html = _render_category_chips(summary)
    options_html = _render_category_options(summary)
    rows_html = _render_rows(summary.entries)
    status_text = _render_status_text(summary.total_count)
    table_hidden_attr = " hidden" if summary.total_count == 0 else ""

    if summary.total_count == 0:
        empty_section_html = (
            '<section id="empty-state" class="empty-state" role="status" '
            'aria-live="polite">\n'
            "        <h2>No files to organize</h2>\n"
            "        <p>This dry run found no files that need to be moved.</p>\n"
            "      </section>"
        )
    else:
        empty_section_html = ""

    csp = (
        "default-src 'none'; "
        "style-src 'unsafe-inline'; "
        f"script-src 'sha256-{_SCRIPT_HASH}'; "
        "base-uri 'none'; "
        "form-action 'none'"
    )

    return f"""<!DOCTYPE html>
<html lang="en">
  <head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <meta http-equiv="Content-Security-Policy" content="{csp}">
    <title>File Organizer Dry-Run Report</title>
    <style>
{_STYLE}
    </style>
  </head>
  <body>
    <a class="skip-link" href="#main-content">Skip to report</a>
    <div class="container">
      <header class="page-header">
        <div>
          <h1 id="report-title">File Organizer Dry-Run Report</h1>
          <p class="subtitle">Read-only preview &mdash; no files were moved, renamed, or deleted.</p>
        </div>
        <span class="readonly-pill" role="note">Read-only preview</span>
      </header>

      <main id="main-content" aria-labelledby="report-title">
        <section class="stats-grid" aria-label="Summary counts">
          <div class="stat-card">
            <p class="stat-label">Planned moves</p>
            <p class="stat-value">{summary.total_count}</p>
          </div>
          <div class="stat-card">
            <p class="stat-label">Categories</p>
            <p class="stat-value">{len(summary.category_counts)}</p>
          </div>
          <div class="stat-card">
            <p class="stat-label">Renamed on conflict</p>
            <p class="stat-value">{summary.renamed_count}</p>
          </div>
        </section>

        <section class="panel" aria-labelledby="categories-heading">
          <h2 id="categories-heading" class="panel-title">Counts by category</h2>
          <div class="chip-group" role="group" aria-label="Filter by category">
          {chips_html}
          </div>
        </section>

        <section class="panel toolbar-panel" aria-label="Filter planned moves">
          <div class="toolbar">
            <div class="field">
              <label for="search-input">Search files or categories</label>
              <input id="search-input" type="search" autocomplete="off" placeholder="Filter by filename or category...">
            </div>
            <div class="field">
              <label for="category-filter">Category</label>
              <select id="category-filter">
              {options_html}
              </select>
            </div>
            <div id="sort-field" class="field" hidden>
              <label for="sort-order">Sort preview</label>
              <select id="sort-order" aria-describedby="sort-help">
                <option value="">Plan order (default)</option>
                <option value="renamed">Conflict-renamed first</option>
                <option value="filename">Source filename (A to Z)</option>
                <option value="category">Category (A to Z)</option>
              </select>
            </div>
            <button id="reset-filters" type="button" class="btn-reset" disabled>Clear filters</button>
          </div>
          <p id="sort-help" class="sort-help" hidden>Sorting only changes the display order of this preview. It never moves files or changes the plan.</p>
          <p id="results-status" class="results-status" role="status" aria-live="polite">{status_text}</p>
        </section>

        {empty_section_html}

        <section id="filter-empty-state" class="empty-state" role="status" aria-live="polite" hidden>
          <h2>No matching planned moves</h2>
          <p>Try a different search term or category, or select Clear filters to view all planned moves.</p>
        </section>

        <section id="moves-table-wrap" class="table-wrap" aria-label="Planned file moves"{table_hidden_attr}>
          <table>
            <caption class="sr-only">Planned file moves showing source basename, destination category, relative destination path, and conflict rename status.</caption>
            <thead>
              <tr>
                <th scope="col">Source</th>
                <th scope="col">Category</th>
                <th scope="col">Destination</th>
                <th scope="col">Status</th>
              </tr>
            </thead>
            <tbody>
            {rows_html}
            </tbody>
          </table>
        </section>
      </main>

      <footer class="page-footer">
        <p>Generated locally from dry-run plan data only. Relative names are shown; no absolute paths or external assets are included.</p>
      </footer>
    </div>
    <script>{_SCRIPT_BODY}</script>
  </body>
</html>
"""
