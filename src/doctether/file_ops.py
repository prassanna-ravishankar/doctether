"""
File operations for doctether.

Handles file renaming, moving, and symlink creation in a platform-agnostic way.
"""

import os
import shutil
from pathlib import Path
from typing import Tuple, Optional


class FileOperationError(Exception):
    """Custom exception for file operation errors."""
    pass


def generate_tethered_filename(original_path: str) -> str:
    """
    Generate the new filename with -doctether suffix.
    
    Args:
        original_path: Original file path
        
    Returns:
        New filename with -doctether suffix
        
    Example:
        'feature.spec.md' -> 'feature.spec-doctether.md'
        'notes.txt' -> 'notes-doctether.txt'
    """
    path = Path(original_path)
    
    # Split the name and extension
    name_without_ext = path.stem
    extension = path.suffix
    
    # Add -doctether before the extension
    new_filename = f"{name_without_ext}-doctether{extension}"
    
    return new_filename


def generate_storage_filename(original_path: str) -> str:
    """
    Generate a unique storage filename to avoid conflicts.
    
    Args:
        original_path: Original file path
        
    Returns:
        Storage filename with timestamp for uniqueness
    """
    import datetime
    
    path = Path(original_path)
    timestamp = datetime.datetime.utcnow().strftime("%Y%m%d_%H%M%S")
    
    # Create storage filename: originalname_timestamp.ext
    name_without_ext = path.stem
    extension = path.suffix
    
    storage_filename = f"{name_without_ext}_{timestamp}{extension}"
    
    return storage_filename


def move_file_to_storage(source_path: str, storage_dir: Path, storage_filename: str) -> Path:
    """
    Move a file to the storage directory.
    
    Args:
        source_path: Path to the source file
        storage_dir: Storage directory path
        storage_filename: Target filename in storage
        
    Returns:
        Path to the file in storage
        
    Raises:
        FileOperationError: If the move operation fails
    """
    source = Path(source_path)
    target = storage_dir / storage_filename
    
    if not source.exists():
        raise FileOperationError(f"Source file does not exist: {source}")
    
    if not source.is_file():
        raise FileOperationError(f"Source is not a file: {source}")
    
    if target.exists():
        raise FileOperationError(f"Target file already exists in storage: {target}")
    
    try:
        shutil.move(str(source), str(target))
        return target
    except Exception as e:
        raise FileOperationError(f"Failed to move file to storage: {e}")


def create_symlink(target_path: Path, symlink_path: str) -> Path:
    """
    Create a symbolic link pointing to the target file.
    
    Args:
        target_path: Path to the target file (in storage)
        symlink_path: Path where the symlink should be created
        
    Returns:
        Path to the created symlink
        
    Raises:
        FileOperationError: If symlink creation fails
    """
    symlink = Path(symlink_path)
    
    if symlink.exists():
        raise FileOperationError(f"Symlink path already exists: {symlink}")
    
    if not target_path.exists():
        raise FileOperationError(f"Target file does not exist: {target_path}")
    
    try:
        # Create symlink
        symlink.symlink_to(target_path.resolve())
        return symlink
    except Exception as e:
        raise FileOperationError(f"Failed to create symlink: {e}")


def detect_git_repository(file_path: str) -> Optional[str]:
    """
    Detect if a file is within a git repository.
    
    Args:
        file_path: Path to the file
        
    Returns:
        Path to the git repository root, or None if not in a git repo
    """
    current_path = Path(file_path).resolve().parent
    
    # Walk up the directory tree looking for .git
    while current_path != current_path.parent:
        git_dir = current_path / ".git"
        if git_dir.exists():
            return str(current_path)
        current_path = current_path.parent
    
    return None


def validate_file_for_registration(file_path: str) -> Tuple[bool, str]:
    """
    Validate that a file can be registered with doctether.
    
    Args:
        file_path: Path to the file to validate
        
    Returns:
        Tuple of (is_valid, error_message)
    """
    path = Path(file_path)
    
    # Check if file exists
    if not path.exists():
        return False, f"File does not exist: {file_path}"
    
    # Check if it's a file (not directory)
    if not path.is_file():
        return False, f"Path is not a file: {file_path}"
    
    # Check if it's already a doctether symlink
    if path.is_symlink() and "-doctether" in path.name:
        return False, f"File appears to be already registered (doctether symlink): {file_path}"
    
    # Check if it's already a tethered filename
    if "-doctether" in path.name:
        return False, f"File already has doctether naming pattern: {file_path}"
    
    # Check file permissions (readable)
    try:
        with open(path, 'r', encoding='utf-8', errors='ignore') as f:
            f.read(1)  # Try to read one character
    except PermissionError:
        return False, f"No read permission for file: {file_path}"
    except Exception as e:
        return False, f"Cannot read file: {e}"
    
    return True, ""


def add_gitignore_pattern(git_repo_path: str, pattern: str = "**-doctether.md") -> bool:
    """
    Add doctether pattern to .gitignore if not already present.
    
    Args:
        git_repo_path: Path to the git repository root
        pattern: Pattern to add to .gitignore
        
    Returns:
        True if pattern was added, False if already present or on error
    """
    gitignore_path = Path(git_repo_path) / ".gitignore"
    
    try:
        # Read existing .gitignore or create empty content
        if gitignore_path.exists():
            with open(gitignore_path, 'r', encoding='utf-8') as f:
                content = f.read()
        else:
            content = ""
        
        # Check if pattern already exists (exact match or similar patterns)
        lines = content.splitlines()
        for line in lines:
            line = line.strip()
            if line == pattern or line == "*-doctether.*" or line == "*-doctether.md":
                return False  # Pattern already exists
        
        # Add the pattern
        if content and not content.endswith('\n'):
            content += '\n'
        
        content += f"\n# Ignore doctether symlinks\n{pattern}\n"
        
        # Write back to .gitignore
        with open(gitignore_path, 'w', encoding='utf-8') as f:
            f.write(content)
        
        return True
        
    except Exception:
        # Best effort - don't fail registration if gitignore fails
        return False


def cleanup_on_failure(storage_path: Optional[Path] = None, symlink_path: Optional[Path] = None):
    """
    Clean up files in case of registration failure.
    
    Args:
        storage_path: Path to file in storage to remove
        symlink_path: Path to symlink to remove
    """
    if storage_path and storage_path.exists():
        try:
            storage_path.unlink()
        except Exception:
            pass  # Best effort cleanup
    
    if symlink_path and symlink_path.exists():
        try:
            symlink_path.unlink()
        except Exception:
            pass  # Best effort cleanup
