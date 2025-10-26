#!/usr/bin/env python3
"""
Script to update all backend routers from X-API-Key to JWT authentication.
This script will replace verify_api_key with get_current_user dependency.
"""
import os
import re
from pathlib import Path

# Routers to update
ROUTERS_DIR = Path("E:/hackathon/kifiya-hackathon-team-epsilon/backend/app/routers")
ROUTERS = [
    "providers.py",
    "rules.py",
    "alerts.py",
    "cases.py",
    "watchlists.py",
    "users.py",
    "metrics.py",
    "investigation.py",
    "evaluate.py",
    "dispositions.py",
]

def update_imports(content: str) -> str:
    """Update imports from verify_api_key to get_current_user."""
    # Add Dict, Any to typing imports if not present
    if "from typing import" in content and "Dict" not in content:
        content = re.sub(
            r"from typing import (.*)",
            r"from typing import \1, Dict, Any",
            content
        )
    elif "from typing import" not in content:
        # Add import after fastapi imports
        content = re.sub(
            r"(from fastapi import .*\n)",
            r"\1from typing import Dict, Any\n",
            content
        )
    
    # Replace security import
    content = content.replace(
        "from app.core.security import verify_api_key",
        "from app.core.security import get_current_user, require_role"
    )
    
    return content

def update_endpoint_dependency(content: str) -> str:
    """Replace verify_api_key dependency with get_current_user."""
    # Replace the dependency parameter
    content = re.sub(
        r'_: str = Depends\(verify_api_key\)',
        r'user: Dict[str, Any] = Depends(get_current_user)',
        content
    )
    
    return content

def update_file(file_path: Path):
    """Update a single router file."""
    print(f"Updating {file_path.name}...")
    
    with open(file_path, 'r', encoding='utf-8') as f:
        content = f.read()
    
    # Make backup
    backup_path = file_path.with_suffix('.py.bak')
    with open(backup_path, 'w', encoding='utf-8') as f:
        f.write(content)
    
    # Update content
    updated = update_imports(content)
    updated = update_endpoint_dependency(updated)
    
    # Write updated content
    with open(file_path, 'w', encoding='utf-8') as f:
        f.write(updated)
    
    print(f"✓ Updated {file_path.name}")

def main():
    """Main function."""
    print("Updating backend routers to use JWT authentication...\n")
    
    for router_file in ROUTERS:
        file_path = ROUTERS_DIR / router_file
        if file_path.exists():
            try:
                update_file(file_path)
            except Exception as e:
                print(f"✗ Error updating {router_file}: {e}")
        else:
            print(f"⚠ File not found: {router_file}")
    
    print("\n✓ All routers updated!")
    print("Note: Review the changes and add role-based access control where needed.")
    print("Example: user: Dict[str, Any] = Depends(require_role('super_admin'))")

if __name__ == "__main__":
    main()
