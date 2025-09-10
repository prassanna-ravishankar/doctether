"""
Manifest management for doctether.

Handles the ~/.doctether/manifest.json file that tracks all registered documents.
"""

import json
import os
import uuid
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Any


class ManifestManager:
    """Manages the doctether manifest file and storage directory."""
    
    def __init__(self):
        self.home_dir = Path.home()
        self.doctether_dir = self.home_dir / ".doctether"
        self.storage_dir = self.doctether_dir / "storage"
        self.manifest_file = self.doctether_dir / "manifest.json"
        
        # Ensure directories exist
        self._ensure_directories()
    
    def _ensure_directories(self) -> None:
        """Create the ~/.doctether/ and storage directories if they don't exist."""
        self.doctether_dir.mkdir(exist_ok=True)
        self.storage_dir.mkdir(exist_ok=True)
        
        # Create empty manifest if it doesn't exist
        if not self.manifest_file.exists():
            self._write_manifest({})
    
    def _read_manifest(self) -> Dict[str, Any]:
        """Read and parse the manifest.json file."""
        try:
            with open(self.manifest_file, 'r', encoding='utf-8') as f:
                return json.load(f)
        except (FileNotFoundError, json.JSONDecodeError):
            # Return empty manifest if file doesn't exist or is corrupted
            return {}
    
    def _write_manifest(self, data: Dict[str, Any]) -> None:
        """Write data to the manifest.json file safely."""
        # Write to temp file first, then atomic rename for safety
        temp_file = self.manifest_file.with_suffix('.tmp')
        
        try:
            with open(temp_file, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
            
            # Atomic rename
            temp_file.replace(self.manifest_file)
        except Exception as e:
            # Clean up temp file if something went wrong
            if temp_file.exists():
                temp_file.unlink()
            raise e
    
    def add_document(
        self, 
        original_path: str, 
        storage_filename: str,
        symlink_path: str,
        repository_path: Optional[str] = None
    ) -> str:
        """
        Add a new document entry to the manifest.
        
        Args:
            original_path: The original file path before registration
            storage_filename: The filename in the storage directory
            symlink_path: The path of the created symlink
            repository_path: The git repository path (if detectable)
            
        Returns:
            The unique document ID
        """
        manifest = self._read_manifest()
        
        # Generate unique ID
        doc_id = str(uuid.uuid4())
        
        # Create document entry
        document_entry = {
            "id": doc_id,
            "original_path": str(original_path),
            "storage_filename": storage_filename,
            "symlink_path": str(symlink_path),
            "repository_path": repository_path,
            "registered_at": datetime.utcnow().isoformat(),
            "filename": Path(original_path).name,
        }
        
        manifest[doc_id] = document_entry
        self._write_manifest(manifest)
        
        return doc_id
    
    def get_document(self, doc_id: str) -> Optional[Dict[str, Any]]:
        """Get a document entry by ID."""
        manifest = self._read_manifest()
        return manifest.get(doc_id)
    
    def list_documents(self) -> List[Dict[str, Any]]:
        """Get all document entries as a list."""
        manifest = self._read_manifest()
        return list(manifest.values())
    
    def search_documents(self, query: str) -> List[Dict[str, Any]]:
        """
        Search documents by query string in filename or path.
        
        Args:
            query: Search term to match against filenames and paths
            
        Returns:
            List of matching document entries
        """
        manifest = self._read_manifest()
        results = []
        
        query_lower = query.lower()
        
        for document in manifest.values():
            # Search in filename and paths
            if (query_lower in document.get("filename", "").lower() or 
                query_lower in document.get("original_path", "").lower() or
                query_lower in document.get("symlink_path", "").lower()):
                results.append(document)
        
        # Sort by registration date (newest first)
        results.sort(key=lambda x: x.get("registered_at", ""), reverse=True)
        
        return results
    
    def remove_document(self, doc_id: str) -> bool:
        """
        Remove a document entry from the manifest.
        
        Args:
            doc_id: The document ID to remove
            
        Returns:
            True if document was found and removed, False otherwise
        """
        manifest = self._read_manifest()
        
        if doc_id in manifest:
            del manifest[doc_id]
            self._write_manifest(manifest)
            return True
        
        return False
    
    def get_storage_path(self, storage_filename: str) -> Path:
        """Get the full path to a file in storage."""
        return self.storage_dir / storage_filename


# Singleton instance
_manifest_manager = None


def get_manifest_manager() -> ManifestManager:
    """Get the global manifest manager instance."""
    global _manifest_manager
    if _manifest_manager is None:
        _manifest_manager = ManifestManager()
    return _manifest_manager
