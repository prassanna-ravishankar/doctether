"""
doctether - A CLI tool for managing LLM-generated documents.

Decouples documents from git repositories while preserving contextual location.
"""

import typer
from pathlib import Path
from typing import Optional

from .manifest import get_manifest_manager
from .file_ops import (
    validate_file_for_registration,
    generate_tethered_filename,
    generate_storage_filename,
    move_file_to_storage,
    create_symlink,
    detect_git_repository,
    add_gitignore_pattern,
    cleanup_on_failure,
    FileOperationError,
)

# Initialize typer app
app = typer.Typer(
    name="doctether",
    help="A CLI tool for managing LLM-generated documents by decoupling them from git repositories.",
    add_completion=False,
)

# Version info
__version__ = "1.0.0"


@app.command()
def register(
    filepath: str = typer.Argument(..., help="Path to the file to register and tether")
):
    """
    Register a document file, moving it to central storage and creating a symlink.
    
    This is the primary command that orchestrates renaming, moving, and symlinking.
    """
    typer.echo(f"🔗 Registering file: {filepath}")
    
    try:
        # Step 1: Validate the file
        is_valid, error_msg = validate_file_for_registration(filepath)
        if not is_valid:
            typer.echo(f"❌ Cannot register file: {error_msg}", err=True)
            raise typer.Exit(1)
        
        # Step 2: Generate filenames
        original_path = Path(filepath).resolve()
        tethered_filename = generate_tethered_filename(str(original_path))
        storage_filename = generate_storage_filename(str(original_path))
        
        # Step 3: Determine symlink path (in same directory as original)
        symlink_path = original_path.parent / tethered_filename
        
        # Check if symlink path already exists
        if symlink_path.exists():
            typer.echo(f"❌ Target symlink path already exists: {symlink_path}", err=True)
            raise typer.Exit(1)
        
        # Step 4: Get manifest manager and storage directory
        manifest = get_manifest_manager()
        storage_dir = manifest.storage_dir
        
        # Step 5: Detect git repository (optional)
        git_repo = detect_git_repository(str(original_path))
        
        typer.echo(f"📁 Moving to storage: {storage_filename}")
        typer.echo(f"🔗 Creating symlink: {symlink_path}")
        
        # Step 6: Perform file operations
        storage_path = None
        symlink = None
        
        try:
            # Move file to storage
            storage_path = move_file_to_storage(
                str(original_path), 
                storage_dir, 
                storage_filename
            )
            
            # Create symlink
            symlink = create_symlink(storage_path, str(symlink_path))
            
            # Step 7: Add to manifest
            doc_id = manifest.add_document(
                original_path=str(original_path),
                storage_filename=storage_filename,
                symlink_path=str(symlink_path),
                repository_path=git_repo
            )
            
            # Step 8: Update .gitignore if in a git repository
            if git_repo:
                if add_gitignore_pattern(git_repo):
                    typer.echo("✓ Added **-doctether.md to .gitignore")
            
            # Success!
            typer.echo(f"✅ Tethered: {symlink_path}")
            if git_repo:
                typer.echo(f"📂 Repository: {git_repo}")
            typer.echo(f"🆔 Document ID: {doc_id}")
            
        except FileOperationError as e:
            # Clean up on failure
            cleanup_on_failure(storage_path, symlink)
            typer.echo(f"❌ Registration failed: {e}", err=True)
            raise typer.Exit(1)
            
    except Exception as e:
        typer.echo(f"❌ Unexpected error: {e}", err=True)
        raise typer.Exit(1)


@app.command()
def search(
    query: str = typer.Argument(..., help="Search term to find in registered documents")
):
    """
    Search registered documents by filename or path.
    
    Searches the manifest for entries whose filenames or paths contain the query.
    """
    typer.echo(f"🔍 Searching for: {query}")
    
    try:
        manifest = get_manifest_manager()
        results = manifest.search_documents(query)
        
        if not results:
            typer.echo("🔍 No documents found matching your search.")
            return
        
        typer.echo(f"✅ Found {len(results)} matching document(s):\n")
        
        for doc in results:
            # Format the output nicely
            typer.echo(f"📄 {doc['filename']}")
            typer.echo(f"   🔗 Symlink: {doc['symlink_path']}")
            typer.echo(f"   📁 Original: {doc['original_path']}")
            if doc.get('repository_path'):
                typer.echo(f"   📂 Repository: {doc['repository_path']}")
            typer.echo(f"   📅 Registered: {doc['registered_at'][:10]}")  # Just the date
            typer.echo(f"   🆔 ID: {doc['id']}")
            typer.echo()  # Empty line between results
            
    except Exception as e:
        typer.echo(f"❌ Search failed: {e}", err=True)
        raise typer.Exit(1)


@app.command()
def list():
    """
    List all registered documents.
    
    Displays all documents currently managed by doctether.
    """
    typer.echo("📋 Listing all registered documents:")
    
    try:
        manifest = get_manifest_manager()
        documents = manifest.list_documents()
        
        if not documents:
            typer.echo("📋 No documents are currently registered.")
            typer.echo("💡 Use 'dt register <filepath>' to register your first document.")
            return
        
        # Sort by registration date (newest first)
        documents.sort(key=lambda x: x.get("registered_at", ""), reverse=True)
        
        typer.echo(f"✅ Found {len(documents)} registered document(s):\n")
        
        for doc in documents:
            # Format the output nicely
            typer.echo(f"📄 {doc['filename']}")
            typer.echo(f"   🔗 Symlink: {doc['symlink_path']}")
            typer.echo(f"   📁 Original: {doc['original_path']}")
            if doc.get('repository_path'):
                typer.echo(f"   📂 Repository: {doc['repository_path']}")
            typer.echo(f"   📅 Registered: {doc['registered_at'][:10]}")  # Just the date
            typer.echo(f"   🆔 ID: {doc['id']}")
            typer.echo()  # Empty line between results
            
    except Exception as e:
        typer.echo(f"❌ List failed: {e}", err=True)
        raise typer.Exit(1)


@app.command()
def version():
    """Show version information."""
    typer.echo(f"doctether version {__version__}")


def main():
    """Main entry point for the CLI."""
    app()


if __name__ == "__main__":
    main()