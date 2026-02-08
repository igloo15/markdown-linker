# Markdown Header Linker

A Python script that automatically converts text matching markdown headers into internal links.

## Features

- **Automatic Link Creation**: Finds text matching your headers and converts them to clickable markdown links
- **GitHub-Style Anchors**: Creates anchors compatible with GitHub markdown rendering
- **Smart Matching**: Avoids linking text that's already in links or headers
- **[Cross-File Linking](#cross-file-linking)**: Optional support for linking to headers in other markdown files
- **Customizable**: Case-sensitive matching, whole-word vs partial matching
- **Safe**: Dry-run mode to preview changes before applying them

## Requirements

- Python 3.6 or higher
- No external dependencies (uses only standard library)

## Installation

Simply download the `markdown_header_linker.py` script. No [installation](#installation) needed!

```bash
chmod +x markdown_header_linker.py
```

## Usage

### Basic Usage

Process all `.md` files in the current directory:

```bash
python markdown_header_linker.py
```

### Process a Specific Directory

```bash
python markdown_header_linker.py -d /path/to/docs
```

### Command-Line Options

```
-d, --directory PATH      Directory containing markdown files (default: current)
-p, --pattern PATTERN     File pattern to match (default: *.md)
-r, --recursive           Recursively process subdirectories
--case-sensitive          Enable case-sensitive matching
--match-partial           Match partial words (default: whole words only)
--cross-file              Enable [cross-file linking](#cross-file-linking)
--dry-run                 Preview changes without modifying files
```

### Examples

**Preview changes without modifying files:**
```bash
python markdown_header_linker.py --dry-run
```

**Recursively process all subdirectories:**
```bash
python markdown_header_linker.py -r
```

**Recursively process with [cross-file linking](#cross-file-linking):**
```bash
python markdown_header_linker.py -r --cross-file
```

**Enable case-sensitive matching:**
```bash
python markdown_header_linker.py --case-sensitive
```

**Link to headers across multiple files:**
```bash
python markdown_header_linker.py --cross-file
```

**Process only files matching a pattern:**
```bash
python markdown_header_linker.py -p "README*.md"
```

**Process a documentation folder recursively:**
```bash
python markdown_header_linker.py -d ./docs -r --dry-run
```

## How It Works

### Example

Given this markdown file:

```markdown
# Installation Guide

Follow the [Installation Guide](#installation-guide) to get started.

## Prerequisites

Make sure you have the [Prerequisites](#prerequisites) installed.

## Setup

The [Setup](#setup) process is simple.
```

The script will convert it to:

```markdown
# Installation Guide

Follow the [Installation Guide](#installation-guide) to get started.

## Prerequisites

Make sure you have the [Prerequisites](#prerequisites) installed.

## Setup

The [Setup](#setup) process is simple.
```

### Anchor Generation

Headers are converted to anchors using GitHub's style:
- Convert to lowercase
- Replace spaces with hyphens
- Remove special characters
- [Example](#example): `## My Great Header!` → `#my-great-header`

## Smart Features

### Avoids Over-Linking

The script intelligently avoids:
- Creating links inside header lines themselves
- Creating links inside existing markdown links
- Matching very short headers (less than 3 characters)

### Longest Match First

When you have headers like "[Setup](#setup)" and "[Setup](#setup) Guide", the script will match "[Setup](#setup) Guide" first to avoid partial matches.

### Whole Word Matching

By default, the script only matches whole words. "[Setup](#setup)" won't match "Setups" unless you use `--match-partial`.

## Cross-File Linking

When enabled with `--cross-file`, the script will:
1. Collect all headers from all markdown files
2. Link to headers in the same file using `#anchor`
3. Link to headers in other files using `filename.md#anchor`

[Example](#example):
```bash
python markdown_header_linker.py --cross-file
```

If `guide.md` contains a header "[Installation](#installation)" and `readme.md` mentions "[Installation](#installation)", the script will create a link: `[Installation](guide.md#installation)`.

## Safety

### Dry Run Mode

Always test with `--dry-run` first:

```bash
python markdown_header_linker.py --dry-run
```

This shows what would be changed without modifying any files.

### Backup Your Files

Before running the script on important files, make sure you have backups or are using version control (git).

## Limitations

- The script modifies files in place. Use `--dry-run` first or have backups!
- Very common words as headers (like "Note" or "See") might create many links
- Doesn't handle duplicate headers in the same file
- Assumes GitHub-style markdown [anchor generation](#anchor-generation)

## Tips

1. **Start with dry-run**: Always test with `--dry-run` first
2. **Use descriptive headers**: Headers like "Introduction to [Setup](#setup) Process" work better than just "[Setup](#setup)"
3. **Version control**: Use git or another VCS when processing multiple files
4. **Specific patterns**: Use `-p` to process only certain files if needed

## License

MIT [License](#license) - feel free to use and modify as needed!
