#!/usr/bin/env python3
"""
Docker MCP Server
Provides tools for managing Docker containers, images, and resources.
"""

import os
import sys
from typing import Any, Sequence
from dotenv import load_dotenv
import docker
from mcp.server import Server
from mcp.server.stdio import stdio_server
from mcp.types import Tool, TextContent, ImageContent

# Load environment variables
load_dotenv()

# Initialize Docker client
docker_host = os.getenv("DOCKER_HOST", "tcp://localhost:2375")
try:
    if docker_host.startswith("tcp://"):
        client = docker.DockerClient(base_url=docker_host)
    else:
        client = docker.from_env()
except Exception as e:
    print(f"Warning: Could not connect to Docker: {e}", file=sys.stderr)
    client = None

# Create MCP server
app = Server("docker-mcp")


@app.list_tools()
async def list_tools() -> list[Tool]:
    """List all available Docker tools."""
    return [
        Tool(
            name="list_containers",
            description="List all Docker containers (running and stopped). Optionally filter by status.",
            inputSchema={
                "type": "object",
                "properties": {
                    "all": {
                        "type": "boolean",
                        "description": "Show all containers (default: true). Set false to show only running.",
                        "default": True
                    },
                    "filters": {
                        "type": "object",
                        "description": "Filter containers (e.g., {'status': ['running']})",
                        "default": {}
                    }
                }
            }
        ),
        Tool(
            name="get_container_logs",
            description="Get logs from a Docker container by container ID or name.",
            inputSchema={
                "type": "object",
                "properties": {
                    "container_id": {
                        "type": "string",
                        "description": "Container ID or name"
                    },
                    "tail": {
                        "type": "integer",
                        "description": "Number of lines to show from the end (default: 100)",
                        "default": 100
                    },
                    "follow": {
                        "type": "boolean",
                        "description": "Follow log output (default: false)",
                        "default": False
                    }
                },
                "required": ["container_id"]
            }
        ),
        Tool(
            name="get_container_stats",
            description="Get real-time statistics for a Docker container (CPU, memory, network, etc.).",
            inputSchema={
                "type": "object",
                "properties": {
                    "container_id": {
                        "type": "string",
                        "description": "Container ID or name"
                    }
                },
                "required": ["container_id"]
            }
        ),
        Tool(
            name="start_container",
            description="Start a stopped Docker container.",
            inputSchema={
                "type": "object",
                "properties": {
                    "container_id": {
                        "type": "string",
                        "description": "Container ID or name"
                    }
                },
                "required": ["container_id"]
            }
        ),
        Tool(
            name="stop_container",
            description="Stop a running Docker container.",
            inputSchema={
                "type": "object",
                "properties": {
                    "container_id": {
                        "type": "string",
                        "description": "Container ID or name"
                    }
                },
                "required": ["container_id"]
            }
        ),
        Tool(
            name="create_container",
            description="Create a new Docker container from an image.",
            inputSchema={
                "type": "object",
                "properties": {
                    "image": {
                        "type": "string",
                        "description": "Docker image name (e.g., 'nginx:latest')"
                    },
                    "name": {
                        "type": "string",
                        "description": "Container name (optional)"
                    },
                    "ports": {
                        "type": "object",
                        "description": "Port mappings (e.g., {'80/tcp': 8080})",
                        "default": {}
                    },
                    "environment": {
                        "type": "object",
                        "description": "Environment variables",
                        "default": {}
                    },
                    "volumes": {
                        "type": "object",
                        "description": "Volume mappings",
                        "default": {}
                    },
                    "command": {
                        "type": "string",
                        "description": "Command to run in container (optional)"
                    }
                },
                "required": ["image"]
            }
        ),
        Tool(
            name="remove_container",
            description="Remove a Docker container. Use force=true to remove running containers.",
            inputSchema={
                "type": "object",
                "properties": {
                    "container_id": {
                        "type": "string",
                        "description": "Container ID or name"
                    },
                    "force": {
                        "type": "boolean",
                        "description": "Force removal even if container is running (default: false)",
                        "default": False
                    }
                },
                "required": ["container_id"]
            }
        ),
        Tool(
            name="list_images",
            description="List all Docker images.",
            inputSchema={
                "type": "object",
                "properties": {
                    "all": {
                        "type": "boolean",
                        "description": "Show all images including intermediate layers (default: false)",
                        "default": False
                    }
                }
            }
        ),
        Tool(
            name="get_container_info",
            description="Get detailed information about a specific container.",
            inputSchema={
                "type": "object",
                "properties": {
                    "container_id": {
                        "type": "string",
                        "description": "Container ID or name"
                    }
                },
                "required": ["container_id"]
            }
        )
    ]


@app.call_tool()
async def call_tool(name: str, arguments: dict) -> Sequence[TextContent]:
    """Handle tool calls."""
    if client is None:
        return [TextContent(
            type="text",
            text=f"Error: Docker client not available. Please check DOCKER_HOST environment variable."
        )]
    
    try:
        if name == "list_containers":
            all_containers = arguments.get("all", True)
            filters = arguments.get("filters", {})
            containers = client.containers.list(all=all_containers, filters=filters)
            
            result = []
            for container in containers:
                result.append({
                    "id": container.id[:12],
                    "name": container.name,
                    "image": container.image.tags[0] if container.image.tags else "none",
                    "status": container.status,
                    "ports": container.attrs.get("NetworkSettings", {}).get("Ports", {}),
                    "created": container.attrs.get("Created", "")
                })
            
            return [TextContent(
                type="text",
                text=f"Found {len(containers)} containers:\n\n" + 
                     "\n".join([f"- {c['name']} ({c['id']}): {c['status']} - {c['image']}" 
                               for c in result])
            )]
        
        elif name == "get_container_logs":
            container_id = arguments["container_id"]
            tail = arguments.get("tail", 100)
            follow = arguments.get("follow", False)
            
            container = client.containers.get(container_id)
            logs = container.logs(tail=tail, follow=follow).decode('utf-8')
            
            return [TextContent(
                type="text",
                text=f"Logs for container {container_id}:\n\n{logs}"
            )]
        
        elif name == "get_container_stats":
            container_id = arguments["container_id"]
            container = client.containers.get(container_id)
            stats = container.stats(stream=False)
            
            # Format stats
            cpu_percent = 0.0
            if 'cpu_stats' in stats and 'precpu_stats' in stats:
                cpu_delta = stats['cpu_stats']['cpu_usage']['total_usage'] - \
                           stats['precpu_stats']['cpu_usage']['total_usage']
                system_delta = stats['cpu_stats']['system_cpu_usage'] - \
                              stats['precpu_stats']['system_cpu_usage']
                if system_delta > 0:
                    cpu_percent = (cpu_delta / system_delta) * 100.0
            
            memory_usage = stats.get('memory_stats', {}).get('usage', 0)
            memory_limit = stats.get('memory_stats', {}).get('limit', 0)
            memory_percent = (memory_usage / memory_limit * 100) if memory_limit > 0 else 0
            
            network_stats = stats.get('networks', {})
            
            result = f"""Container Stats for {container_id}:

CPU Usage: {cpu_percent:.2f}%
Memory Usage: {memory_usage / 1024 / 1024:.2f} MB / {memory_limit / 1024 / 1024:.2f} MB ({memory_percent:.2f}%)
Network: {network_stats}
"""
            
            return [TextContent(type="text", text=result)]
        
        elif name == "start_container":
            container_id = arguments["container_id"]
            container = client.containers.get(container_id)
            container.start()
            
            return [TextContent(
                type="text",
                text=f"Container {container_id} started successfully."
            )]
        
        elif name == "stop_container":
            container_id = arguments["container_id"]
            container = client.containers.get(container_id)
            container.stop()
            
            return [TextContent(
                type="text",
                text=f"Container {container_id} stopped successfully."
            )]
        
        elif name == "create_container":
            image = arguments["image"]
            name = arguments.get("name")
            ports = arguments.get("ports", {})
            environment = arguments.get("environment", {})
            volumes = arguments.get("volumes", {})
            command = arguments.get("command")
            
            # Convert environment dict to list
            env_list = [f"{k}={v}" for k, v in environment.items()] if environment else None
            
            # Create container
            container = client.containers.create(
                image=image,
                name=name,
                ports=ports,
                environment=env_list,
                volumes=volumes,
                command=command
            )
            
            return [TextContent(
                type="text",
                text=f"Container '{container.name}' ({container.id[:12]}) created successfully from image {image}."
            )]
        
        elif name == "remove_container":
            container_id = arguments["container_id"]
            force = arguments.get("force", False)
            
            container = client.containers.get(container_id)
            container.remove(force=force)
            
            return [TextContent(
                type="text",
                text=f"Container {container_id} removed successfully."
            )]
        
        elif name == "list_images":
            all_images = arguments.get("all", False)
            images = client.images.list(all=all_images)
            
            result = []
            for image in images:
                tags = image.tags if image.tags else ["<none>"]
                for tag in tags:
                    result.append({
                        "tag": tag,
                        "id": image.id[:12],
                        "size": image.attrs.get("Size", 0),
                        "created": image.attrs.get("Created", "")
                    })
            
            return [TextContent(
                type="text",
                text=f"Found {len(images)} images:\n\n" +
                     "\n".join([f"- {img['tag']} ({img['id']}): {img['size'] / 1024 / 1024:.2f} MB" 
                               for img in result])
            )]
        
        elif name == "get_container_info":
            container_id = arguments["container_id"]
            container = client.containers.get(container_id)
            attrs = container.attrs
            
            info = f"""Container Information for {container_id}:

Name: {attrs.get('Name', 'N/A')}
Status: {attrs.get('State', {}).get('Status', 'N/A')}
Image: {attrs.get('Config', {}).get('Image', 'N/A')}
Created: {attrs.get('Created', 'N/A')}
Command: {' '.join(attrs.get('Config', {}).get('Cmd', []))}
Ports: {attrs.get('NetworkSettings', {}).get('Ports', {})}
Environment: {attrs.get('Config', {}).get('Env', [])}
"""
            
            return [TextContent(type="text", text=info)]
        
        else:
            return [TextContent(
                type="text",
                text=f"Unknown tool: {name}"
            )]
    
    except docker.errors.NotFound as e:
        return [TextContent(
            type="text",
            text=f"Error: Container not found - {str(e)}"
        )]
    except docker.errors.APIError as e:
        return [TextContent(
            type="text",
            text=f"Docker API Error: {str(e)}"
        )]
    except Exception as e:
        return [TextContent(
            type="text",
            text=f"Error: {str(e)}"
        )]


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


