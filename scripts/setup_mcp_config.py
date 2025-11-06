#!/usr/bin/env python3
"""
Setup script to generate MCP configuration for Cursor.
This script detects the user's system and generates the correct mcp.json configuration.
"""

import os
import sys
import json
import platform
from pathlib import Path

def detect_os():
    """Detect the operating system."""
    system = platform.system().lower()
    if system == "windows":
        return "windows"
    elif system == "darwin":
        return "mac"
    else:
        return "linux"

def find_python_executable():
    """Find Python executable path."""
    # First, try to find venv Python
    project_root = Path(__file__).parent.parent
    venv_python = None
    
    if platform.system() == "Windows":
        venv_python = project_root / "venv" / "Scripts" / "python.exe"
    else:
        venv_python = project_root / "venv" / "bin" / "python"
    
    if venv_python.exists():
        return str(venv_python.resolve())
    
    # Fall back to system Python
    python_cmd = sys.executable
    return python_cmd

def get_project_root():
    """Get the absolute path to the project root."""
    return str(Path(__file__).parent.parent.resolve())

def get_cursor_config_path():
    """Get the path to Cursor's MCP configuration file."""
    system = detect_os()
    home = Path.home()
    
    if system == "windows":
        cursor_config = home / "AppData" / "Roaming" / "Cursor" / "User" / "mcp.json"
    elif system == "mac":
        cursor_config = home / "Library" / "Application Support" / "Cursor" / "User" / "mcp.json"
    else:  # linux
        cursor_config = home / ".config" / "Cursor" / "User" / "mcp.json"
    
    return cursor_config

def load_template():
    """Load the template configuration."""
    project_root = Path(__file__).parent.parent
    # Try mcp.json.template first, then cursor-mcp-config.json
    template_path = project_root / "mcp.json.template"
    if not template_path.exists():
        template_path = project_root / "cursor-mcp-config.json"
    
    if not template_path.exists():
        print(f"Error: Template file not found at {template_path}")
        sys.exit(1)
    
    with open(template_path, 'r', encoding='utf-8') as f:
        content = f.read()
        # Replace placeholders
        return json.loads(content)

def generate_config(project_root, python_executable):
    """Generate MCP configuration with actual paths."""
    project_root_path = Path(project_root)
    template_path = project_root_path / "mcp.json.template"
    if not template_path.exists():
        template_path = project_root_path / "cursor-mcp-config.json"
    
    with open(template_path, 'r', encoding='utf-8') as f:
        content = f.read()
    
    # Replace placeholders
    project_root_normalized = str(project_root_path.resolve()).replace('\\', '/')
    content = content.replace("${PROJECT_ROOT}", project_root_normalized)
    content = content.replace("${PYTHON_EXECUTABLE}", python_executable)
    
    config = json.loads(content)
    return config

def merge_with_existing(config, cursor_config_path):
    """Merge new config with existing Cursor config if it exists."""
    if cursor_config_path.exists():
        try:
            with open(cursor_config_path, 'r', encoding='utf-8') as f:
                existing_config = json.load(f)
            
            # Merge mcpServers
            if "mcpServers" in existing_config:
                existing_config["mcpServers"].update(config["mcpServers"])
                return existing_config
        except json.JSONDecodeError:
            print(f"Warning: Could not parse existing config at {cursor_config_path}")
            print("Will create a new configuration file.")
    
    return config

def main():
    """Main setup function."""
    print("MCP Configuration Setup")
    print("=" * 50)
    
    # Detect system
    os_type = detect_os()
    print(f"Detected OS: {os_type}")
    
    # Find paths
    project_root = get_project_root()
    python_executable = find_python_executable()
    cursor_config_path = get_cursor_config_path()
    
    print(f"Project root: {project_root}")
    print(f"Python executable: {python_executable}")
    print(f"Cursor config path: {cursor_config_path}")
    print()
    
    # Generate configuration
    print("Generating MCP configuration...")
    config = generate_config(project_root, python_executable)
    
    # Merge with existing if needed
    config = merge_with_existing(config, cursor_config_path)
    
    # Create backup if file exists
    if cursor_config_path.exists():
        backup_path = cursor_config_path.with_suffix('.json.backup')
        print(f"Creating backup: {backup_path}")
        import shutil
        shutil.copy2(cursor_config_path, backup_path)
    
    # Write configuration
    print(f"Writing configuration to: {cursor_config_path}")
    cursor_config_path.parent.mkdir(parents=True, exist_ok=True)
    
    with open(cursor_config_path, 'w', encoding='utf-8') as f:
        json.dump(config, f, indent=2, ensure_ascii=False)
    
    print()
    print("✅ Configuration generated successfully!")
    print()
    print("Next steps:")
    print("1. Restart Cursor IDE to load the new configuration")
    print("2. Test the MCP servers using: python scripts/test_mcps.py")
    print()
    
    # Also save a copy in the project for reference
    project_config = Path(project_root) / "mcp.json.generated"
    with open(project_config, 'w', encoding='utf-8') as f:
        json.dump(config, f, indent=2, ensure_ascii=False)
    print(f"Reference copy saved to: {project_config}")

if __name__ == "__main__":
    main()

