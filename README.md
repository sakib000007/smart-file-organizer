# Smart File Organizer

A cross-platform Python CLI for organizing recordings, videos, documents and other files. Preview changes before applying them, rename batches, and find exact duplicates.

## Features

- Categorizes files by extension into Recordings, Videos, Documents, Images, Archives and Other.
- Recursively scans folders and avoids reprocessing the destination.
- Batch renames files in a selected folder with a prefix and sequence number.
- Finds exact duplicates using file size and SHA-256 content hashes.
- Defaults to preview mode for all file changes.
- Preserves existing files by choosing an available numbered filename.

## Requirements

Python 3.10 or newer. No runtime dependencies.

## Quick start

Clone or download this repository, then open a terminal in its directory.

```bash
python organizer.py organize "path/to/folder"
python organizer.py organize "path/to/folder" --apply
python organizer.py rename "path/to/folder" --prefix Meeting
python organizer.py rename "path/to/folder" --prefix Meeting --apply
python organizer.py duplicates "path/to/folder"
```

The default organization destination is a folder named `Organized` inside the selected folder. To choose a different subfolder, supply an absolute path with `--destination`.

```bash
python organizer.py organize "path/to/folder" --destination "path/to/folder/Sorted"
```

You can also install the command locally with `python -m pip install .` and run `smart-organizer --help`.

## Behavior and safety

Review the preview and keep a backup before using `--apply`. Organizing moves files, including files in nested directories. Empty source directories remain. Renaming processes only files directly in the selected folder and preserves extensions. Hidden files and directories and symbolic links are skipped. Duplicate detection only reports matches and never deletes files. Categories are based on extensions and do not inspect file contents. If an operation fails, earlier successful moves remain in place.

## Tests

```bash
python -m unittest discover -s tests -v
```

## License

MIT. See [LICENSE](LICENSE).
