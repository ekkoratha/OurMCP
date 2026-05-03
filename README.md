# AmisMCP - Engineering Assistant with MCP

A comprehensive Model Context Protocol (MCP) application that integrates multiple services (Spring Boot, Bitbucket, Confluence, AWS Lambda, Terraform) and exposes them as callable tools through a Streamlit chat interface.

## Architecture Overview

This project consists of four main components working together:

```
┌─────────────────────────────────────────────────────────────────┐
│                     Streamlit Chat UI                           │
│              (streamlit_chat.py - Frontend)                     │
│                                                                 │
│  - Natural language interface for tool invocation               │
│  - Chat history management                                      │
│  - User-friendly error handling                                 │
└────────────────────────┬────────────────────────────────────────┘
                         │ (async HTTP calls)
                         ▼
┌─────────────────────────────────────────────────────────────────┐
│              MCP Client Library                                 │
│         (mcp_client.py - Protocol Handler)                      │
│                                                                 │
│  - Manages async connection to MCP server                       │
│  - Handles tool discovery and execution                         │
│  - Stdio-based communication                                    │
└────────────────────────┬────────────────────────────────────────┘
                         │ (stdio pipes)
                         ▼
┌─────────────────────────────────────────────────────────────────┐
│              MCP Server                                         │
│            (server.py - Tool Gateway)                           │
│                                                                 │
│  - 14 Tools covering 5 service domains:                         │
│    * Spring Boot Orders API (5 tools)                           │
│    * Bitbucket (2 tools)                                        │
│    * Confluence (2 tools)                                       │
│    * AWS Lambda (1 tool)                                        │
│    * Terraform (2 tools)                                        │
│    * Health/Status (2 tools)                                    │
└────────────────────────┬────────────────────────────────────────┘
                         │ (REST API calls)
         ┌───────────────┼───────────────┬──────────────┐
         ▼               ▼               ▼              ▼
    ┌─────────┐  ┌─────────────┐  ┌──────────┐  ┌───────────┐
    │ Spring  │  │ Bitbucket   │  │Confluence│  │   AWS     │
    │ Boot    │  │   Cloud     │  │  Cloud   │  │ Services  │
    │ Orders  │  │ Repositories│  │   Wiki   │  │(Lambda,CF)│
    └─────────┘  └─────────────┘  └──────────┘  └───────────┘
```

## Components

### 1. **Streamlit Chat UI** (`streamlit_chat.py`)
- **Purpose**: User-facing frontend for invoking tools via natural language
- **Features**:
  - Connect/disconnect from MCP server
  - Chat interface with message history
  - Natural language prompt parsing
  - Real-time tool execution feedback
  - Example prompts for each tool category
- **Technology**: Streamlit + asyncio

### 2. **MCP Client** (`mcp_client.py`)
- **Purpose**: Protocol handler that communicates with the MCP server
- **Features**:
  - Stdio-based communication with server process
  - Tool discovery (`list_tools()`)
  - Tool invocation (`call_tool()`)
  - Async context manager for clean connection lifecycle
- **Technology**: MCP SDK 1.9.3 + asyncio

### 3. **MCP Server** (`server.py`)
- **Purpose**: Central gateway that exposes all services as callable tools
- **14 Available Tools**:

| Category | Tools | Description |
|----------|-------|-------------|
| **Orders** | `get_all_orders` | Retrieve all orders from Spring Boot |
| | `get_order_by_id` | Fetch specific order by ID |
| | `create_order` | Create new order with userId, productName, quantity |
| | `update_order_status` | Update order status (PENDING, SHIPPED, DELIVERED) |
| | `delete_order` | Remove order by ID |
| **Users** | `get_all_users` | List all users from Spring Boot |
| | `get_user_by_id` | Get user details by ID |
| **Bitbucket** | `bitbucket_list_repos` | List repositories in a workspace |
| | `bitbucket_get_file_content` | Retrieve file content from repository |
| **Confluence** | `confluence_search_pages` | Search documentation by keyword |
| | `confluence_get_page` | Retrieve page content by ID |
| **Cloud** | `lambda_invoke` | Invoke AWS Lambda function |
| | `terraform_plan` | Run `terraform plan` in directory |
| | `terraform_apply` | Run `terraform apply` (auto-approve) |

### 4. **Spring Boot Backend** (`order_demo` - external)
- **Purpose**: Provides REST APIs for order and user management
- **Endpoints Used by server.py**:
  - `GET /api/orders` - All orders
  - `GET /api/orders/{id}` - Order by ID
  - `POST /api/orders` - Create order
  - `PUT /api/orders/{id}` - Update order
  - `DELETE /api/orders/{id}` - Delete order
  - `GET /api/users` - All users
  - `GET /api/users/{id}` - User by ID
- **Default URL**: `http://localhost:5000`

## Prerequisites & Setup

### System Requirements
- **Python**: 3.11 or higher
- **OS**: Windows (PowerShell or cmd.exe recommended)
- **Spring Boot Server**: order_demo application running on `http://localhost:5000`
- **Optional Services**:
  - Bitbucket Cloud account (for repository operations)
  - Confluence Cloud instance (for documentation search)
  - AWS account with Lambda/CloudFormation permissions
  - Terraform installation (for infrastructure management)

### Installation

**Install all required Python packages:**
```bash
pip install -r requirements.txt
```

**Core Dependencies:**
- `mcp>=1.9.3` - Model Context Protocol SDK
- `httpx>=0.24.0` - Async HTTP client
- `streamlit>=1.28.0` - UI framework
- `pydantic>=2.0` - Data validation
- `python-dotenv>=1.0.0` - Environment variable management
- `boto3>=1.26.0` - AWS SDK (for Lambda)
- `pyyaml>=6.0` - Config parsing

**Verify Installation:**
```bash
python -c "import mcp, httpx, streamlit, pydantic; print('✅ All packages installed')"
```

### Environment Configuration

Create a `.env` file in the project root for optional service credentials:

```env
# Spring Boot (required)
SPRING_BOOT_BASE_URL=http://localhost:5000

# Bitbucket (optional)
BITBUCKET_USERNAME=your-username
BITBUCKET_APP_PASSWORD=your-app-password

# Confluence (optional)
CONFLUENCE_BASE_URL=https://your-domain.atlassian.net
CONFLUENCE_USERNAME=your-email@example.com
CONFLUENCE_API_TOKEN=your-api-token

# AWS (optional)
AWS_REGION=us-east-1
AWS_ACCESS_KEY_ID=your-key-id
AWS_SECRET_ACCESS_KEY=your-secret-key
LAMBDA_FUNCTION_NAME=my-function

# Terraform (optional)
TERRAFORM_BIN=/usr/bin/terraform
```

## Quick Start: Step-by-Step Execution

**Execute these steps in order. Each step must complete successfully before moving to the next.**

### Step 1: Start Spring Boot Orders Server ⚙️
```bash
# Terminal 1: Navigate to order_demo directory
cd order_demo
mvn spring-boot:run
```

**Expected Output:**
```
[INFO] Started Application in X.XXX seconds
[INFO] Tomcat started on port(s): 5000 (http)
```

**Verify it's working:**
```bash
curl http://localhost:5000/api/orders
# Should return JSON array of orders
```

### Step 2: Start MCP Server 🔧
```bash
# Terminal 2: In project root (c:\jpm\AmisMCP)
python server.py
```

**Expected Output:**
```
[MCP Server] Initialized with 14 tools
[MCP Server] Listening on stdio
```

The server is now ready to accept connections. It will stay running in the background.

### Step 3: Test MCP Client (Optional Verification) ✅
```bash
# Terminal 3: In project root
python mcp_client.py list_tools
```

**Expected Output:**
```json
[
  {
    "name": "get_all_orders",
    "description": "Retrieve all orders from Spring Boot app",
    ...
  },
  ...
  (14 total tools)
]
```

**Test a tool call:**
```bash
python mcp_client.py get_all_orders
# Should return JSON array of orders from Spring Boot
```

### Step 4: Start Streamlit Chat UI 💬
```bash
# Terminal 4: In project root
streamlit run streamlit_chat.py
```

**Expected Output:**
```
You can now view your Streamlit app in your browser.

  Local URL: http://localhost:8501
  Network URL: http://192.168.x.x:8501
```

**Access the UI:**
- Open browser to: `http://localhost:8501`
- Click **"🔄 Connect to MCP Server"** button in sidebar
- You should see: `✅ Connected! Available tools: 14`

### Step 5: Use the Chat Interface 🤖

Try example prompts:
```
"Show all orders"
→ Calls: get_all_orders

"Get user with id 2"
→ Calls: get_user_by_id with user_id=2

"Create a new order for user 1 with product 'Monitor' quantity 2"
→ Calls: create_order with userId=1, productName="Monitor", quantity=2

"List Bitbucket repos in workspace 'myteam'"
→ Calls: bitbucket_list_repos with workspace="myteam"

"Search Confluence for 'API design'"
→ Calls: confluence_search_pages with query="API design"

"Invoke Lambda function 'processOrder'"
→ Calls: lambda_invoke with function_name="processOrder"

"Run terraform plan in /path/to/terraform"
→ Calls: terraform_plan with directory="/path/to/terraform"
```

---

## How It All Works Together

### Data Flow: From User Input to Tool Execution

```
User Input
    ↓
[Streamlit UI] 
    ↓
Natural Language Parsing (parse_prompt function)
    ↓
Tool Name + Arguments Extracted
    ↓
[MCP Client] Creates fresh connection
    ↓
[MCP Server] (via stdio) 
    ↓
Service Calls (REST, Bitbucket, Confluence, AWS, Terraform)
    ↓
Results returned through call stack
    ↓
[Streamlit UI] Displays formatted response
```

### Key Design Decisions

1. **Fresh Connection per Tool Call**
   - Eliminates Streamlit session state serialization issues
   - Clean async context for each invocation
   - Avoids event loop conflicts on Windows
   
2. **Natural Language Parsing**
   - `parse_prompt()` in `streamlit_chat.py` intelligently maps user input to tools
   - Uses regex patterns to extract parameters (e.g., "id 5" → `{"order_id": 5}`)
   - Falls back to sensible defaults when parameters are ambiguous

3. **Stdio-Based Communication**
   - Server runs as subprocess spawned by client
   - Bidirectional pipes for tool discovery and execution
   - Language-agnostic protocol (JSON-RPC 2.0)

4. **Service Integration**
   - `server.py` is the single gateway for all external services
   - Centralizes authentication (via environment variables)
   - Simplifies error handling and logging

## Natural Language Prompt Parsing

The `parse_prompt()` function in `streamlit_chat.py` automatically maps natural language to tools:

| User Input | Tool Mapped | Arguments |
|------------|-----------|-----------|
| "show orders" | `get_all_orders` | `{}` |
| "get order id 5" | `get_order_by_id` | `{"order_id": 5}` |
| "user 3" | `get_user_by_id` | `{"user_id": 3}` |
| "create order user 1 product Laptop quantity 2" | `create_order` | `{"userId": 1, "productName": "Laptop", "quantity": 2}` |
| "update order 5 status SHIPPED" | `update_order_status` | `{"order_id": 5, "status": "SHIPPED"}` |
| "bitbucket repos workspace engineering" | `bitbucket_list_repos` | `{"workspace": "engineering"}` |
| "confluence search API" | `confluence_search_pages` | `{"query": "API"}` |
| "invoke lambda processPayment" | `lambda_invoke` | `{"function_name": "processPayment"}` |
| "terraform plan /ops/prod" | `terraform_plan` | `{"directory": "/ops/prod"}` |

**Extending the Parser:**
Add new intent detection by modifying the `parse_prompt()` function:

```python
def parse_prompt(prompt: str, available_tools: list) -> tuple:
    prompt_lower = prompt.lower()
    
    # Your new intent
    if "your keywords" in prompt_lower:
        return "tool_name", {"arg1": extracted_value}
    
    # ... rest of function
```

## File Structure & Responsibilities

```
c:\jpm\AmisMCP\
│
├─── Core MCP Implementation
│    ├── server.py                 # MCP server (the gateway)
│    │   ├── Defines 14 tools
│    │   ├── Handles Spring Boot, Bitbucket, Confluence, AWS, Terraform
│    │   ├── Environment-based authentication
│    │   └── Async HTTP client management
│    │
│    ├── mcp_client.py             # MCP client library
│    │   ├── MCPClient class (async context manager)
│    │   ├── __aenter__: Initialize connection
│    │   ├── call_tool(): Execute tool
│    │   ├── list_tools(): Discover available tools
│    │   └── __aexit__: Clean shutdown
│    │
│    └── config.yaml              # Service endpoint definitions (if using config-based approach)
│
├─── Streamlit Frontend
│    └── streamlit_chat.py         # Chat UI application
│        ├── Sidebar: Connect/Disconnect buttons
│        ├── Chat interface: Message history
│        ├── parse_prompt(): Natural language → tool mapping
│        ├── call_tool(): Fresh connection per invocation
│        └── get_available_tools(): Discovery
│
├─── Testing & Development
│    ├── mock_backend.py           # Mock REST API server (for testing without order_demo)
│    ├── client.py                 # Legacy CLI client (for testing mcp_client.py)
│    ├── chat_app.py               # Legacy chat app
│    └── streamlit_mock_chat.py    # Legacy mock chat
│
├─── Configuration
│    ├── .env                      # Environment variables (create this)
│    ├── requirements.txt          # All dependencies
│    ├── requirements-dev.txt      # Dev dependencies
│    ├── requirements-server.txt   # Server only
│    └── requirements-client.txt   # Client only
│
└─── Documentation
     └── README.md                 # This file
```

## Troubleshooting Common Issues

### Issue: "❌ Not connected to MCP server"
**Symptoms:** Click "Connect" button, but stays disconnected or shows error

**Diagnosis:**
1. Verify server.py is running: `python server.py` in Terminal 2
2. Verify Spring Boot app is running on port 5000: `curl http://localhost:5000/api/orders`
3. Check `.env` file has `SPRING_BOOT_BASE_URL=http://localhost:5000`

**Solution:**
```bash
# Terminal 2 (if not already running)
python server.py

# Terminal 3 (test the connection)
python mcp_client.py list_tools
```

### Issue: Tool call returns "Error calling tool"
**Symptoms:** Connected successfully, but tool calls fail with cryptic error

**Diagnosis:**
1. Test the tool directly: `python mcp_client.py get_all_orders`
2. Check that Spring Boot API is responding: `curl http://localhost:5000/api/orders`
3. Look for error messages in server.py Terminal

**Solution:**
- Ensure all 4 components are running in correct order:
  1. Spring Boot (order_demo)
  2. MCP Server (server.py)
  3. Streamlit App (streamlit_chat.py)

### Issue: "ValueError: Event loop is running" or "RuntimeError: Attempted to exit cancel scope"
**Symptoms:** Async errors when calling tools

**Root Cause:** Streamlit reruns the script on each interaction, corrupting the event loop

**Solution:** Already implemented in the new design!
- Fresh connection per tool call (avoids persistent state issues)
- Proper cleanup with `await client.__aexit__(None, None, None)`
- Windows event loop policy set: `asyncio.WindowsProactorEventLoopPolicy()`

### Issue: Streamlit says "Streamlit is running in headless mode"
**Symptoms:** Browser doesn't open automatically

**Solution:**
```bash
streamlit run streamlit_chat.py
# Manually open: http://localhost:8501
```

### Issue: "Connection refused" for external services (Bitbucket, Confluence, AWS)
**Symptoms:** Orders/users work, but external tools fail

**Solution:**
- These are optional features
- Add credentials to `.env`:
  ```env
  BITBUCKET_USERNAME=your-username
  BITBUCKET_APP_PASSWORD=your-app-password
  CONFLUENCE_BASE_URL=https://your-instance.atlassian.net
  CONFLUENCE_USERNAME=your-email@example.com
  CONFLUENCE_API_TOKEN=your-api-token
  AWS_ACCESS_KEY_ID=your-key
  AWS_SECRET_ACCESS_KEY=your-secret
  ```

## Testing the Full Stack

### Minimal Test (Orders Only)
```bash
# Terminal 1: Spring Boot
cd order_demo && mvn spring-boot:run

# Terminal 2: MCP Server
python server.py

# Terminal 3: Test via client
python mcp_client.py get_all_orders

# Terminal 4: Streamlit UI
streamlit run streamlit_chat.py
```

### Extended Test (With All Services)
1. Complete minimal test above
2. Add Bitbucket credentials to `.env`
3. Add Confluence credentials to `.env`
4. Add AWS credentials to `.env` (or use AWS CLI profile)
5. Ensure Terraform is installed: `terraform version`
6. Test external tools in chat UI

## Performance Notes

- **Tool Discovery**: ~100-200ms (lists 14 tools)
- **Order Management**: ~50-100ms (Spring Boot is local)
- **External Services**: 300-2000ms (depends on network)
- **Terraform Operations**: 1-30 seconds (depends on infrastructure size)

## Security Considerations

1. **Credentials**: Use `.env` file (not version controlled)
2. **Lambda Invocations**: Requires AWS IAM permissions
3. **Terraform Apply**: Auto-approves changes; use with caution
4. **Bitbucket/Confluence**: Requires app passwords/tokens, not user passwords

## Next Steps

1. **Customize Prompt Parser**: Edit `parse_prompt()` for your use cases
2. **Add New Tools**: Modify `server.py` to expose more services
3. **Deploy to Production**: Use environment-specific `.env` files
4. **Integrate with LLM**: Replace regex parsing with Claude/GPT for natural language

**PowerShell:**
```powershell
python client.py get_order_item --arguments '{\"orderId\": 1, \"itemId\": 5}'
```

**cmd.exe:**
```cmd
python client.py get_order_item --arguments "{\"orderId\": 1, \"itemId\": 5}"
```

## MCP Protocol Details

This implementation uses the **Model Context Protocol (MCP)** standard, which provides:

- **Standardized Tool Interface:** Tools are exposed with names, descriptions, and typed parameters
- **Request/Response Model:** Client sends requests, server responds with structured results
- **JSON-RPC 2.0 Messaging:** Standard message format over stdio transport
- **Error Handling:** Structured error responses with error codes and messages

## Limitations

1. **Path Parameters Only:** Currently supports `{parameter}` style path parameters in URLs
2. **No Query Parameters:** Query strings must be encoded in the URL template
3. **No Headers:** HTTP headers are not configurable via config.yaml
4. **Timeout:** Default request timeout is determined by httpx defaults
5. **Single Connection:** Each client invocation starts a new server subprocess

## Future Enhancements

- Support for query parameters
- Custom HTTP headers configuration
- Connection pooling/persistent connections
- Request timeout configuration
- Authentication/authorization support
- Response filtering and transformation

## License

MIT

## Support

For issues or questions, refer to the MCP documentation:
- https://modelcontextprotocol.io/
- https://github.com/modelcontextprotocol/python-sdk
