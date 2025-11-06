# MCP Servers for Observability Stack

A collection of Model Context Protocol (MCP) servers that provide AI assistants (like Cursor) with tools for managing Docker containers, monitoring with Prometheus, querying logs with Loki, managing Grafana dashboards, and automating DevOps workflows.

## 🎯 Features

- **Docker MCP**: Manage containers, images, logs, and stats
- **Prometheus MCP**: Query metrics, list available metrics, check alerts
- **Loki MCP**: Query logs, search logs, get error logs
- **Grafana MCP**: Manage dashboards, create dashboards, query data sources
- **DevOps Automation MCP**: Automatically dockerize applications, set up monitoring, configure logging - all with natural language commands in Cursor!

## 📋 Prerequisites

- Docker Desktop installed and running
- Docker API exposed (Settings → General → Expose daemon on tcp://localhost:2375)
- Python 3.11+ with virtual environment
- Cursor IDE (for integration)

## 🚀 Quick Start

### 1. Setup Observability Stack

```bash
# Start the observability stack (Prometheus, Grafana, Loki, etc.)
cd observability-stack
docker-compose up -d

# Verify services are running
docker-compose ps
```

Services will be available at:
- Prometheus: http://localhost:9090
- Grafana: http://localhost:3000 (admin/admin)
- Loki: http://localhost:3100
- cAdvisor: http://localhost:8080

### 2. Install Python Dependencies

```bash
# Activate virtual environment
.\venv\Scripts\activate  # Windows
# or
source venv/bin/activate  # Linux/Mac

# Install dependencies
pip install -r requirements.txt

# Install dependencies for each MCP server
cd mcp-servers/docker-mcp && pip install -r requirements.txt
cd ../prometheus-mcp && pip install -r requirements.txt
cd ../loki-mcp && pip install -r requirements.txt
cd ../grafana-mcp && pip install -r requirements.txt
cd ../devops-automation-mcp && pip install -r requirements.txt
```

### 3. Configure Environment Variables

Copy `.env.example` to `.env` and update with your settings:

```bash
cp .env.example .env
```

Edit `.env` with your configuration:
```
DOCKER_HOST=tcp://localhost:2375
PROMETHEUS_URL=http://localhost:9090
GRAFANA_URL=http://localhost:3000
GRAFANA_USERNAME=admin
GRAFANA_PASSWORD=admin
LOKI_URL=http://localhost:3100
```

### 4. Configure Cursor

Add the MCP servers to Cursor's configuration. The configuration file location depends on your Cursor version:

**Option 1: Cursor Settings**
1. Open Cursor Settings (Ctrl+,)
2. Search for "MCP" or "Model Context Protocol"
3. Add the configuration from `cursor-mcp-config.json`

**Option 2: Manual Configuration**
Add the MCP server configuration to Cursor's settings file. The exact location depends on your OS:
- Windows: `%APPDATA%\Cursor\User\settings.json` or workspace settings
- Mac: `~/Library/Application Support/Cursor/User/settings.json`
- Linux: `~/.config/Cursor/User/settings.json`

Update the paths in `cursor-mcp-config.json` to match your system, then merge the configuration into Cursor's settings.

### 5. Test the Setup

```bash
# Test services
python scripts/test_services.py

# Test MCP servers
python scripts/test_mcps.py
```

## 🎮 Usage in Cursor

Once configured, you can use natural language commands in Cursor:

### Docker Commands
- "List all running containers"
- "Show me logs from container X"
- "Get stats for container Y"
- "Start/stop container Z"

### Monitoring Commands
- "Query Prometheus for CPU usage"
- "List all available metrics"
- "Check alert status"

### Logging Commands
- "Show me all error logs from last hour"
- "Search logs for 'error'"
- "Get logs for container X"

### Grafana Commands
- "List all dashboards"
- "Create a new dashboard for my app"
- "Show me dashboard X"

### DevOps Automation (The Star! ⭐)
- **"Dockerize this application and set up monitoring"**
  - Automatically detects project type (Python, Node.js, Go, etc.)
  - Generates optimized Dockerfile
  - Creates docker-compose.yml with monitoring stack
  - Configures Prometheus scraping
  - Creates Grafana dashboard

- **"Make this application production-ready"**
  - Does everything above PLUS:
  - Sets up logging with Loki
  - Configures health checks
  - Optimizes for production

- **"Set up monitoring for my app"**
  - Configures Prometheus scraping
  - Creates Grafana dashboard
  - Sets up metrics collection

## 📁 Project Structure

```
.
├── observability-stack/          # Docker Compose for monitoring stack
│   ├── docker-compose.yml
│   ├── prometheus/
│   ├── grafana/
│   ├── loki/
│   └── promtail/
├── mcp-servers/                  # Individual MCP servers
│   ├── docker-mcp/
│   ├── prometheus-mcp/
│   ├── loki-mcp/
│   ├── grafana-mcp/
│   └── devops-automation-mcp/    # ⭐ High-level orchestrator
├── scripts/                      # Testing scripts
├── cursor-mcp-config.json         # Cursor configuration
├── requirements.txt
└── README.md
```

## 🔧 MCP Servers

### Docker MCP Server
**Tools:**
- `list_containers` - List all containers
- `get_container_logs` - Get logs from container
- `get_container_stats` - Get real-time stats
- `start_container` / `stop_container` - Control containers
- `create_container` - Create new container
- `remove_container` - Remove container
- `list_images` - List Docker images
- `get_container_info` - Get detailed container info

### Prometheus MCP Server
**Tools:**
- `query_metrics` - Execute PromQL queries
- `query_range` - Range queries
- `list_metrics` - List all available metrics
- `get_metric_values` - Get current metric values
- `get_alert_status` - Check alerts
- `get_targets` - Get scrape targets
- `get_series` - Get time series

### Loki MCP Server
**Tools:**
- `query_logs` - Query logs with LogQL
- `search_logs` - Search logs by text
- `get_label_values` - Get label values
- `get_log_streams` - Get all log streams
- `get_error_logs` - Get error logs
- `get_container_logs` - Get logs for specific container

### Grafana MCP Server
**Tools:**
- `list_dashboards` - List all dashboards
- `get_dashboard` - Get dashboard details
- `create_dashboard` - Create new dashboard
- `search_dashboards` - Search dashboards
- `get_panel_data` - Get panel data
- `list_data_sources` - List data sources
- `get_dashboard_health` - Check Grafana health

### DevOps Automation MCP Server ⭐
**Tools:**
- `dockerize_application` - Auto-generate Dockerfile and docker-compose
- `setup_monitoring` - Set up Prometheus and Grafana
- `setup_logging` - Configure Loki log aggregation
- `make_production_ready` - Complete automation (all-in-one)
- `health_check` - Check all services

## 🧪 Testing

### Test Services
```bash
python scripts/test_services.py
```

This will verify:
- Docker API connectivity
- Prometheus accessibility
- Grafana accessibility
- Loki accessibility

### Test MCP Servers
```bash
python scripts/test_mcps.py
```

This will verify:
- All MCP servers can be imported
- Tools are discoverable
- Servers are properly configured

## 🐛 Troubleshooting

### Docker API Not Accessible
- Ensure Docker Desktop is running
- Check Settings → General → "Expose daemon on tcp://localhost:2375" is enabled
- Verify `DOCKER_HOST` in `.env` matches your Docker API URL

### Services Not Running
```bash
cd observability-stack
docker-compose ps  # Check status
docker-compose logs  # Check logs
docker-compose restart  # Restart services
```

### MCP Servers Not Working
- Verify Python dependencies are installed
- Check `.env` file has correct URLs
- Ensure services are running (use test_services.py)
- Check Cursor configuration paths are correct

### Grafana Authentication Issues
- Default credentials: admin/admin
- Create API key in Grafana: Configuration → API Keys
- Update `GRAFANA_API_KEY` in `.env`

## 📚 Examples

### Example 1: Dockerize a Python FastAPI App

In Cursor, say:
```
"Dockerize this application and set up monitoring"
```

The DevOps Automation MCP will:
1. Detect it's a Python FastAPI app
2. Generate optimized Dockerfile
3. Create docker-compose.yml with monitoring
4. Set up Prometheus scraping
5. Create Grafana dashboard

### Example 2: Check Application Health

In Cursor, say:
```
"Check health of all services"
```

Will show status of Docker, Prometheus, Grafana, and Loki.

### Example 3: Find Errors

In Cursor, say:
```
"Show me all errors from the last hour"
```

Loki MCP will query and return all error logs.

## 🔐 Security Notes

- **Development Only**: This setup is for local development
- **Production**: Change default passwords, use API keys, secure Docker API
- **Credentials**: Never commit `.env` file (it's in .gitignore)

## 📝 License

This project is open source and available for use.

## 🤝 Contributing

Contributions are welcome! Please feel free to submit issues or pull requests.

## 🎉 Success!

You now have a complete observability stack with MCP integration! You can manage Docker, monitor with Prometheus, query logs with Loki, manage Grafana dashboards, and automate DevOps workflows - all through natural language in Cursor!


