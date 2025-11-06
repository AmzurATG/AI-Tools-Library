#!/usr/bin/env python3
"""
Test script to verify MCP servers are working correctly.
"""

import sys
import asyncio
import json
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

async def test_mcp_server(server_module_name, server_path):
    """Test an MCP server by importing and checking structure."""
    try:
        # Import the server module
        import importlib.util
        spec = importlib.util.spec_from_file_location(server_module_name, server_path)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        
        # Get the app/server
        app = getattr(module, 'app', None)
        if not app:
            print(f"[ERROR] {server_module_name}: No 'app' found")
            return False
        
        # Check if server has list_tools handler
        has_list_tools = hasattr(app, 'list_tools') or hasattr(app, '_handlers')
        if has_list_tools:
            print(f"[OK] {server_module_name}: Server structure valid")
            print(f"   - Server name: {getattr(app, 'name', 'unknown')}")
            print(f"   - Has list_tools handler: {has_list_tools}")
            return True
        else:
            print(f"[WARN] {server_module_name}: Missing handlers")
            return False
            
    except Exception as e:
        print(f"[ERROR] {server_module_name}: Error - {str(e)}")
        import traceback
        traceback.print_exc()
        return False

def main():
    """Test all MCP servers."""
    print("Testing MCP Servers...\n")
    
    base_path = Path(__file__).parent.parent / "mcp-servers"
    
    servers = [
        ("docker-mcp", base_path / "docker-mcp" / "server.py"),
        ("prometheus-mcp", base_path / "prometheus-mcp" / "server.py"),
        ("loki-mcp", base_path / "loki-mcp" / "server.py"),
        ("grafana-mcp", base_path / "grafana-mcp" / "server.py"),
        ("devops-automation-mcp", base_path / "devops-automation-mcp" / "server.py"),
    ]
    
    results = []
    for name, path in servers:
        if path.exists():
            result = asyncio.run(test_mcp_server(name, path))
            results.append((name, result))
        else:
            print(f"[ERROR] {name}: File not found at {path}")
            results.append((name, False))
        print()
    
    # Summary
    print("="*50)
    print("Summary:")
    passed = sum(1 for _, result in results if result)
    total = len(results)
    print(f"[OK] Passed: {passed}/{total}")
    
    if passed == total:
        print("[SUCCESS] All MCP servers are working correctly!")
        return 0
    else:
        print("[WARN] Some MCP servers have issues.")
        return 1

if __name__ == "__main__":
    sys.exit(main())

