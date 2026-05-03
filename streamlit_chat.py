import streamlit as st
import asyncio
import json
import sys
from mcp_client import MCPClient

if sys.platform == "win32":
    asyncio.set_event_loop_policy(asyncio.WindowsProactorEventLoopPolicy())

# Set page config
st.set_page_config(page_title="Engineering Assistant", layout="wide")
st.title("🤖 Engineering MCP Assistant")
st.markdown("Ask me about orders, users, Bitbucket, Confluence, Lambda, or Terraform!")

# Initialize session state for chat history
if "messages" not in st.session_state:
    st.session_state.messages = []
if "available_tools" not in st.session_state:
    st.session_state.available_tools = []

# Server script path
SERVER_SCRIPT = "server.py"

async def call_tool(tool_name: str, tool_args: dict) -> str:
    """
    Create a fresh client connection, call the tool, and clean up.
    This avoids Streamlit's session state serialization issues.
    """
    try:
        client = MCPClient(["python", SERVER_SCRIPT])
        await client.__aenter__()
        try:
            result = await client.call_tool(tool_name, tool_args)
            return result
        finally:
            await client.__aexit__(None, None, None)
    except Exception as e:
        raise Exception(f"Tool call failed: {str(e)}")

async def get_available_tools() -> list:
    """Get list of available tools from the server."""
    try:
        client = MCPClient(["python", SERVER_SCRIPT])
        await client.__aenter__()
        try:
            tools = await client.list_tools()
            return [t["name"] for t in tools]
        finally:
            await client.__aexit__(None, None, None)
    except Exception as e:
        st.error(f"Failed to fetch tools: {str(e)}")
        return []

# Helper function to parse natural language into tool calls
def parse_prompt(prompt: str, available_tools: list) -> tuple:
    prompt_lower = prompt.lower()

    if "all orders" in prompt_lower or "show orders" in prompt_lower:
        return "get_all_orders", {}
    if "create order" in prompt_lower:
        import re
        user_match = re.search(r'user (\d+)', prompt_lower)
        product_match = re.search(r'product [\'\"]?([a-zA-Z0-9 ]+)[\'\"]?', prompt_lower)
        qty_match = re.search(r'quantity (\d+)', prompt_lower)
        if user_match and product_match and qty_match:
            return "create_order", {
                "userId": int(user_match.group(1)),
                "productName": product_match.group(1).strip(),
                "quantity": int(qty_match.group(1))
            }
        return "create_order", {"userId": 1, "productName": "Default Product", "quantity": 1}

    if "order" in prompt_lower and "id" in prompt_lower:
        import re
        id_match = re.search(r'id (\d+)', prompt_lower)
        if id_match:
            return "get_order_by_id", {"order_id": int(id_match.group(1))}

    if "all users" in prompt_lower or "show users" in prompt_lower:
        return "get_all_users", {}
    if "user" in prompt_lower and "id" in prompt_lower:
        import re
        id_match = re.search(r'id (\d+)', prompt_lower)
        if id_match:
            return "get_user_by_id", {"user_id": int(id_match.group(1))}

    if "bitbucket" in prompt_lower and "repo" in prompt_lower:
        import re
        workspace_match = re.search(r'workspace [\'\"]?([a-zA-Z0-9_-]+)[\'\"]?', prompt_lower)
        if workspace_match:
            return "bitbucket_list_repos", {"workspace": workspace_match.group(1)}
        return "bitbucket_list_repos", {"workspace": "your-workspace"}

    if "confluence" in prompt_lower and "search" in prompt_lower:
        import re
        query_match = re.search(r'search [\'\"]?(.+?)[\'\"]?$', prompt_lower)
        if query_match:
            return "confluence_search_pages", {"query": query_match.group(1)}
        return "confluence_search_pages", {"query": "api"}

    if "invoke lambda" in prompt_lower:
        import re
        func_match = re.search(r'lambda [\'\"]?([a-zA-Z0-9_-]+)[\'\"]?', prompt_lower)
        if func_match:
            return "lambda_invoke", {"function_name": func_match.group(1)}
        return "lambda_invoke", {"function_name": "my-function"}

    if "terraform plan" in prompt_lower:
        import re
        dir_match = re.search(r'plan (\/[a-zA-Z0-9_\-/]+)', prompt_lower)
        if dir_match:
            return "terraform_plan", {"directory": dir_match.group(1)}
        return "terraform_plan", {"directory": "./terraform"}

    return None, {}

# Sidebar controls
with st.sidebar:
    if st.button("🔄 Connect to MCP Server"):
        with st.spinner("Connecting and fetching tools..."):
            try:
                tools = asyncio.run(get_available_tools())
                if tools:
                    st.session_state.available_tools = tools
                    st.success(f"✅ Connected! Available tools: {len(tools)}")
                else:
                    st.error("❌ Failed to fetch tools. Is server.py running?")
            except Exception as e:
                st.error(f"❌ Connection failed: {str(e)}")

    if st.session_state.available_tools:
        st.info(f"✅ Ready to use {len(st.session_state.available_tools)} tools")
    else:
        st.warning("⚠️ Not connected. Click 'Connect to MCP Server' to start.")

    st.divider()
    st.subheader("Example Prompts")
    st.markdown("""
    - Show all orders
    - Create a new order for user 1 with product 'Monitor' quantity 2
    - Get user with id 2
    - List Bitbucket repos in workspace 'myteam'
    - Search Confluence for 'API design'
    - Invoke Lambda function 'processOrder'
    - Run terraform plan in /path/to/module
    """)

# Chat interface
for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

if prompt := st.chat_input("What would you like to do?"):
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    with st.chat_message("assistant"):
        if not st.session_state.available_tools:
            st.error("❌ Not connected to MCP server. Please click 'Connect to MCP Server' in the sidebar first.")
            response_text = "Not connected to MCP server."
        else:
            tool_name, tool_args = parse_prompt(prompt, st.session_state.available_tools)
            if tool_name is None:
                response_text = "Sorry, I couldn't understand that request. Please try one of the example prompts."
            else:
                try:
                    with st.spinner(f"🔄 Calling {tool_name}..."):
                        result = asyncio.run(call_tool(tool_name, tool_args))
                    response_text = f"**Tool:** `{tool_name}`\n\n```\n{result}\n```"
                except Exception as e:
                    response_text = f"❌ Error calling tool: {str(e)}\n\n**Debug Info:**\n- Tool: {tool_name}\n- Args: {tool_args}"

        st.markdown(response_text)
        st.session_state.messages.append({"role": "assistant", "content": response_text})