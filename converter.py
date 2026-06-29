# Implementation of code to obsidian note converter

import json
import os
import shutil
from pathlib import Path
import re
from parser import extract_code_sections

def load_config(config_path):
    """Load the configuration file and return the config dictionary"""
    try:
        with open(config_path, 'r') as f:
            config = json.load(f)
        return config
    except FileNotFoundError:
        print(f"Error: Configuration file not found at {config_path}")
        return None
    except json.JSONDecodeError:
        print(f"Error: Invalid JSON in configuration file {config_path}")
        return None

def get_paths_from_config(config):
    """Extract all relevant paths from the configuration"""
    if not config:
        return None
        
    paths = {
        "main_dir": Path(config.get("MAIN_PROJECT_DIRECTORY", "")),
        "obsidian_dir": Path(config.get("OBSIDIAN_DIRECTORY", "")),
        "template_file": Path(config.get("TEMPLATE_FILE", "")),
        "code_files": config.get("CODE_FILES", []),
        "no_recursion_folders": config.get("FOLDERS_NO_RECURSION", []),
        "recursive_folders": config.get("FOLDERS_RECURSIVE", [])
    }
    
    # Validate required paths
    if not paths["main_dir"].exists():
        print(f"Error: Main project directory not found at {paths['main_dir']}")
        return None
        
    if not paths["obsidian_dir"].exists():
        print(f"Warning: Obsidian directory not found at {paths['obsidian_dir']}. It will be created.")
    
    if not paths["template_file"].exists():
        print(f"Error: Template file not found at {paths['template_file']}")
        return None
        
    return paths

def clean_vault_directory(vault_dir):
    """Clean the vault directory by removing files not containing '__unique__' and removing empty folders.
    Preserve .canvas files."""
    if not os.path.exists(vault_dir):
        print(f"Vault directory does not exist: {vault_dir}")
        return
        
    print(f"\nCleaning vault directory: {vault_dir}")
    
    # Remove non-unique files (preserve files with __unique__ in name and .canvas files)
    files_removed = 0
    for root, dirs, files in os.walk(vault_dir, topdown=False):
        for file in files:
            file_path = os.path.join(root, file)
            # Check if file should be preserved
            preserve = "__unique__" in file or file.endswith(".canvas")
            if not preserve:
                try:
                    os.remove(file_path)
                    files_removed += 1
                    print(f"Removed file: {file_path}")
                except OSError as e:
                    print(f"Error removing file {file_path}: {e}")
    
    # Remove empty folders
    folders_removed = 0
    for root, dirs, files in os.walk(vault_dir, topdown=False):
        for dir_name in dirs:
            dir_path = os.path.join(root, dir_name)
            if not os.listdir(dir_path):  # Check if directory is empty
                try:
                    os.rmdir(dir_path)
                    folders_removed += 1
                    print(f"Removed empty folder: {dir_path}")
                except OSError as e:
                    print(f"Error removing directory {dir_path}: {e}")
    
    print(f"Cleaned vault directory: {files_removed} files and {folders_removed} folders removed.")
    return files_removed, folders_removed

def load_template(template_path):
    """Load the markdown template file"""
    try:
        with open(template_path, 'r', encoding='utf-8') as f:
            template = f.read()
        return template
    except FileNotFoundError:
        print(f"Error: Template file not found at {template_path}")
        return None

def get_file_relative_path(main_dir, file_path):
    """Get the relative path of a file from the main project directory"""
    try:
        # Convert Windows paths to forward slashes for consistency
        main_dir_str = str(main_dir).replace('\\', '/')
        file_path_str = str(file_path).replace('\\', '/')
        
        # If file_path is already relative, just return it
        if not os.path.isabs(file_path_str):
            return file_path_str

        # Get relative path
        if file_path_str.startswith(main_dir_str):
            relative_path = file_path_str[len(main_dir_str):].lstrip('/')
            return relative_path
        else:
            print(f"Warning: File {file_path_str} is not within the main directory {main_dir_str}")
            return file_path_str
    except Exception as e:
        print(f"Error getting relative path: {e}")
        return str(file_path)

def create_obsidian_note(template, code_content, file_path, note_type, class_name=None, method_name=None, hierarchical_path=None):
    """Create an Obsidian note for a section of code
    
    Args:
        template (str): Template content
        code_content (str): Code content
        file_path (str): Source file path
        note_type (str): Section type (function, class, imports, etc.)
        class_name (str, optional): Class name if section is a class or method
        method_name (str, optional): Method name if section is a method
        hierarchical_path (list, optional): Full hierarchical path for nested classes
    
    Returns:
        tuple: (note name, note content)
    """
    # Determine the note name based on type
    if note_type == "base":
        note_name = "_BASE"
    elif note_type == "imports":
        note_name = "_IMPORTS"
    elif note_type == "global_setup":
        note_name = "_GLOBAL_SETUP"
    elif note_type == "main_block":
        note_name = "_MAIN_BLOCK"
    elif note_type == "api_function":
        note_name = f"API_{method_name}"
    elif note_type == "function":
        note_name = method_name
    elif note_type == "full_class":
        # Use hierarchical path if available
        if hierarchical_path:
            note_name = f"{'__'.join(hierarchical_path)}"
        else:
            note_name = class_name
    elif note_type == "class_init":
        # Use hierarchical path if available
        if hierarchical_path:
            note_name = f"{'__'.join(hierarchical_path)} __init__"
        else:
            note_name = f"{class_name} __init__"
    elif note_type == "class_initialization":
        # Use hierarchical path if available
        if hierarchical_path:
            note_name = f"{'__'.join(hierarchical_path)}_initialization"
        else:
            note_name = f"{class_name}_initialization"
    elif note_type == "class_method":
        # Use hierarchical path if available
        if hierarchical_path:
            note_name = f"{'__'.join(hierarchical_path)}_{method_name}"
        else:
            note_name = f"{class_name}_{method_name}"
    else:
        note_name = f"{note_type}_{method_name}"
    
    # Get the relative directory for the frontmatter
    file_dir = os.path.dirname(file_path)
    relative_dir = os.path.basename(file_dir) if file_dir else ""
    
    # Find the directory: line in the template and update it
    lines = template.split('\n')
    for i, line in enumerate(lines):
        if line.strip().startswith('directory:'):
            lines[i] = f"directory: {relative_dir}"
    
    # Update template with directory and get ready for code insertion
    template_with_dir = '\n'.join(lines)
    content = template_with_dir.replace('```python', f'```python\n{code_content}')
    
    return note_name, content

def process_hierarchical_classes(file_path, target_dir, template, sections, full_path):
    """Process classes in a hierarchical manner, starting from top-level classes.
    For each class level:
    1. Display the full class
    2. Display __init__ method
    3. Display all other methods
    4. Then proceed to display all direct subclasses
    
    Returns the number of notes created.
    """
    notes_created = 0
    
    # Get all classes with their hierarchical information
    class_tree = sections["class_tree"]
    
    # Find top-level classes (those with no parent)
    top_level_classes = {cls: data for cls, data in class_tree.items() 
                         if data.get("parent") is None and len(data.get("hierarchy_path", [])) == 1}
    
    # Create a mapping of (parent_name, class_name) -> class_code for nested classes
    nested_class_map = {}
    for parent_name, cls_code in sections.get("nested_classes", []):
        match = re.search(r'class\s+([a-zA-Z0-9_]+)', cls_code)
        if match:
            class_name = match.group(1)
            nested_class_map[(parent_name, class_name)] = cls_code
    
    # Process classes level by level
    def process_class_level(classes_dict, level=0):
        nonlocal notes_created
        
        # Sort classes by name for consistent output
        for cls_name, cls_data in sorted(classes_dict.items()):
            # Get hierarchical path for this class
            hierarchy_path = cls_data.get("hierarchy_path", [cls_name])
            
            # Find the class code - either from main classes or nested classes
            class_code = None
            
            # For top-level classes, get from sections["classes"]
            if level == 0:
                for cls_code in sections["classes"]:
                    match = re.search(r'class\s+([a-zA-Z0-9_]+)', cls_code)
                    if match and match.group(1) == cls_name:
                        class_code = cls_code
                        break
            else:
                # For nested classes, find the parent class name
                parent_name = cls_data.get("parent")
                # Look up in our nested class map
                if parent_name and (parent_name, cls_name) in nested_class_map:
                    class_code = nested_class_map[(parent_name, cls_name)]
            
            # Create full class note if we found the class code
            if class_code:
                note_name, content = create_obsidian_note(
                    template, class_code, full_path, "full_class", 
                    class_name=cls_name, hierarchical_path=hierarchy_path
                )
                note_path = os.path.join(target_dir, f"{note_name}.md")
                with open(note_path, 'w', encoding='utf-8') as f:
                    f.write(content)
                notes_created += 1
                print(f"Created note: {note_path}")
            
            # 2. Process methods (__init__ has special handling with class initialization)
            initializer_code_flag = False
            for method_code in cls_data["methods"]:
                match = re.search(r'def\s+([a-zA-Z0-9_]+)\s*\(', method_code)
                if match:
                    method_name = match.group(1)
                    if method_name == "__init__":
                        # Prepend class initialization code to __init__ method
                        if cls_data["docstring"]:
                            code_text = cls_data["docstring"] + "\n\n" + method_code
                        else:
                            code_text = method_code
                        note_name, content = create_obsidian_note(
                            template, code_text, full_path, "class_init", 
                            class_name=cls_name, hierarchical_path=hierarchy_path
                        )
                        initializer_code_flag = True
                    else:
                        note_name, content = create_obsidian_note(
                            template, method_code, full_path, "class_method",
                            class_name=cls_name, method_name=method_name,
                            hierarchical_path=hierarchy_path
                        )
                    # Write the note to the target directory
                    note_path = os.path.join(target_dir, f"{note_name}.md")
                    with open(note_path, 'w', encoding='utf-8') as f:
                        f.write(content)
                    notes_created += 1
                    print(f"Created note: {note_path}")
            
            # If no __init__ method found and docstring exists, create a class initialization note
            if not initializer_code_flag and cls_data["docstring"]:
                #print("Creating class initialization note for:\n", cls_data["docstring"])
                note_name, content = create_obsidian_note(
                    template, cls_data["docstring"], full_path, "class_initialization", 
                    class_name=cls_name, hierarchical_path=hierarchy_path
                )
                # Write the note to the target directory
                note_path = os.path.join(target_dir, f"{note_name}.md")
                with open(note_path, 'w', encoding='utf-8') as f:
                    f.write(content)
                notes_created += 1
                print(f"Created note: {note_path}")
            
            # Find direct subclasses (classes whose parent is this class)
            direct_subclasses = {
                subcls: subdata for subcls, subdata in class_tree.items()
                if subdata.get("parent") == cls_name
            }
            
            # If this class has subclasses, process them next
            if direct_subclasses:
                # For next level processing, pass direct subclasses
                process_class_level(direct_subclasses, level + 1)
    
    # Start processing from top-level classes
    process_class_level(top_level_classes)
    
    return notes_created

def process_python_file(file_path, main_dir, obsidian_dir, template):
    """Process a Python file and create Obsidian notes from its code sections"""
    try:
        # Get the relative path
        relative_path = get_file_relative_path(main_dir, file_path)
        print(f"\nProcessing file: {relative_path}")
        
        # Create the full file path
        full_path = os.path.join(main_dir, relative_path) if not os.path.isabs(file_path) else file_path
        
        # Check if file exists
        if not os.path.exists(full_path):
            print(f"Error: File not found at {full_path}")
            return False
        
        # Read file content
        with open(full_path, 'r', encoding='utf-8') as f:
            code = f.read()
        
        # Extract code sections
        sections = extract_code_sections(code)
        
        # Create target directory in Obsidian vault
        file_name = os.path.basename(relative_path)
        target_dir = os.path.join(obsidian_dir, os.path.dirname(relative_path), file_name)
        os.makedirs(target_dir, exist_ok=True)
        print(f"Created directory: {target_dir}")
        
        notes_created = 0
        
        # Create base file (original content)
        note_name, content = create_obsidian_note(template, code, full_path, "base")
        note_path = os.path.join(target_dir, f"{note_name}.md")
        with open(note_path, 'w', encoding='utf-8') as f:
            f.write(content)
        notes_created += 1
        print(f"Created note: {note_path}")
        
        # Create imports note
        if sections["imports"]:
            imports_code = "\n".join(sections["imports"])
            note_name, content = create_obsidian_note(template, imports_code, full_path, "imports")
            note_path = os.path.join(target_dir, f"{note_name}.md")
            with open(note_path, 'w', encoding='utf-8') as f:
                f.write(content)
            notes_created += 1
            print(f"Created note: {note_path}")
        
        # Create global setup note
        if sections["globals"]:
            globals_code = "\n".join(sections["globals"])
            note_name, content = create_obsidian_note(template, globals_code, full_path, "global_setup")
            note_path = os.path.join(target_dir, f"{note_name}.md")
            with open(note_path, 'w', encoding='utf-8') as f:
                f.write(content)
            notes_created += 1
            print(f"Created note: {note_path}")

        # Create main function block note
        if sections["main_block"]:
            main_block_code = sections["main_block"]
            note_name, content = create_obsidian_note(template, main_block_code, full_path, "main_block")
            note_path = os.path.join(target_dir, f"{note_name}.md")
            with open(note_path, 'w', encoding='utf-8') as f:
                f.write(content)
            notes_created += 1
            print(f"Created note: {note_path}") 
            
        # Create function notes
        for func_code in sections["functions"]:
            # Extract function name (simple approach, could be refined)
            match = re.search(r'def\s+([a-zA-Z0-9_]+)\s*\(', func_code)
            if match:
                func_name = match.group(1)
                note_name, content = create_obsidian_note(template, func_code, full_path, "function", method_name=func_name)
                note_path = os.path.join(target_dir, f"{note_name}.md")
                with open(note_path, 'w', encoding='utf-8') as f:
                    f.write(content)
                notes_created += 1
                print(f"Created note: {note_path}")
        
        # Create API route notes
        for api_code in sections["api_routes"]:
            # Extract function name
            match = re.search(r'def\s+([a-zA-Z0-9_]+)\s*\(', api_code)
            if match:
                func_name = match.group(1)
                note_name, content = create_obsidian_note(template, api_code, full_path, "api_function", method_name=func_name)
                note_path = os.path.join(target_dir, f"{note_name}.md")
                with open(note_path, 'w', encoding='utf-8') as f:
                    f.write(content)
                notes_created += 1
                print(f"Created note: {note_path}")
        
        # Process classes hierarchically
        if sections["class_tree"]:
            notes_created += process_hierarchical_classes(file_path, target_dir, template, sections, full_path)
        
        print(f"Processed file {relative_path}: {notes_created} notes created.")
        return True
    except Exception as e:
        print(f"Error processing file {file_path}: {e}")
        import traceback
        traceback.print_exc()
        return False

def find_python_files(directory, recursive=False):
    """Find all Python files in the directory"""
    python_files = []
    
    if recursive:
        for root, _, files in os.walk(directory):
            for file in files:
                if file.endswith('.py'):
                    python_files.append(os.path.join(root, file))
    else:
        # Non-recursive, just check files in the directory itself
        for item in os.listdir(directory):
            item_path = os.path.join(directory, item)
            if os.path.isfile(item_path) and item.endswith('.py'):
                python_files.append(item_path)
    
    return python_files

def process_code_files(paths):
    """Process the files listed in CODE_FILES"""
    main_dir = paths['main_dir']
    obsidian_dir = paths['obsidian_dir']
    template = load_template(paths['template_file'])
    
    if not template:
        return False
    
    files_processed = 0
    print("\nProcessing files from CODE_FILES:")
    
    for rel_file_path in paths['code_files']:
        # Build the absolute path
        file_path = os.path.join(main_dir, rel_file_path)
        
        # Process the file
        if process_python_file(file_path, main_dir, obsidian_dir, template):
            files_processed += 1
    
    print(f"Processed {files_processed} files from CODE_FILES.")
    return True

def process_folders_no_recursion(paths):
    """Process folders listed in FOLDERS_NO_RECURSION without recursion"""
    main_dir = paths['main_dir']
    obsidian_dir = paths['obsidian_dir']
    template = load_template(paths['template_file'])
    
    if not template:
        return False
    
    files_processed = 0
    print("\nProcessing folders from FOLDERS_NO_RECURSION (non-recursive):")
    
    for rel_folder_path in paths['no_recursion_folders']:
        # Build the absolute path
        folder_path = os.path.join(main_dir, rel_folder_path)
        
        if not os.path.exists(folder_path):
            print(f"Warning: Folder not found: {folder_path}")
            continue
        
        print(f"Scanning folder: {rel_folder_path}")
        
        # Find Python files in the folder (non-recursive)
        python_files = find_python_files(folder_path, recursive=False)
        
        for file_path in python_files:
            if process_python_file(file_path, main_dir, obsidian_dir, template):
                files_processed += 1
    
    print(f"Processed {files_processed} files from non-recursive folders.")
    return True

def process_folders_recursive(paths):
    """Process folders listed in FOLDERS_RECURSIVE with recursion"""
    main_dir = paths['main_dir']
    obsidian_dir = paths['obsidian_dir']
    template = load_template(paths['template_file'])
    
    if not template:
        return False
    
    files_processed = 0
    print("\nProcessing folders from FOLDERS_RECURSIVE (recursive):")
    
    for rel_folder_path in paths['recursive_folders']:
        # Build the absolute path
        folder_path = os.path.join(main_dir, rel_folder_path)
        
        if not os.path.exists(folder_path):
            print(f"Warning: Folder not found: {folder_path}")
            continue
        
        print(f"Recursively scanning folder: {rel_folder_path}")
        
        # Find Python files in the folder (recursive)
        python_files = find_python_files(folder_path, recursive=True)
        
        for file_path in python_files:
            if process_python_file(file_path, main_dir, obsidian_dir, template):
                files_processed += 1
    
    print(f"Processed {files_processed} files from recursive folders.")
    return True

# Main execution
if __name__ == "__main__":
    config_path = "config.json"
    print(f"Loading configuration from {config_path}...")
    config = load_config(config_path)
    
    if config:
        print("Configuration loaded successfully.")
        paths = get_paths_from_config(config)
        
        if paths:
            print("\nExtracted paths:")
            print(f"Main project directory: {paths['main_dir']}")
            print(f"Obsidian directory: {paths['obsidian_dir']}")
            print(f"Template file: {paths['template_file']}")
            print(f"\nCode files to process:")
            for file in paths['code_files']:
                print(f"  - {file}")
                
            print(f"\nNon-recursive folders:")
            for folder in paths['no_recursion_folders']:
                print(f"  - {folder}")
                
            print(f"\nRecursive folders:")
            for folder in paths['recursive_folders']:
                print(f"  - {folder}")
            
            # Step 1: Clean the vault directory
            print("\n=== Step 1: Cleaning vault directory ===")
            clean_vault_directory(paths['obsidian_dir'])
            
            # Step 2: Process the code files listed in CODE_FILES
            print("\n=== Step 2: Processing specific code files ===")
            process_code_files(paths)
            
            # Step 3: Process folders non-recursively
            print("\n=== Step 3: Processing non-recursive folders ===")
            process_folders_no_recursion(paths)
            
            # Step 4: Process folders recursively
            print("\n=== Step 4: Processing recursive folders ===")
            process_folders_recursive(paths)
            
            print("\n=== Process completed ===\n")
        else:
            print("Failed to extract paths from configuration.")
    else:
        print("Failed to load configuration.")