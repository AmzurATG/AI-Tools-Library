#!/usr/bin/env python3
"""
Grafana MCP Server
Provides tools for managing Grafana dashboards and querying data sources.
"""

import os
import sys
import json
from typing import Any, Sequence
from dotenv import load_dotenv
import requests
from mcp.server import Server
from mcp.server.stdio import stdio_server
from mcp.types import Tool, TextContent

# Load environment variables
load_dotenv()

# Grafana configuration
GRAFANA_URL = os.getenv("GRAFANA_URL", "http://localhost:3000")
GRAFANA_USERNAME = os.getenv("GRAFANA_USERNAME", "admin")
GRAFANA_PASSWORD = os.getenv("GRAFANA_PASSWORD", "admin")
GRAFANA_API_KEY = os.getenv("GRAFANA_API_KEY", "")

# Create MCP server
app = Server("grafana-mcp")

# Authentication
auth = None
if GRAFANA_API_KEY:
    auth = ("api_key", GRAFANA_API_KEY)
else:
    auth = (GRAFANA_USERNAME, GRAFANA_PASSWORD)


def make_request(method: str, endpoint: str, data: dict = None, params: dict = None) -> dict:
    """Make a request to Grafana API."""
    try:
        url = f"{GRAFANA_URL}{endpoint}"
        headers = {"Content-Type": "application/json"}
        
        if method.upper() == "GET":
            response = requests.get(url, auth=auth, headers=headers, params=params, timeout=10)
        elif method.upper() == "POST":
            response = requests.post(url, auth=auth, headers=headers, json=data, params=params, timeout=10)
        elif method.upper() == "PUT":
            response = requests.put(url, auth=auth, headers=headers, json=data, params=params, timeout=10)
        elif method.upper() == "DELETE":
            response = requests.delete(url, auth=auth, headers=headers, params=params, timeout=10)
        else:
            raise Exception(f"Unsupported HTTP method: {method}")
        
        response.raise_for_status()
        return response.json() if response.content else {}
    except requests.exceptions.RequestException as e:
        raise Exception(f"Grafana API error: {str(e)}")


@app.list_tools()
async def list_tools() -> list[Tool]:
    """List all available Grafana tools."""
    return [
        Tool(
            name="list_dashboards",
            description="List all Grafana dashboards.",
            inputSchema={
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": "Search query to filter dashboards (optional)"
                    },
                    "tag": {
                        "type": "string",
                        "description": "Filter by tag (optional)"
                    }
                }
            }
        ),
        Tool(
            name="get_dashboard",
            description="Get detailed information about a specific dashboard by UID or ID.",
            inputSchema={
                "type": "object",
                "properties": {
                    "dashboard_uid": {
                        "type": "string",
                        "description": "Dashboard UID (preferred)"
                    },
                    "dashboard_id": {
                        "type": "string",
                        "description": "Dashboard ID (alternative to UID)"
                    }
                }
            }
        ),
        Tool(
            name="create_dashboard",
            description="Create a new Grafana dashboard.",
            inputSchema={
                "type": "object",
                "properties": {
                    "title": {
                        "type": "string",
                        "description": "Dashboard title"
                    },
                    "panels": {
                        "type": "array",
                        "items": {"type": "object"},
                        "description": "Array of panel definitions (optional, can create empty dashboard)"
                    },
                    "tags": {
                        "type": "array",
                        "items": {"type": "string"},
                        "description": "Dashboard tags"
                    },
                    "folder_uid": {
                        "type": "string",
                        "description": "Folder UID to place dashboard in (optional)"
                    }
                },
                "required": ["title"]
            }
        ),
        Tool(
            name="search_dashboards",
            description="Search for dashboards by query string.",
            inputSchema={
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": "Search query"
                    },
                    "type": {
                        "type": "string",
                        "enum": ["dash-db", "dash-folder"],
                        "description": "Type of item to search for"
                    },
                    "tag": {
                        "type": "string",
                        "description": "Filter by tag"
                    }
                },
                "required": ["query"]
            }
        ),
        Tool(
            name="get_panel_data",
            description="Get data for a specific panel from a dashboard.",
            inputSchema={
                "type": "object",
                "properties": {
                    "dashboard_uid": {
                        "type": "string",
                        "description": "Dashboard UID"
                    },
                    "panel_id": {
                        "type": "integer",
                        "description": "Panel ID"
                    },
                    "time_from": {
                        "type": "string",
                        "description": "Start time in RFC3339 or Unix timestamp"
                    },
                    "time_to": {
                        "type": "string",
                        "description": "End time in RFC3339 or Unix timestamp"
                    }
                },
                "required": ["dashboard_uid", "panel_id"]
            }
        ),
        Tool(
            name="list_data_sources",
            description="List all configured data sources in Grafana.",
            inputSchema={
                "type": "object",
                "properties": {}
            }
        ),
        Tool(
            name="get_dashboard_health",
            description="Check if Grafana is accessible and get version information.",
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
        if name == "list_dashboards":
            query = arguments.get("query")
            tag = arguments.get("tag")
            
            params = {}
            if query:
                params["query"] = query
            if tag:
                params["tag"] = tag
            
            result = make_request("GET", "/api/search", params=params)
            
            output = f"Dashboards ({len(result)} found):\n\n"
            for dashboard in result:
                title = dashboard.get("title", "Unknown")
                uid = dashboard.get("uid", "N/A")
                tags = dashboard.get("tags", [])
                output += f"- {title} (UID: {uid})\n"
                if tags:
                    output += f"  Tags: {', '.join(tags)}\n"
                output += "\n"
            
            return [TextContent(type="text", text=output)]
        
        elif name == "get_dashboard":
            dashboard_uid = arguments.get("dashboard_uid")
            dashboard_id = arguments.get("dashboard_id")
            
            if dashboard_uid:
                endpoint = f"/api/dashboards/uid/{dashboard_uid}"
            elif dashboard_id:
                endpoint = f"/api/dashboards/id/{dashboard_id}"
            else:
                return [TextContent(type="text", text="Error: dashboard_uid or dashboard_id required")]
            
            result = make_request("GET", endpoint)
            
            dashboard = result.get("dashboard", {})
            meta = result.get("meta", {})
            
            output = f"Dashboard: {dashboard.get('title', 'Unknown')}\n"
            output += f"UID: {dashboard.get('uid', 'N/A')}\n"
            output += f"ID: {dashboard.get('id', 'N/A')}\n"
            output += f"Tags: {', '.join(dashboard.get('tags', []))}\n"
            output += f"Panels: {len(dashboard.get('panels', []))}\n"
            output += f"Version: {meta.get('version', 'N/A')}\n"
            
            return [TextContent(type="text", text=output)]
        
        elif name == "create_dashboard":
            title = arguments["title"]
            panels = arguments.get("panels", [])
            tags = arguments.get("tags", [])
            folder_uid = arguments.get("folder_uid")
            
            dashboard_data = {
                "dashboard": {
                    "title": title,
                    "tags": tags,
                    "timezone": "browser",
                    "schemaVersion": 16,
                    "version": 0,
                    "panels": panels if panels else []
                },
                "overwrite": False
            }
            
            if folder_uid:
                dashboard_data["folderUid"] = folder_uid
            
            result = make_request("POST", "/api/dashboards/db", data=dashboard_data)
            
            output = f"Dashboard created successfully!\n"
            output += f"Title: {title}\n"
            output += f"UID: {result.get('uid', 'N/A')}\n"
            output += f"URL: {result.get('url', 'N/A')}\n"
            
            return [TextContent(type="text", text=output)]
        
        elif name == "search_dashboards":
            query = arguments["query"]
            dashboard_type = arguments.get("type")
            tag = arguments.get("tag")
            
            params = {"query": query}
            if dashboard_type:
                params["type"] = dashboard_type
            if tag:
                params["tag"] = tag
            
            result = make_request("GET", "/api/search", params=params)
            
            output = f"Search Results for '{query}' ({len(result)} found):\n\n"
            for dashboard in result:
                title = dashboard.get("title", "Unknown")
                uid = dashboard.get("uid", "N/A")
                output += f"- {title} (UID: {uid})\n"
            
            return [TextContent(type="text", text=output)]
        
        elif name == "get_panel_data":
            dashboard_uid = arguments["dashboard_uid"]
            panel_id = arguments["panel_id"]
            time_from = arguments.get("time_from", "now-1h")
            time_to = arguments.get("time_to", "now")
            
            # Get dashboard first to get panel query
            dashboard_result = make_request("GET", f"/api/dashboards/uid/{dashboard_uid}")
            dashboard = dashboard_result.get("dashboard", {})
            panels = dashboard.get("panels", [])
            
            panel = None
            for p in panels:
                if p.get("id") == panel_id:
                    panel = p
                    break
            
            if not panel:
                return [TextContent(type="text", text=f"Panel {panel_id} not found in dashboard")]
            
            # Extract query from panel
            targets = panel.get("targets", [])
            
            output = f"Panel Data for Panel {panel_id}:\n"
            output += f"Title: {panel.get('title', 'Unknown')}\n"
            output += f"Type: {panel.get('type', 'Unknown')}\n"
            output += f"Time Range: {time_from} to {time_to}\n"
            output += f"Targets: {len(targets)}\n"
            
            for target in targets:
                output += f"  - {target.get('expr', target.get('refId', 'N/A'))}\n"
            
            return [TextContent(type="text", text=output)]
        
        elif name == "list_data_sources":
            result = make_request("GET", "/api/datasources")
            
            output = f"Data Sources ({len(result)} configured):\n\n"
            for ds in result:
                name = ds.get("name", "Unknown")
                ds_type = ds.get("type", "Unknown")
                uid = ds.get("uid", "N/A")
                output += f"- {name} ({ds_type}) - UID: {uid}\n"
            
            return [TextContent(type="text", text=output)]
        
        elif name == "get_dashboard_health":
            try:
                result = make_request("GET", "/api/health")
                
                output = f"Grafana Health Status:\n"
                output += f"Database: {result.get('database', 'unknown')}\n"
                output += f"Version: {result.get('version', 'unknown')}\n"
                
                # Also get version info
                try:
                    version_result = make_request("GET", "/api/health")
                    output += f"Status: Healthy\n"
                except:
                    pass
                
                return [TextContent(type="text", text=output)]
            except Exception as e:
                return [TextContent(type="text", text=f"Error connecting to Grafana: {str(e)}")]
        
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


