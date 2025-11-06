#!/usr/bin/env python3
"""
Loki MCP Server
Provides tools for querying logs from Grafana Loki.
"""

import os
import sys
from typing import Any, Sequence
from dotenv import load_dotenv
import requests
from mcp.server import Server
from mcp.server.stdio import stdio_server
from mcp.types import Tool, TextContent

# Load environment variables
load_dotenv()

# Loki configuration
LOKI_URL = os.getenv("LOKI_URL", "http://localhost:3100")

# Create MCP server
app = Server("loki-mcp")


def make_request(endpoint: str, params: dict = None) -> dict:
    """Make a request to Loki API."""
    try:
        url = f"{LOKI_URL}{endpoint}"
        response = requests.get(url, params=params, timeout=10)
        response.raise_for_status()
        return response.json()
    except requests.exceptions.RequestException as e:
        raise Exception(f"Loki API error: {str(e)}")


@app.list_tools()
async def list_tools() -> list[Tool]:
    """List all available Loki tools."""
    return [
        Tool(
            name="query_logs",
            description="Query logs using LogQL. Returns log entries matching the query.",
            inputSchema={
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": "LogQL query string (e.g., '{job=\"varlogs\"}', '{level=\"error\"}')"
                    },
                    "limit": {
                        "type": "integer",
                        "description": "Maximum number of entries to return (default: 100)",
                        "default": 100
                    },
                    "start": {
                        "type": "string",
                        "description": "Start time in RFC3339 or Unix timestamp (optional)"
                    },
                    "end": {
                        "type": "string",
                        "description": "End time in RFC3339 or Unix timestamp (optional)"
                    }
                },
                "required": ["query"]
            }
        ),
        Tool(
            name="search_logs",
            description="Search for logs containing specific text across all labels.",
            inputSchema={
                "type": "object",
                "properties": {
                    "search_text": {
                        "type": "string",
                        "description": "Text to search for in log entries"
                    },
                    "limit": {
                        "type": "integer",
                        "description": "Maximum number of entries to return (default: 100)",
                        "default": 100
                    },
                    "time_range": {
                        "type": "string",
                        "description": "Time range (e.g., '1h', '30m', '24h') - defaults to last 1 hour",
                        "default": "1h"
                    }
                },
                "required": ["search_text"]
            }
        ),
        Tool(
            name="get_label_values",
            description="Get all values for a specific label.",
            inputSchema={
                "type": "object",
                "properties": {
                    "label_name": {
                        "type": "string",
                        "description": "Name of the label (e.g., 'job', 'level', 'container')"
                    }
                },
                "required": ["label_name"]
            }
        ),
        Tool(
            name="get_log_streams",
            description="Get all available log streams with their labels.",
            inputSchema={
                "type": "object",
                "properties": {
                    "start": {
                        "type": "string",
                        "description": "Start time in RFC3339 or Unix timestamp (optional)"
                    },
                    "end": {
                        "type": "string",
                        "description": "End time in RFC3339 or Unix timestamp (optional)"
                    }
                }
            }
        ),
        Tool(
            name="get_error_logs",
            description="Get all error-level logs within a time range.",
            inputSchema={
                "type": "object",
                "properties": {
                    "time_range": {
                        "type": "string",
                        "description": "Time range (e.g., '1h', '30m', '24h') - defaults to last 1 hour",
                        "default": "1h"
                    },
                    "limit": {
                        "type": "integer",
                        "description": "Maximum number of entries to return (default: 100)",
                        "default": 100
                    }
                }
            }
        ),
        Tool(
            name="get_container_logs",
            description="Get logs for a specific container by container name.",
            inputSchema={
                "type": "object",
                "properties": {
                    "container_name": {
                        "type": "string",
                        "description": "Name of the container"
                    },
                    "limit": {
                        "type": "integer",
                        "description": "Maximum number of entries to return (default: 100)",
                        "default": 100
                    },
                    "time_range": {
                        "type": "string",
                        "description": "Time range (e.g., '1h', '30m', '24h') - defaults to last 1 hour",
                        "default": "1h"
                    }
                },
                "required": ["container_name"]
            }
        )
    ]


@app.call_tool()
async def call_tool(name: str, arguments: dict) -> Sequence[TextContent]:
    """Handle tool calls."""
    try:
        if name == "query_logs":
            query = arguments["query"]
            limit = arguments.get("limit", 100)
            start = arguments.get("start")
            end = arguments.get("end")
            
            params = {
                "query": query,
                "limit": str(limit)
            }
            if start:
                params["start"] = start
            if end:
                params["end"] = end
            
            result = make_request("/loki/api/v1/query_range", params)
            
            status = result.get("status")
            if status == "success":
                data = result.get("data", {})
                result_data = data.get("result", [])
                
                output = f"Log Query Results ({len(result_data)} streams):\n\n"
                for stream in result_data:
                    labels = stream.get("stream", {})
                    values = stream.get("values", [])
                    output += f"Labels: {labels}\n"
                    output += f"Entries: {len(values)}\n"
                    for value in values[-10:]:  # Show last 10 entries
                        timestamp, log_entry = value
                        output += f"  [{timestamp}] {log_entry}\n"
                    if len(values) > 10:
                        output += f"  ... and {len(values) - 10} more entries\n"
                    output += "\n"
                
                return [TextContent(type="text", text=output)]
            else:
                error = result.get("error", "Unknown error")
                return [TextContent(type="text", text=f"Query failed: {error}")]
        
        elif name == "search_logs":
            search_text = arguments["search_text"]
            limit = arguments.get("limit", 100)
            time_range = arguments.get("time_range", "1h")
            
            # Build query to search for text
            query = f'{{}} |= "{search_text}"'
            
            # For time range, we'd need to calculate start/end
            # For now, use a simple query
            params = {
                "query": query,
                "limit": str(limit)
            }
            
            result = make_request("/loki/api/v1/query_range", params)
            
            status = result.get("status")
            if status == "success":
                data = result.get("data", {})
                result_data = data.get("result", [])
                
                output = f"Search Results for '{search_text}' ({len(result_data)} streams):\n\n"
                for stream in result_data:
                    labels = stream.get("stream", {})
                    values = stream.get("values", [])
                    output += f"Labels: {labels}\n"
                    for value in values:
                        timestamp, log_entry = value
                        output += f"  [{timestamp}] {log_entry}\n"
                    output += "\n"
                
                return [TextContent(type="text", text=output)]
            else:
                error = result.get("error", "Unknown error")
                return [TextContent(type="text", text=f"Search failed: {error}")]
        
        elif name == "get_label_values":
            label_name = arguments["label_name"]
            
            result = make_request(f"/loki/api/v1/label/{label_name}/values")
            
            status = result.get("status")
            if status == "success":
                values = result.get("data", [])
                
                output = f"Label Values for '{label_name}' ({len(values)} values):\n\n"
                for value in sorted(values):
                    output += f"- {value}\n"
                
                return [TextContent(type="text", text=output)]
            else:
                error = result.get("error", "Unknown error")
                return [TextContent(type="text", text=f"Failed to get label values: {error}")]
        
        elif name == "get_log_streams":
            start = arguments.get("start")
            end = arguments.get("end")
            
            params = {}
            if start:
                params["start"] = start
            if end:
                params["end"] = end
            
            result = make_request("/loki/api/v1/labels", params)
            
            status = result.get("status")
            if status == "success":
                labels = result.get("data", [])
                
                output = f"Available Labels ({len(labels)} labels):\n\n"
                for label in sorted(labels):
                    output += f"- {label}\n"
                
                return [TextContent(type="text", text=output)]
            else:
                error = result.get("error", "Unknown error")
                return [TextContent(type="text", text=f"Failed to get log streams: {error}")]
        
        elif name == "get_error_logs":
            time_range = arguments.get("time_range", "1h")
            limit = arguments.get("limit", 100)
            
            # Query for error logs
            query = '{level="error"}'
            
            params = {
                "query": query,
                "limit": str(limit)
            }
            
            result = make_request("/loki/api/v1/query_range", params)
            
            status = result.get("status")
            if status == "success":
                data = result.get("data", {})
                result_data = data.get("result", [])
                
                output = f"Error Logs ({len(result_data)} streams):\n\n"
                for stream in result_data:
                    labels = stream.get("stream", {})
                    values = stream.get("values", [])
                    output += f"Labels: {labels}\n"
                    for value in values:
                        timestamp, log_entry = value
                        output += f"  [{timestamp}] {log_entry}\n"
                    output += "\n"
                
                return [TextContent(type="text", text=output)]
            else:
                error = result.get("error", "Unknown error")
                return [TextContent(type="text", text=f"Failed to get error logs: {error}")]
        
        elif name == "get_container_logs":
            container_name = arguments["container_name"]
            limit = arguments.get("limit", 100)
            time_range = arguments.get("time_range", "1h")
            
            # Query for container logs
            query = f'{{container="{container_name}"}}'
            
            params = {
                "query": query,
                "limit": str(limit)
            }
            
            result = make_request("/loki/api/v1/query_range", params)
            
            status = result.get("status")
            if status == "success":
                data = result.get("data", {})
                result_data = data.get("result", [])
                
                output = f"Logs for container '{container_name}' ({len(result_data)} streams):\n\n"
                for stream in result_data:
                    labels = stream.get("stream", {})
                    values = stream.get("values", [])
                    output += f"Labels: {labels}\n"
                    for value in values[-20:]:  # Show last 20 entries
                        timestamp, log_entry = value
                        output += f"  [{timestamp}] {log_entry}\n"
                    if len(values) > 20:
                        output += f"  ... and {len(values) - 20} more entries\n"
                    output += "\n"
                
                return [TextContent(type="text", text=output)]
            else:
                error = result.get("error", "Unknown error")
                return [TextContent(type="text", text=f"Failed to get container logs: {error}")]
        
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


