# Code to Obsidian Note Converter

This project converts Python source files into separate Markdown notes for Obsidian. It parses Python code into logical sections such as imports, globals, classes, methods, API routes, and functions, then writes each section as its own note.

## What it does

The workflow is split between two scripts:

- [parser.py](parser.py): parses Python source code with libcst and extracts structured sections.
- [converter.py](converter.py): reads configuration, creates Obsidian notes from the extracted sections, and writes them into an Obsidian vault directory.

## Supported input

- Python files only
- Works with:
  - specific files listed in configuration
  - folders processed without recursion
  - folders processed recursively

## Requirements

Install dependencies:

```bash
pip install -r requirements.txt
```

Python 3.8+ is recommended.

## Configuration

The converter reads [config.json](config.json).

Example structure:

```json
{
  "MAIN_PROJECT_DIRECTORY": "C:/path/to/project",
  "OBSIDIAN_DIRECTORY": "C:/path/to/obsidian/vault",
  "TEMPLATE_FILE": "C:/path/to/python_template.md",
  "CODE_FILES": [
    "test/subclasses.py"
  ],
  "FOLDERS_NO_RECURSION": [],
  "FOLDERS_RECURSIVE": []
}
```

### Configuration fields

- `MAIN_PROJECT_DIRECTORY`: root directory of the source project
- `OBSIDIAN_DIRECTORY`: target Obsidian vault folder
- `TEMPLATE_FILE`: Markdown template used for each generated note
- `CODE_FILES`: paths to Python files to process. May be relative to `MAIN_PROJECT_DIRECTORY` or absolute.
- `FOLDERS_NO_RECURSION`: folders whose Python files should be processed without recursing into subfolders
- `FOLDERS_RECURSIVE`: folders whose Python files should be processed recursively

## Template file

Each generated note is based on a Markdown template. The template should include:

- a frontmatter-like section with a `directory:` field
- a code fence that starts with ```python

The converter replaces the `directory:` line with the relative directory of the source file and inserts the extracted code into the Python code block.

## How the converter works

When you run the script, it will:

1. Load the configuration.
2. Clean the target Obsidian directory:
   - remove files that do not contain `__unique__` in the name
   - preserve `.canvas` files
   - remove empty folders
3. Parse the selected Python files.
4. Create a folder for each source file inside the Obsidian vault.
5. Generate notes for the detected sections:
   - base file: full original source file
   - imports
   - global setup
   - main block
   - functions
   - API route functions
   - classes and class methods

## Output structure

For each processed source file, the converter creates a folder named after the file and writes notes inside it. Typical output includes:

- `_BASE.md`
- `_IMPORTS.md`
- `_GLOBAL_SETUP.md`
- `_MAIN_BLOCK.md`
- function-specific notes
- API notes such as `API_<function_name>.md`
- class notes and method notes, including hierarchical names for nested classes

## Running the converter

From the project directory, run:

```bash
python converter.py
```

The script will process the files and folders listed in `config.json`.

## Notes and behavior

- The parser uses `libcst`, which provides a robust syntax tree for Python code.
- Class methods are grouped under their parent class.
- Nested classes are tracked with a hierarchical path.
- The converter preserves files with `__unique__` in the name and `.canvas` files during cleanup.
- `requirements.txt` declares the required packages, including `libcst` and optional test dependencies used by `test/subclasses.py`.

## Example usage

1. Update `config.json` to point to your source project, Obsidian vault, and template.
2. Create or update your Markdown template file.
3. Run:

```bash
python converter.py
```

4. Open the generated notes in Obsidian.

## Troubleshooting

- If the script reports that a path is missing, verify the values in the JSON config.
- If no notes are created, confirm that the listed files or folders actually contain Python files.
- If the template is not formatted correctly, the generated notes may not render as expected.

## Development process

This project was developed with AI-assisted coding. I used AI tools to speed up implementation, but reviewed, tested, modified, and debugged the code myself.