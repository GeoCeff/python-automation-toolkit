# Lesson 1: Automate Files

## Goal

Build a script that organizes files into folders based on their extensions.

Example:

```text
invoice.pdf      -> Documents/invoice.pdf
photo.jpg        -> Images/photo.jpg
notes.txt        -> Documents/notes.txt
archive.zip      -> Archives/archive.zip
```

## Automation Idea

A good file automation should be careful. This lesson uses a dry run first, so you can see what would happen before files are moved.

The core steps are:

1. Scan a folder.
2. Skip directories.
3. Decide a category from each file extension.
4. Build a move plan.
5. Apply the move plan only when `--apply` is used.

## Run It

Preview the move plan with the included sample files:

```powershell
autotutor organize sample_files
```

Actually move files:

```powershell
autotutor organize sample_files --apply
```

## Read the Code

Open `src/autotutor/file_organizer.py`.

Notice how the code separates planning from moving:

- `plan_file_moves(...)` decides what should happen.
- `organize_files(...)` performs the moves only when requested.

This separation makes the automation safer and easier to test.

## Challenge

Add a new category for code files:

```python
".py": "Code"
```

Then create a sample `.py` file in `sample_files` and test the organizer again.
