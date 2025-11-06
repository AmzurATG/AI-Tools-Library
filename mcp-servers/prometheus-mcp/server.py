#!/usr/bin/env python3
"""
Prometheus MCP Server
Provides tools for querying Prometheus metrics and managing alerts.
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

# Prometheus configuration
PROMETHEUS_URL = os.getenv("PROMETHEUS_URL", "http://localhost:9090")

# Create MCP server
app = Server("prometheus-mcp")


def make_request(endpoint: str, params: dict = None) -> dict:
    """Make a request to Prometheus API."""
    try:
        url = f"{PROMETHEUS_URL}{endpoint}"
        response = requests.get(url, params=params, timeout=10)
        response.raise_for_status()
        return response.json()
    except requests.exceptions.RequestException as e:
        raise Exception(f"Prometheus API error: {str(e)}")


@app.list_tools()
async def list_tools() -> list[Tool]:
    """List all available Prometheus tools."""
    return [
        Tool(
            name="query_metrics",
            description="Execute a PromQL query against Prometheus. Returns instant query results.",
            inputSchema={
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": "PromQL query string (e.g., 'up', 'cpu_usage{instance=\"localhost\"}')"
                    },
                    "time": {
                        "type": "string",
                        "description": "Evaluation timestamp in RFC3339 or Unix timestamp (optional, defaults to now)"
                    }
                },
                "required": ["query"]
            }
        ),
        Tool(
            name="query_range",
            description="Execute a PromQL range query. Returns time series data over a time range.",
            inputSchema={
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": "PromQL query string"
                    },
                    "start": {
                        "type": "string",
                        "description": "Start time in RFC3339 or Unix timestamp"
                    },
                    "end": {
                        "type": "string",
                        "description": "End time in RFC3339 or Unix timestamp"
                    },
                    "step": {
                        "type": "string",
                        "description": "Query resolution step width (e.g., '15s', '1m', '5m')"
                    }
                },
                "required": ["query", "start", "end", "step"]
            }
        ),
        Tool(
            name="list_metrics",
            description="List all available metric names in Prometheus.",
            inputSchema={
                "type": "object",
                "properties": {
                    "match": {
                        "type": "string",
                        "description": "Optional label matcher to filter metrics (e.g., '{job=\"prometheus\"}')"
                    }
                }
            }
        ),
        Tool(
            name="get_metric_values",
            description="Get current values for a specific metric with optional label filters.",
            inputSchema={
                "type": "object",
                "properties": {
                    "metric_name": {
                        "type": "string",
                        "description": "Name of the metric (e.g., 'cpu_usage')"
                    },
                    "labels": {
                        "type": "object",
                        "description": "Label filters (e.g., {'instance': 'localhost', 'job': 'prometheus'})",
                        "default": {}
                    }
                },
                "required": ["metric_name"]
            }
        ),
        Tool(
            name="get_alert_status",
            description="Get status of all configured alerts in Prometheus.",
            inputSchema={
                "type": "object",
                "properties": {}
            }
        ),
        Tool(
            name="get_targets",
            description="Get status of all scrape targets configured in Prometheus.",
            inputSchema={
                "type": "object",
                "properties": {
                    "state": {
                        "type": "string",
                        "enum": ["active", "dropped", "any"],
                        "description": "Filter targets by state (default: 'any')",
                        "default": "any"
                    }
                }
            }
        ),
        Tool(
            name="get_series",
            description="Get time series that match certain label selectors.",
            inputSchema={
                "type": "object",
                "properties": {
                    "match": {
                        "type": "array",
                        "items": {"type": "string"},
                        "description": "Label selectors (e.g., ['up', 'process_start_time_seconds{job=\"node\"}'])"
                    },
                    "start": {
                        "type": "string",
                        "description": "Start time in RFC3339 or Unix timestamp"
                    },
                    "end": {
                        "type": "string",
                        "description": "End time in RFC3339 or Unix timestamp"
                    }
                },
                "required": ["match"]
            }
        )
    ]


@app.call_tool()
async def call_tool(name: str, arguments: dict) -> Sequence[TextContent]:
    """Handle tool calls."""
    try:
        if name == "query_metrics":
            query = arguments["query"]
            time = arguments.get("time")
            
            params = {"query": query}
            if time:
                params["time"] = time
            
            result = make_request("/api/v1/query", params)
            
            status = result.get("status")
            if status == "success":
                data = result.get("data", {})
                result_type = data.get("resultType")
                results = data.get("result", [])
                
                if result_type == "vector":
                    output = f"Query Results ({len(results)} results):\n\n"
                    for item in results:
                        metric = item.get("metric", {})
                        value = item.get("value", [])
                        output += f"Metric: {metric}\n"
                        output += f"Value: {value[1]} at {value[0]}\n\n"
                elif result_type == "scalar":
                    value = results
                    output = f"Scalar Result: {value}\n"
                else:
                    output = f"Result Type: {result_type}\nResults: {results}\n"
                
                return [TextContent(type="text", text=output)]
            else:
                error = result.get("error", "Unknown error")
                return [TextContent(type="text", text=f"Query failed: {error}")]
        
        elif name == "query_range":
            query = arguments["query"]
            start = arguments["start"]
            end = arguments["end"]
            step = arguments["step"]
            
            params = {
                "query": query,
                "start": start,
                "end": end,
                "step": step
            }
            
            result = make_request("/api/v1/query_range", params)
            
            status = result.get("status")
            if status == "success":
                data = result.get("data", {})
                results = data.get("result", [])
                
                output = f"Range Query Results ({len(results)} time series):\n\n"
                for item in results:
                    metric = item.get("metric", {})
                    values = item.get("values", [])
                    output += f"Metric: {metric}\n"
                    output += f"Data Points: {len(values)}\n"
                    if values:
                        output += f"First: {values[0]}, Last: {values[-1]}\n\n"
                
                return [TextContent(type="text", text=output)]
            else:
                error = result.get("error", "Unknown error")
                return [TextContent(type="text", text=f"Query failed: {error}")]
        
        elif name == "list_metrics":
            match = arguments.get("match", "")
            
            params = {}
            if match:
                params["match[]"] = match
            
            result = make_request("/api/v1/label/__name__/values", params)
            
            status = result.get("status")
            if status == "success":
                metrics = result.get("data", [])
                output = f"Available Metrics ({len(metrics)} total):\n\n"
                for metric in sorted(metrics)[:100]:  # Show first 100
                    output += f"- {metric}\n"
                if len(metrics) > 100:
                    output += f"\n... and {len(metrics) - 100} more"
                
                return [TextContent(type="text", text=output)]
            else:
                error = result.get("error", "Unknown error")
                return [TextContent(type="text", text=f"Failed to list metrics: {error}")]
        
        elif name == "get_metric_values":
            metric_name = arguments["metric_name"]
            labels = arguments.get("labels", {})
            
            # Build query with labels
            label_filters = []
            for key, value in labels.items():
                label_filters.append(f'{key}="{value}"')
            
            if label_filters:
                query = f"{metric_name}{{{','.join(label_filters)}}}"
            else:
                query = metric_name
            
            params = {"query": query}
            result = make_request("/api/v1/query", params)
            
            status = result.get("status")
            if status == "success":
                data = result.get("data", {})
                results = data.get("result", [])
                
                output = f"Current Values for {metric_name}:\n\n"
                for item in results:
                    metric = item.get("metric", {})
                    value = item.get("value", [])
                    output += f"Labels: {metric}\n"
                    output += f"Value: {value[1]} (at {value[0]})\n\n"
                
                return [TextContent(type="text", text=output)]
            else:
                error = result.get("error", "Unknown error")
                return [TextContent(type="text", text=f"Failed to get metric values: {error}")]
        
        elif name == "get_alert_status":
            result = make_request("/api/v1/alerts")
            
            status = result.get("status")
            if status == "success":
                alerts = result.get("data", {}).get("alerts", [])
                
                output = f"Alerts Status ({len(alerts)} alerts):\n\n"
                for alert in alerts:
                    labels = alert.get("labels", {})
                    state = alert.get("state", "unknown")
                    output += f"Alert: {labels.get('alertname', 'unknown')}\n"
                    output += f"State: {state}\n"
                    output += f"Labels: {labels}\n\n"
                
                return [TextContent(type="text", text=output)]
            else:
                error = result.get("error", "Unknown error")
                return [TextContent(type="text", text=f"Failed to get alerts: {error}")]
        
        elif name == "get_targets":
            state = arguments.get("state", "any")
            
            result = make_request("/api/v1/targets")
            
            status = result.get("status")
            if status == "success":
                data = result.get("data", {})
                active_targets = data.get("activeTargets", [])
                dropped_targets = data.get("droppedTargets", [])
                
                output = f"Prometheus Targets:\n\n"
                output += f"Active Targets ({len(active_targets)}):\n"
                for target in active_targets:
                    labels = target.get("labels", {})
                    health = target.get("health", "unknown")
                    output += f"- {labels.get('job', 'unknown')}: {labels.get('instance', 'unknown')} - {health}\n"
                
                output += f"\nDropped Targets ({len(dropped_targets)}):\n"
                for target in dropped_targets:
                    labels = target.get("labels", {})
                    output += f"- {labels.get('job', 'unknown')}: {labels.get('instance', 'unknown')}\n"
                
                return [TextContent(type="text", text=output)]
            else:
                error = result.get("error", "Unknown error")
                return [TextContent(type="text", text=f"Failed to get targets: {error}")]
        
        elif name == "get_series":
            match = arguments["match"]
            start = arguments.get("start")
            end = arguments.get("end")
            
            params = {"match[]": match}
            if start:
                params["start"] = start
            if end:
                params["end"] = end
            
            result = make_request("/api/v1/series", params)
            
            status = result.get("status")
            if status == "success":
                series = result.get("data", [])
                
                output = f"Time Series ({len(series)} series found):\n\n"
                for item in series[:50]:  # Show first 50
                    output += f"{item}\n"
                if len(series) > 50:
                    output += f"\n... and {len(series) - 50} more"
                
                return [TextContent(type="text", text=output)]
            else:
                error = result.get("error", "Unknown error")
                return [TextContent(type="text", text=f"Failed to get series: {error}")]
        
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


