#!/usr/bin/env python3
"""
MCP Server for:
- Spring Boot Orders API (REST)
- Bitbucket (REST API)
- Confluence (REST API)
- AWS Lambda (invoke)
- Terraform (plan/apply)

---

# How to Run:

# Create virtual environment
python -m venv venv
source venv/bin/activate   # or .\venv\Scripts\activate on Windows

# Install dependencies
pip install -r requirements.txt

# Set environment variables (or use .env file)
export SPRING_BOOT_BASE_URL=http://your-spring-boot-server:5000
export BITBUCKET_USERNAME=...
# ... etc.

# Run the MCP server (stdio mode)
python server.py

"""

import os
import asyncio
import subprocess
import json
from typing import Any, Dict, List, Optional
from dotenv import load_dotenv
import httpx
import boto3
from pydantic import BaseModel, Field
from mcp.server import Server, NotificationOptions
from mcp.server.models import InitializationOptions
import mcp.server.stdio
import mcp.types as types

# Load environment variables
load_dotenv()

# ----------------------------------------------------------------------
# Configuration (read from env)
# ----------------------------------------------------------------------
SPRING_BOOT_BASE_URL = os.getenv("SPRING_BOOT_BASE_URL", "http://localhost:5000")
BITBUCKET_API_URL = os.getenv("BITBUCKET_API_URL", "https://api.bitbucket.org/2.0")
BITBUCKET_USERNAME = os.getenv("BITBUCKET_USERNAME")
BITBUCKET_APP_PASSWORD = os.getenv("BITBUCKET_APP_PASSWORD")
CONFLUENCE_BASE_URL = os.getenv("CONFLUENCE_BASE_URL")
CONFLUENCE_USERNAME = os.getenv("CONFLUENCE_USERNAME")
CONFLUENCE_API_TOKEN = os.getenv("CONFLUENCE_API_TOKEN")
AWS_REGION = os.getenv("AWS_REGION", "us-east-1")
LAMBDA_FUNCTION_NAME = os.getenv("LAMBDA_FUNCTION_NAME")  # optional, can be passed per tool

# ----------------------------------------------------------------------
# HTTP Clients (with auth)
# ----------------------------------------------------------------------
bitbucket_auth = None
if BITBUCKET_USERNAME and BITBUCKET_APP_PASSWORD:
    bitbucket_auth = httpx.BasicAuth(BITBUCKET_USERNAME, BITBUCKET_APP_PASSWORD)

confluence_auth = None
if CONFLUENCE_USERNAME and CONFLUENCE_API_TOKEN:
    confluence_auth = httpx.BasicAuth(CONFLUENCE_USERNAME, CONFLUENCE_API_TOKEN)

# ----------------------------------------------------------------------
# Helper: Call Spring Boot REST endpoints
# ----------------------------------------------------------------------
async def spring_get(endpoint: str) -> Dict[str, Any]:
    async with httpx.AsyncClient() as client:
        resp = await client.get(f"{SPRING_BOOT_BASE_URL}{endpoint}")
        resp.raise_for_status()
        return resp.json()

async def spring_post(endpoint: str, data: Dict[str, Any]) -> Dict[str, Any]:
    async with httpx.AsyncClient() as client:
        resp = await client.post(f"{SPRING_BOOT_BASE_URL}{endpoint}", json=data)
        resp.raise_for_status()
        return resp.json()

async def spring_put(endpoint: str, data: Dict[str, Any]) -> Dict[str, Any]:
    async with httpx.AsyncClient() as client:
        resp = await client.put(f"{SPRING_BOOT_BASE_URL}{endpoint}", json=data)
        resp.raise_for_status()
        return resp.json()

async def spring_delete(endpoint: str) -> None:
    async with httpx.AsyncClient() as client:
        resp = await client.delete(f"{SPRING_BOOT_BASE_URL}{endpoint}")
        resp.raise_for_status()

# ----------------------------------------------------------------------
# MCP Server Instance
# ----------------------------------------------------------------------
app = Server("engineering-mcp-server")

# ----------------------------------------------------------------------
# 1. Spring Boot Order Tools
# ----------------------------------------------------------------------
@app.list_tools()
async def list_tools() -> list[types.Tool]:
    return [
        # Orders
        types.Tool(
            name="get_all_orders",
            description="Retrieve all orders from Spring Boot app",
            inputSchema={
                "type": "object",
                "properties": {},
                "required": []
            }
        ),
        types.Tool(
            name="get_order_by_id",
            description="Get a single order by its ID",
            inputSchema={
                "type": "object",
                "properties": {
                    "order_id": {"type": "integer", "description": "Order ID"}
                },
                "required": ["order_id"]
            }
        ),
        types.Tool(
            name="create_order",
            description="Create a new order",
            inputSchema={
                "type": "object",
                "properties": {
                    "userId": {"type": "integer"},
                    "productName": {"type": "string"},
                    "quantity": {"type": "integer"},
                    "status": {"type": "string", "description": "Optional, e.g. PENDING"}
                },
                "required": ["userId", "productName", "quantity"]
            }
        ),
        types.Tool(
            name="update_order_status",
            description="Update status of an existing order",
            inputSchema={
                "type": "object",
                "properties": {
                    "order_id": {"type": "integer"},
                    "status": {"type": "string"}
                },
                "required": ["order_id", "status"]
            }
        ),
        types.Tool(
            name="delete_order",
            description="Delete an order by ID",
            inputSchema={
                "type": "object",
                "properties": {
                    "order_id": {"type": "integer"}
                },
                "required": ["order_id"]
            }
        ),
        # Users
        types.Tool(
            name="get_all_users",
            description="Retrieve all users",
            inputSchema={"type": "object", "properties": {}, "required": []}
        ),
        types.Tool(
            name="get_user_by_id",
            description="Get user by ID",
            inputSchema={
                "type": "object",
                "properties": {"user_id": {"type": "integer"}},
                "required": ["user_id"]
            }
        ),
        # Bitbucket tools
        types.Tool(
            name="bitbucket_list_repos",
            description="List repositories in a Bitbucket workspace",
            inputSchema={
                "type": "object",
                "properties": {
                    "workspace": {"type": "string", "description": "Bitbucket workspace slug"}
                },
                "required": ["workspace"]
            }
        ),
        types.Tool(
            name="bitbucket_get_file_content",
            description="Get content of a file from a Bitbucket repo",
            inputSchema={
                "type": "object",
                "properties": {
                    "workspace": {"type": "string"},
                    "repo_slug": {"type": "string"},
                    "file_path": {"type": "string"},
                    "ref": {"type": "string", "description": "Branch/tag/commit, default 'main'"}
                },
                "required": ["workspace", "repo_slug", "file_path"]
            }
        ),
        # Confluence tools
        types.Tool(
            name="confluence_search_pages",
            description="Search Confluence pages by text",
            inputSchema={
                "type": "object",
                "properties": {
                    "query": {"type": "string"},
                    "space_key": {"type": "string", "description": "Optional space key"}
                },
                "required": ["query"]
            }
        ),
        types.Tool(
            name="confluence_get_page",
            description="Get content of a Confluence page by ID",
            inputSchema={
                "type": "object",
                "properties": {"page_id": {"type": "string"}},
                "required": ["page_id"]
            }
        ),
        # Lambda tools
        types.Tool(
            name="lambda_invoke",
            description="Invoke an AWS Lambda function",
            inputSchema={
                "type": "object",
                "properties": {
                    "function_name": {"type": "string", "description": "Lambda function name"},
                    "payload": {"type": "object", "description": "JSON payload to send"}
                },
                "required": ["function_name"]
            }
        ),
        # Terraform tools
        types.Tool(
            name="terraform_plan",
            description="Run terraform plan in a given directory",
            inputSchema={
                "type": "object",
                "properties": {
                    "directory": {"type": "string", "description": "Absolute path to Terraform module"}
                },
                "required": ["directory"]
            }
        ),
        types.Tool(
            name="terraform_apply",
            description="Run terraform apply in a given directory (auto-approve)",
            inputSchema={
                "type": "object",
                "properties": {
                    "directory": {"type": "string"}
                },
                "required": ["directory"]
            }
        ),
    ]

@app.call_tool()
async def call_tool(name: str, arguments: Any) -> list[types.TextContent]:
    try:
        # --------------------------------------------------------------
        # Spring Boot Orders
        # --------------------------------------------------------------
        if name == "get_all_orders":
            data = await spring_get("/api/orders")
            return [types.TextContent(type="text", text=json.dumps(data, indent=2))]
        
        elif name == "get_order_by_id":
            order_id = arguments["order_id"]
            data = await spring_get(f"/api/orders/{order_id}")
            return [types.TextContent(type="text", text=json.dumps(data, indent=2))]
        
        elif name == "create_order":
            payload = {
                "userId": arguments["userId"],
                "productName": arguments["productName"],
                "quantity": arguments["quantity"],
                "status": arguments.get("status", "PENDING")
            }
            data = await spring_post("/api/orders", payload)
            return [types.TextContent(type="text", text=f"Order created: {json.dumps(data)}")]
        
        elif name == "update_order_status":
            order_id = arguments["order_id"]
            payload = {"status": arguments["status"]}
            data = await spring_put(f"/api/orders/{order_id}/status", payload)
            return [types.TextContent(type="text", text=f"Order {order_id} updated: {json.dumps(data)}")]
        
        elif name == "delete_order":
            order_id = arguments["order_id"]
            await spring_delete(f"/api/orders/{order_id}")
            return [types.TextContent(type="text", text=f"Order {order_id} deleted successfully")]
        
        # --------------------------------------------------------------
        # Spring Boot Users
        # --------------------------------------------------------------
        elif name == "get_all_users":
            data = await spring_get("/api/users")
            return [types.TextContent(type="text", text=json.dumps(data, indent=2))]
        
        elif name == "get_user_by_id":
            user_id = arguments["user_id"]
            data = await spring_get(f"/api/users/{user_id}")
            return [types.TextContent(type="text", text=json.dumps(data, indent=2))]
        
        # --------------------------------------------------------------
        # Bitbucket
        # --------------------------------------------------------------
        elif name == "bitbucket_list_repos":
            workspace = arguments["workspace"]
            url = f"{BITBUCKET_API_URL}/repositories/{workspace}"
            async with httpx.AsyncClient(auth=bitbucket_auth) as client:
                resp = await client.get(url)
                resp.raise_for_status()
                repos = resp.json()
            # Return only relevant fields
            result = [{"name": r["name"], "slug": r["slug"], "description": r.get("description")} for r in repos.get("values", [])]
            return [types.TextContent(type="text", text=json.dumps(result, indent=2))]
        
        elif name == "bitbucket_get_file_content":
            workspace = arguments["workspace"]
            repo_slug = arguments["repo_slug"]
            file_path = arguments["file_path"]
            ref = arguments.get("ref", "main")
            url = f"{BITBUCKET_API_URL}/repositories/{workspace}/{repo_slug}/src/{ref}/{file_path}"
            async with httpx.AsyncClient(auth=bitbucket_auth) as client:
                resp = await client.get(url)
                resp.raise_for_status()
                content = resp.text
            return [types.TextContent(type="text", text=content)]
        
        # --------------------------------------------------------------
        # Confluence
        # --------------------------------------------------------------
        elif name == "confluence_search_pages":
            query = arguments["query"]
            space = arguments.get("space_key")
            cql = f'text~"{query}"'
            if space:
                cql += f' and space={space}'
            url = f"{CONFLUENCE_BASE_URL}/wiki/rest/api/content/search?cql={cql}"
            async with httpx.AsyncClient(auth=confluence_auth) as client:
                resp = await client.get(url)
                resp.raise_for_status()
                data = resp.json()
            pages = [{"id": p["id"], "title": p["title"], "url": p["_links"]["base"] + p["_links"]["self"]} for p in data.get("results", [])]
            return [types.TextContent(type="text", text=json.dumps(pages, indent=2))]
        
        elif name == "confluence_get_page":
            page_id = arguments["page_id"]
            url = f"{CONFLUENCE_BASE_URL}/wiki/rest/api/content/{page_id}?expand=body.storage"
            async with httpx.AsyncClient(auth=confluence_auth) as client:
                resp = await client.get(url)
                resp.raise_for_status()
                data = resp.json()
            content = data.get("body", {}).get("storage", {}).get("value", "")
            return [types.TextContent(type="text", text=content)]
        
        # --------------------------------------------------------------
        # AWS Lambda
        # --------------------------------------------------------------
        elif name == "lambda_invoke":
            function_name = arguments["function_name"]
            payload = arguments.get("payload", {})
            lambda_client = boto3.client("lambda", region_name=AWS_REGION)
            response = lambda_client.invoke(
                FunctionName=function_name,
                InvocationType="RequestResponse",
                Payload=json.dumps(payload)
            )
            result = json.loads(response["Payload"].read().decode())
            return [types.TextContent(type="text", text=json.dumps(result, indent=2))]
        
        # --------------------------------------------------------------
        # Terraform
        # --------------------------------------------------------------
        elif name == "terraform_plan":
            directory = arguments["directory"]
            proc = await asyncio.create_subprocess_exec(
                "terraform", "plan", "-no-color",
                cwd=directory,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE
            )
            stdout, stderr = await proc.communicate()
            if proc.returncode != 0:
                return [types.TextContent(type="text", text=f"Terraform plan failed:\n{stderr.decode()}")]
            return [types.TextContent(type="text", text=stdout.decode())]
        
        elif name == "terraform_apply":
            directory = arguments["directory"]
            proc = await asyncio.create_subprocess_exec(
                "terraform", "apply", "-auto-approve", "-no-color",
                cwd=directory,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE
            )
            stdout, stderr = await proc.communicate()
            if proc.returncode != 0:
                return [types.TextContent(type="text", text=f"Terraform apply failed:\n{stderr.decode()}")]
            return [types.TextContent(type="text", text=stdout.decode())]
        
        else:
            raise ValueError(f"Unknown tool: {name}")
    
    except Exception as e:
        return [types.TextContent(type="text", text=f"Error executing {name}: {str(e)}")]

# ----------------------------------------------------------------------
# Main entry point
# ----------------------------------------------------------------------
async def main():
    async with mcp.server.stdio.stdio_server() as (read_stream, write_stream):
        await app.run(
            read_stream,
            write_stream,
            InitializationOptions(
                server_name="engineering-mcp-server",
                server_version="1.0.0",
                capabilities=app.get_capabilities(
                    notification_options=NotificationOptions(),
                    experimental_capabilities={}
                )
            )
        )

if __name__ == "__main__":
    asyncio.run(main())