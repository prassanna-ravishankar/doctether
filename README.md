# doctether

A CLI tool for managing LLM-generated documents by decoupling them from git repositories while preserving their contextual location.

[![Python](https://img.shields.io/badge/python-3.11%2B-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

## What + Why

When you generate documentation with LLMs (ChatGPT, Claude, etc.) directly in your project folders, those files create **git noise** and risk **accidental commits**. Moving them elsewhere breaks their contextual relationship to your code.

**doctether** solves this by:
- Moving files to centralized storage (`~/.doctether/storage/`)
- Creating symlinks in the original location (so files stay accessible)  
- Auto-ignoring symlinks from git (automatic `.gitignore` management)
- Enabling search across all your projects

Your workflow stays the same, but git stays clean.

## Installation

```bash
# Install as a uv tool (recommended)
uv tool install git+https://github.com/prassanna-ravishankar/doctether

# Or install with pip
pip install git+https://github.com/prassanna-ravishankar/doctether
```

> **Note:** `uv tool install` isolates the tool from project dependencies and adds it to PATH automatically. See [uv tools docs](https://docs.astral.sh/uv/guides/tools/#installing-tools).

**Upgrading:**
```bash
uv tool upgrade doctether
```

## Quick Start

```bash
# 1. Create a test document
echo "# My LLM-generated spec" > feature-spec.md

# 2. Register it with doctether  
dt register feature-spec.md
# → File moved to storage, symlink created as feature-spec-doctether.md
# → Automatically adds **-doctether.md to .gitignore

# 3. Verify it worked
dt list
# → Shows your registered document

# 4. File is still accessible at feature-spec-doctether.md
cat feature-spec-doctether.md
# → Content is there via symlink

# 5. Check git status  
git status
# → Clean! (symlinks auto-ignored)
```

**Note:** doctether automatically adds `**-doctether.md` to your `.gitignore` file when registering files in git repositories.

## Core Commands

### `dt register <file>`
Move a file to storage and create a symlink.

```bash
dt register my-document.md
# 🔗 Registering file: my-document.md
# 📁 Moving to storage: my-document_20250910_154206.md
# 🔗 Creating symlink: /project/my-document-doctether.md
# ✓ Added **-doctether.md to .gitignore
# ✅ Tethered: /project/my-document-doctether.md
# 📂 Repository: /project
```

### `dt list`  
Show all registered documents.

```bash
dt list
# Found 2 registered document(s):
# 
# feature-spec.md
#    Symlink: /project/feature-spec-doctether.md
#    Original: /project/feature-spec.md  
#    Repository: /project
#    Registered: 2025-09-10
#    ID: cbbc5342-981d-...
```

### `dt search <query>`
Find documents by name or path.

```bash
dt search "api"
# → Shows all documents matching "api"
```

### `dt version`
Show version information.

## Advanced Topics

<details>
<summary><strong>How It Works</strong></summary>

### System Architecture

doctether uses three components:

1. **Central Storage** (`~/.doctether/storage/`): Where files are physically stored
2. **Manifest** (`~/.doctether/manifest.json`): JSON database tracking all documents  
3. **Symlinks**: Lightweight pointers in your project directories

### File Workflow

**Before:**
```
your-project/
├── feature-spec.md          ← Shows in git status
└── .git/
```

**After `dt register feature-spec.md`:**
```
your-project/  
├── feature-spec-doctether.md → ~/.doctether/storage/feature-spec_20250910_135521.md
└── .git/

~/.doctether/
├── manifest.json             ← Tracks metadata
└── storage/
    └── feature-spec_20250910_135521.md  ← Actual file
```

</details>

<details>
<summary><strong>Directory Structure</strong></summary>

```
~/.doctether/
├── manifest.json      # Metadata database  
└── storage/           # Actual files
    ├── doc1_20250910_135521.md
    ├── doc2_20250910_140122.txt
    └── ...
```

</details>

<details>
<summary><strong>Manifest Format</strong></summary>

Each document entry contains:

```json
{
  "document-id": {
    "id": "cbbc5342-981d-4443-861a-490b038951f1",
    "original_path": "/path/to/project/feature-spec.md",
    "storage_filename": "feature-spec_20250910_135521.md", 
    "symlink_path": "/path/to/project/feature-spec-doctether.md",
    "repository_path": "/path/to/project",
    "registered_at": "2025-09-10T13:55:21.117102",
    "filename": "feature-spec.md"
  }
}
```

</details>

<details>
<summary><strong>Safety Features</strong></summary>

- **Validation**: Files validated before registration
- **Atomic Operations**: File moves and manifest updates are atomic  
- **Cleanup on Failure**: Automatic rollback if registration fails
- **Collision Detection**: Prevents overwriting existing files
- **Unique Storage Names**: Timestamp-based naming prevents conflicts

</details>

<details>
<summary><strong>Use Cases</strong></summary>

**LLM-Generated Documentation**
- Specs, docs, and notes from ChatGPT/Claude  
- Keep them contextual but outside version control

**Project Planning**  
- Architecture notes, brainstorming files
- Store alongside code without repo clutter

**Temporary References**
- API docs, external resources
- Organized by project, not in git

</details>

<details>
<summary><strong>Limitations</strong></summary>

- Local only (no cloud sync)
- Manual registration required  
- CLI only (no GUI)
- Individual use (not designed for teams)
- No document versioning

</details>

## Development

### Setup

```bash
git clone https://github.com/prassanna-ravishankar/doctether.git
cd doctether
uv sync
```

### Testing

```bash
# Test the CLI
uv run dt --help
uv run dt version

# Test with sample file
echo "# Test" > test.md
uv run dt register test.md
uv run dt list
```

### Requirements

- Python 3.11+
- [uv](https://github.com/astral-sh/uv) (recommended) or pip

---

**License:** MIT

**Contributing:** Issues and pull requests welcome.

**Support:** Check this README → Search existing issues → Create new issue

<div align="center">
Made with ❤️ for developers who use LLMs to enhance their workflow
</div>