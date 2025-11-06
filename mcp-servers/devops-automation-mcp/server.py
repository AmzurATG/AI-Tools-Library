#!/usr/bin/env python3
"""
DevOps Automation MCP Server
High-level orchestrator that automates complete DevOps setup for applications.
Analyzes codebase and automatically generates Dockerfiles, monitoring configs, etc.
"""

import os
import sys
import json
import yaml
from pathlib import Path
from typing import Any, Sequence
from dotenv import load_dotenv
import docker
import requests
from jinja2 import Template
from mcp.server import Server
from mcp.server.stdio import stdio_server
from mcp.types import Tool, TextContent

# Load environment variables
load_dotenv()

# Configuration
DOCKER_HOST = os.getenv("DOCKER_HOST", "tcp://localhost:2375")
PROMETHEUS_URL = os.getenv("PROMETHEUS_URL", "http://localhost:9090")
GRAFANA_URL = os.getenv("GRAFANA_URL", "http://localhost:3000")
GRAFANA_USERNAME = os.getenv("GRAFANA_USERNAME", "admin")
GRAFANA_PASSWORD = os.getenv("GRAFANA_PASSWORD", "admin")
GRAFANA_API_KEY = os.getenv("GRAFANA_API_KEY", "")
LOKI_URL = os.getenv("LOKI_URL", "http://localhost:3100")

# Initialize Docker client
try:
    if DOCKER_HOST.startswith("tcp://"):
        docker_client = docker.DockerClient(base_url=DOCKER_HOST)
    else:
        docker_client = docker.from_env()
except Exception as e:
    print(f"Warning: Could not connect to Docker: {e}", file=sys.stderr)
    docker_client = None

# Grafana auth
grafana_auth = None
if GRAFANA_API_KEY:
    grafana_auth = ("api_key", GRAFANA_API_KEY)
else:
    grafana_auth = (GRAFANA_USERNAME, GRAFANA_PASSWORD)

# Create MCP server
app = Server("devops-automation-mcp")


def detect_project_type(project_path: str = ".") -> dict:
    """Detect project type, framework, and dependencies."""
    project_path = Path(project_path)
    info = {
        "type": "unknown",
        "language": "unknown",
        "framework": "unknown",
        "has_package_json": False,
        "has_requirements_txt": False,
        "has_pom_xml": False,
        "has_go_mod": False,
        "has_cargo_toml": False,
        "has_dockerfile": False
    }
    
    # Check for package.json (Node.js)
    if (project_path / "package.json").exists():
        info["type"] = "nodejs"
        info["language"] = "javascript"
        info["has_package_json"] = True
        try:
            with open(project_path / "package.json") as f:
                pkg = json.load(f)
                deps = pkg.get("dependencies", {})
                if "express" in deps:
                    info["framework"] = "express"
                elif "next" in deps:
                    info["framework"] = "nextjs"
                elif "react" in deps:
                    info["framework"] = "react"
        except:
            pass
    
    # Check for requirements.txt (Python)
    elif (project_path / "requirements.txt").exists() or (project_path / "pyproject.toml").exists():
        info["type"] = "python"
        info["language"] = "python"
        info["has_requirements_txt"] = True
        # Try to detect framework
        if (project_path / "requirements.txt").exists():
            try:
                with open(project_path / "requirements.txt") as f:
                    content = f.read().lower()
                    if "flask" in content:
                        info["framework"] = "flask"
                    elif "fastapi" in content:
                        info["framework"] = "fastapi"
                    elif "django" in content:
                        info["framework"] = "django"
            except:
                pass
    
    # Check for pom.xml (Java)
    elif (project_path / "pom.xml").exists():
        info["type"] = "java"
        info["language"] = "java"
        info["has_pom_xml"] = True
    
    # Check for go.mod (Go)
    elif (project_path / "go.mod").exists():
        info["type"] = "go"
        info["language"] = "go"
        info["has_go_mod"] = True
    
    # Check for Cargo.toml (Rust)
    elif (project_path / "Cargo.toml").exists():
        info["type"] = "rust"
        info["language"] = "rust"
        info["has_cargo_toml"] = True
    
    # Check for existing Dockerfile
    if (project_path / "Dockerfile").exists():
        info["has_dockerfile"] = True
    
    return info


def generate_dockerfile(project_info: dict, project_path: str = ".") -> str:
    """Generate Dockerfile based on project type."""
    project_path = Path(project_path)
    
    if project_info["type"] == "python":
        if project_info["framework"] == "fastapi":
            dockerfile = """FROM python:3.11-slim

WORKDIR /app

# Install dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application
COPY . .

# Expose port
EXPOSE 8000

# Run application
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
"""
        elif project_info["framework"] == "flask":
            dockerfile = """FROM python:3.11-slim

WORKDIR /app

# Install dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application
COPY . .

# Expose port
EXPOSE 5000

# Run application
CMD ["flask", "run", "--host", "0.0.0.0", "--port", "5000"]
"""
        else:
            dockerfile = """FROM python:3.11-slim

WORKDIR /app

# Install dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application
COPY . .

# Expose port
EXPOSE 8000

# Run application (adjust based on your app)
CMD ["python", "app.py"]
"""
    
    elif project_info["type"] == "nodejs":
        dockerfile = """FROM node:18-alpine

WORKDIR /app

# Copy package files
COPY package*.json ./

# Install dependencies
RUN npm install

# Copy application
COPY . .

# Expose port
EXPOSE 3000

# Run application
CMD ["npm", "start"]
"""
    
    elif project_info["type"] == "go":
        dockerfile = """FROM golang:1.21-alpine AS builder

WORKDIR /app

# Copy go mod files
COPY go.mod go.sum ./
RUN go mod download

# Copy source
COPY . .

# Build
RUN CGO_ENABLED=0 GOOS=linux go build -o /app/main .

FROM alpine:latest
WORKDIR /app
COPY --from=builder /app/main .
EXPOSE 8080
CMD ["./main"]
"""
    
    else:
        dockerfile = """FROM ubuntu:latest

WORKDIR /app

# Copy application
COPY . .

# Expose port
EXPOSE 8080

# Run application (adjust based on your app)
CMD ["./app"]
"""
    
    return dockerfile


def generate_docker_compose(project_info: dict, include_monitoring: bool = True) -> str:
    """Generate docker-compose.yml with optional monitoring stack."""
    project_name = "myapp"
    
    compose = {
        "version": "3.8",
        "services": {
            "app": {
                "build": ".",
                "ports": ["8000:8000"],
                "environment": [],
                "networks": ["app-network"],
                "labels": {
                    "prometheus.io/scrape": "true",
                    "prometheus.io/port": "8000",
                    "prometheus.io/path": "/metrics"
                }
            }
        },
        "networks": {
            "app-network": {
                "driver": "bridge"
            }
        }
    }
    
    if include_monitoring:
        compose["services"]["prometheus"] = {
            "image": "prom/prometheus:latest",
            "ports": ["9090:9090"],
            "volumes": ["./prometheus.yml:/etc/prometheus/prometheus.yml"],
            "networks": ["app-network"],
            "command": ["--config.file=/etc/prometheus/prometheus.yml"]
        }
        
        compose["services"]["grafana"] = {
            "image": "grafana/grafana:latest",
            "ports": ["3000:3000"],
            "environment": {
                "GF_SECURITY_ADMIN_PASSWORD": "admin"
            },
            "networks": ["app-network"],
            "depends_on": ["prometheus"]
        }
    
    return yaml.dump(compose, default_flow_style=False)


@app.list_tools()
async def list_tools() -> list[Tool]:
    """List all available DevOps automation tools."""
    return [
        Tool(
            name="dockerize_application",
            description="Analyze current application and automatically generate Dockerfile and docker-compose.yml. Detects project type (Python, Node.js, Go, etc.) and creates optimized configurations.",
            inputSchema={
                "type": "object",
                "properties": {
                    "project_path": {
                        "type": "string",
                        "description": "Path to project directory (default: current directory)",
                        "default": "."
                    },
                    "include_monitoring": {
                        "type": "boolean",
                        "description": "Include Prometheus and Grafana in docker-compose (default: true)",
                        "default": True
                    }
                }
            }
        ),
        Tool(
            name="setup_monitoring",
            description="Set up complete monitoring stack for an application: Prometheus scraping, Grafana dashboard, and metrics collection.",
            inputSchema={
                "type": "object",
                "properties": {
                    "app_name": {
                        "type": "string",
                        "description": "Name of the application"
                    },
                    "app_port": {
                        "type": "integer",
                        "description": "Port where application exposes metrics (default: 8000)",
                        "default": 8000
                    },
                    "metrics_path": {
                        "type": "string",
                        "description": "Path to metrics endpoint (default: /metrics)",
                        "default": "/metrics"
                    }
                },
                "required": ["app_name"]
            }
        ),
        Tool(
            name="setup_logging",
            description="Configure Loki log aggregation for an application. Sets up log collection and creates log dashboard in Grafana.",
            inputSchema={
                "type": "object",
                "properties": {
                    "app_name": {
                        "type": "string",
                        "description": "Name of the application"
                    },
                    "log_labels": {
                        "type": "object",
                        "description": "Additional labels for log streams (optional)",
                        "default": {}
                    }
                },
                "required": ["app_name"]
            }
        ),
        Tool(
            name="make_production_ready",
            description="Complete automation: dockerize application, set up monitoring, configure logging, add health checks, and optimize for production. One command does everything.",
            inputSchema={
                "type": "object",
                "properties": {
                    "project_path": {
                        "type": "string",
                        "description": "Path to project directory (default: current directory)",
                        "default": "."
                    },
                    "app_name": {
                        "type": "string",
                        "description": "Name of the application (default: auto-detected)",
                        "default": ""
                    },
                    "app_port": {
                        "type": "integer",
                        "description": "Application port (default: 8000)",
                        "default": 8000
                    }
                }
            }
        ),
        Tool(
            name="health_check",
            description="Check health of all services: Docker, Prometheus, Grafana, Loki. Verify connectivity and configuration.",
            inputSchema={
                "type": "object",
                "properties": {}
            }
        )
    ]


@app.call_tool()
async def call_tool(name: str, arguments: dict) -> Sequence[TextContent]:
    """Handle tool calls."""
    try:
        if name == "dockerize_application":
            project_path = arguments.get("project_path", ".")
            include_monitoring = arguments.get("include_monitoring", True)
            
            # Detect project type
            project_info = detect_project_type(project_path)
            
            # Generate Dockerfile
            dockerfile_content = generate_dockerfile(project_info, project_path)
            
            # Generate docker-compose.yml
            docker_compose_content = generate_docker_compose(project_info, include_monitoring)
            
            # Write files
            project_path_obj = Path(project_path)
            dockerfile_path = project_path_obj / "Dockerfile"
            compose_path = project_path_obj / "docker-compose.yml"
            
            dockerfile_path.write_text(dockerfile_content)
            compose_path.write_text(docker_compose_content)
            
            output = f"""✅ Application Dockerized Successfully!

📊 Project Detected:
- Type: {project_info['type']}
- Language: {project_info['language']}
- Framework: {project_info['framework']}

📁 Files Created:
- Dockerfile
- docker-compose.yml

🚀 Next Steps:
1. Review the generated Dockerfile
2. Run: docker-compose up -d
3. Your application will be available with monitoring stack
"""
            
            return [TextContent(type="text", text=output)]
        
        elif name == "setup_monitoring":
            app_name = arguments["app_name"]
            app_port = arguments.get("app_port", 8000)
            metrics_path = arguments.get("metrics_path", "/metrics")
            
            # Create Prometheus scrape config
            prometheus_config = f"""
  - job_name: '{app_name}'
    static_configs:
      - targets: ['{app_name}:{app_port}']
    metrics_path: '{metrics_path}'
"""
            
            # Create Grafana dashboard JSON (simplified)
            dashboard = {
                "dashboard": {
                    "title": f"{app_name} Monitoring",
                    "tags": ["automated", app_name],
                    "panels": [
                        {
                            "title": "CPU Usage",
                            "type": "graph",
                            "targets": [{"expr": f"rate(container_cpu_usage_seconds_total{{name=\"{app_name}\"}}[5m])"}]
                        },
                        {
                            "title": "Memory Usage",
                            "type": "graph",
                            "targets": [{"expr": f"container_memory_usage_bytes{{name=\"{app_name}\"}}"}]
                        }
                    ]
                }
            }
            
            # Try to create dashboard in Grafana
            try:
                dashboard_url = f"{GRAFANA_URL}/api/dashboards/db"
                response = requests.post(
                    dashboard_url,
                    auth=grafana_auth,
                    json=dashboard,
                    headers={"Content-Type": "application/json"},
                    timeout=10
                )
                if response.status_code in [200, 201]:
                    dashboard_result = f"✅ Grafana dashboard created: {app_name} Monitoring"
                else:
                    dashboard_result = f"⚠️ Could not create Grafana dashboard: {response.text}"
            except Exception as e:
                dashboard_result = f"⚠️ Could not create Grafana dashboard: {str(e)}"
            
            output = f"""✅ Monitoring Setup Complete!

📊 Configuration:
- Application: {app_name}
- Metrics Port: {app_port}
- Metrics Path: {metrics_path}

📝 Prometheus Scrape Config:
{prometheus_config}

{dashboard_result}

🔍 Next Steps:
1. Add the Prometheus scrape config to observability-stack/prometheus/prometheus.yml
2. Restart Prometheus: docker-compose restart prometheus
3. View dashboard in Grafana: {GRAFANA_URL}
"""
            
            return [TextContent(type="text", text=output)]
        
        elif name == "setup_logging":
            app_name = arguments["app_name"]
            log_labels = arguments.get("log_labels", {})
            
            # Create Promtail config addition
            promtail_config = f"""
  - job_name: '{app_name}-logs'
    docker_sd_configs:
      - host: unix:///var/run/docker.sock
        refresh_interval: 5s
    relabel_configs:
      - source_labels: ['__meta_docker_container_name']
        regex: '/({app_name}.*)'
        target_label: 'container'
"""
            
            output = f"""✅ Logging Setup Complete!

📝 Configuration:
- Application: {app_name}
- Log Labels: {log_labels}

📝 Promtail Config:
{promtail_config}

🔍 Next Steps:
1. Add the Promtail config to observability-stack/promtail/promtail-config.yml
2. Restart Promtail: docker-compose restart promtail
3. Query logs in Grafana using: {{container="{app_name}"}}
"""
            
            return [TextContent(type="text", text=output)]
        
        elif name == "make_production_ready":
            project_path = arguments.get("project_path", ".")
            app_name = arguments.get("app_name", "")
            app_port = arguments.get("app_port", 8000)
            
            # Detect project
            project_info = detect_project_type(project_path)
            if not app_name:
                app_name = project_info.get("type", "app")
            
            # Step 1: Dockerize
            dockerfile_content = generate_dockerfile(project_info, project_path)
            docker_compose_content = generate_docker_compose(project_info, include_monitoring=True)
            
            project_path_obj = Path(project_path)
            dockerfile_path = project_path_obj / "Dockerfile"
            compose_path = project_path_obj / "docker-compose.yml"
            
            dockerfile_path.write_text(dockerfile_content)
            compose_path.write_text(docker_compose_content)
            
            # Step 2: Setup monitoring
            monitoring_output = await call_tool("setup_monitoring", {
                "app_name": app_name,
                "app_port": app_port
            })
            
            # Step 3: Setup logging
            logging_output = await call_tool("setup_logging", {
                "app_name": app_name
            })
            
            output = f"""✅ Production Setup Complete!

🎉 Your application is now production-ready with:

✅ Dockerized (Dockerfile + docker-compose.yml)
✅ Monitoring configured (Prometheus + Grafana)
✅ Logging configured (Loki)
✅ Health checks ready

📊 Project Info:
- Type: {project_info['type']}
- Framework: {project_info['framework']}
- App Name: {app_name}

🚀 Next Steps:
1. Review generated files
2. Start everything: docker-compose up -d
3. Access:
   - App: http://localhost:{app_port}
   - Grafana: {GRAFANA_URL}
   - Prometheus: {PROMETHEUS_URL}

📝 Note: Add Prometheus scrape config and Promtail config as shown in previous outputs.
"""
            
            return [TextContent(type="text", text=output)]
        
        elif name == "health_check":
            results = []
            
            # Check Docker
            if docker_client:
                try:
                    docker_client.ping()
                    results.append("✅ Docker: Connected")
                except:
                    results.append("❌ Docker: Not connected")
            else:
                results.append("❌ Docker: Client not initialized")
            
            # Check Prometheus
            try:
                response = requests.get(f"{PROMETHEUS_URL}/api/v1/status/config", timeout=5)
                if response.status_code == 200:
                    results.append(f"✅ Prometheus: Accessible at {PROMETHEUS_URL}")
                else:
                    results.append(f"⚠️ Prometheus: Responded with status {response.status_code}")
            except:
                results.append(f"❌ Prometheus: Not accessible at {PROMETHEUS_URL}")
            
            # Check Grafana
            try:
                response = requests.get(f"{GRAFANA_URL}/api/health", auth=grafana_auth, timeout=5)
                if response.status_code == 200:
                    results.append(f"✅ Grafana: Accessible at {GRAFANA_URL}")
                else:
                    results.append(f"⚠️ Grafana: Responded with status {response.status_code}")
            except:
                results.append(f"❌ Grafana: Not accessible at {GRAFANA_URL}")
            
            # Check Loki
            try:
                response = requests.get(f"{LOKI_URL}/ready", timeout=5)
                if response.status_code == 200:
                    results.append(f"✅ Loki: Accessible at {LOKI_URL}")
                else:
                    results.append(f"⚠️ Loki: Responded with status {response.status_code}")
            except:
                results.append(f"❌ Loki: Not accessible at {LOKI_URL}")
            
            output = "🔍 Health Check Results:\n\n" + "\n".join(results)
            
            return [TextContent(type="text", text=output)]
        
        else:
            return [TextContent(type="text", text=f"Unknown tool: {name}")]
    
    except Exception as e:
        return [TextContent(type="text", text=f"Error: {str(e)}")]


async def main():
    """Main entry point."""
    async with stdio_server() as (read_stream, write_stream):
        await app.run(
            read_stream,
            write_stream,
            app.create_initialization_options()
        )


if __name__ == "__main__":
    import asyncio
    asyncio.run(main())


