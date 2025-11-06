# Setup Guide

## Quick Setup Steps

### 1. Start Observability Stack

```bash
cd observability-stack
docker-compose up -d
```

Wait for all services to start (about 30 seconds). Then verify:

```bash
docker-compose ps
```

You should see all services with "Up" status.

### 2. Install Dependencies

**Windows:**
```bash
setup.bat
```

**Linux/Mac:**
```bash
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt

# Install MCP server dependencies
cd mcp-servers/docker-mcp && pip install -r requirements.txt
cd ../prometheus-mcp && pip install -r requirements.txt
cd ../loki-mcp && pip install -r requirements.txt
cd ../grafana-mcp && pip install -r requirements.txt
cd ../devops-automation-mcp && pip install -r requirements.txt
cd ../..
```

### 3. Configure Environment

Copy `.env.example` to `.env` and update paths if needed:

```bash
cp .env.example .env
```

Default values should work for local setup.

### 4. Get Grafana API Key (Optional but Recommended)

1. Open http://localhost:3000
2. Login with admin/admin
3. Go to Configuration → API Keys
4. Create new API key with "Admin" role
5. Copy the key and add to `.env`:
   ```
   GRAFANA_API_KEY=your_api_key_here
   ```

### 5. Configure Cursor

**Update `cursor-mcp-config.json`** with correct paths for your system:

- Change `D:\AI_MCP` to your actual project path
- Update Python path if needed (or use `python` if it's in PATH)

**Add to Cursor:**

1. Open Cursor Settings
2. Search for "MCP" or "Model Context Protocol"
3. Add the configuration from `cursor-mcp-config.json`

Or manually edit Cursor's settings file and add the MCP configuration.

### 6. Test Everything

```bash
# Test services
python scripts/test_services.py

# Test MCP servers
python scripts/test_mcps.py
```

### 7. Verify in Cursor

1. Restart Cursor
2. Open a chat in Cursor
3. Try: "List all running containers"
4. Try: "Check health of all services"
5. Try: "Dockerize this application" (if you have a project open)

## Common Issues

### Services Not Starting

```bash
cd observability-stack
docker-compose logs  # Check logs
docker-compose down  # Stop everything
docker-compose up -d # Start again
```

### Docker API Not Working

- Ensure Docker Desktop is running
- Check Settings → General → "Expose daemon on tcp://localhost:2375"
- Verify port 2375 is not blocked by firewall

### MCP Servers Not Found

- Check Python path in `cursor-mcp-config.json`
- Ensure all dependencies are installed
- Verify `.env` file exists and has correct values

### Grafana Authentication Fails

- Default is admin/admin
- If changed, update `.env` file
- Or create API key and use `GRAFANA_API_KEY`

## Next Steps

Once everything is working:

1. **Try the DevOps Automation MCP:**
   - Open a project in Cursor
   - Say: "Make this application production-ready"
   - Watch it automatically dockerize, set up monitoring, and configure logging!

2. **Explore individual MCPs:**
   - Query Prometheus metrics
   - Search Loki logs
   - Manage Grafana dashboards
   - Control Docker containers

3. **Read the README.md** for detailed usage examples

## Success Indicators

✅ All services show "Up" in `docker-compose ps`
✅ `test_services.py` shows all green checkmarks
✅ `test_mcps.py` shows all MCP servers working
✅ Cursor can discover and use the tools

Enjoy your new DevOps superpowers! 🚀


