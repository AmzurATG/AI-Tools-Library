# MCP Configuration Setup Guide

This guide will help you set up the MCP servers for Cursor IDE.

## Quick Setup (Automated)

### Option 1: Using the Setup Script (Recommended)

Run the automated setup script:

```bash
# Windows
python scripts/setup_mcp_config.py

# Linux/Mac
python3 scripts/setup_mcp_config.py
```

The script will:
- Detect your operating system
- Find your Python executable (venv or system)
- Generate the correct `mcp.json` configuration
- Install it to your Cursor config directory
- Create a backup of your existing config

After running, restart Cursor IDE to load the new configuration.

### Option 2: Manual Setup

1. **Find your project root directory** (where you cloned this repository)

2. **Find your Python executable**:
   - If using venv: `path/to/project/venv/Scripts/python.exe` (Windows) or `path/to/project/venv/bin/python` (Linux/Mac)
   - If using system Python: `python` or `python3`

3. **Copy `mcp.json.template` to your Cursor config directory**:
   - Windows: `%APPDATA%\Cursor\User\mcp.json`
   - Mac: `~/Library/Application Support/Cursor/User/mcp.json`
   - Linux: `~/.config/Cursor/User/mcp.json`

4. **Replace placeholders** in the copied file:
   - Replace `${PROJECT_ROOT}` with your project root path (use forward slashes `/`)
   - Replace `${PYTHON_EXECUTABLE}` with your Python executable path

5. **Restart Cursor IDE**

## Configuration File Structure

The `mcp.json` file should look like this (with your actual paths):

```json
{
  "mcpServers": {
    "docker-mcp": {
      "command": "/path/to/python",
      "args": [
        "/path/to/project/mcp-servers/docker-mcp/server.py"
      ],
      "env": {
        "DOCKER_HOST": "tcp://localhost:2375"
      }
    },
    ...
  }
}
```

## Troubleshooting

### Python executable not found
- Make sure Python is installed and in your PATH
- Or use the full path to your Python executable
- If using venv, use the venv's Python executable

### Path issues on Windows
- Use forward slashes `/` in paths, or double backslashes `\\`
- Example: `D:/AI_MCP/mcp-servers/...` or `D:\\AI_MCP\\mcp-servers\\...`

### Cursor not loading MCP servers
- Check that `mcp.json` is in the correct location
- Verify paths are correct (no typos)
- Restart Cursor IDE completely
- Check Cursor's developer console for errors

### Testing the setup
```bash
python scripts/test_mcps.py
```

## Environment Variables

Make sure your `.env` file is configured with the correct service URLs:
- `DOCKER_HOST=tcp://localhost:2375`
- `PROMETHEUS_URL=http://localhost:9090`
- `GRAFANA_URL=http://localhost:3000`
- `LOKI_URL=http://localhost:3100`

