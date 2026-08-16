# AgentDesk — Multi-Agent Customer Support

AgentDesk is an agentic AI customer-support prototype built with Flask, LangChain, OpenAI, and the Model Context Protocol (MCP). It receives a customer question, routes it to the appropriate support specialist, securely retrieves data through local MCP tools, and returns a grounded answer with a transparent decision trace.

## Features

- Routes customer requests to Order, Billing, or Technical Support specialists.
- Uses LangChain prompts, structured output, tools, and response chains.
- Implements a complete local MCP architecture: host, client, and server.
- Calls a local CRM tool for order tracking and a knowledge-base tool for policy questions.
- Shows the specialist, tool usage, and decision trace in a responsive web interface.
- Includes practical guardrails such as tool allow-listing, input validation, data minimisation, and human escalation.

## Architecture

```text
Customer browser
       |
       v
Flask + LangChain host (app.py)
       |
       | MCP client over local stdio
       v
FastMCP server (mcp_server.py)
       |
       +--> customer_lookup tool (CRM data)
       |
       +--> search_knowledge_base tool (support policies)
```

## How the workflow works

1. The user submits a support question in the web interface.
2. The LangChain coordinator classifies the request and selects a specialist.
3. The host selects an approved tool wrapper.
4. The wrapper calls the MCP client.
5. The MCP client opens a local stdio session to the FastMCP server.
6. The MCP server validates the request and returns trusted CRM or policy data.
7. The LangChain answer chain creates a customer-friendly response grounded in that tool result.
8. The frontend displays the answer and the decision trace.

## Technology stack

| Technology | Purpose |
|---|---|
| Python | Backend language |
| Flask | Web server and REST API |
| LangChain | Prompts, structured routing, tools, and response chain |
| OpenAI via `langchain-openai` | Optional LLM-powered routing and answer generation |
| MCP Python SDK | Local MCP client/server communication |
| FastMCP | MCP server implementation |
| HTML, CSS, JavaScript | Responsive frontend |

## Project structure

```text
customer-support-agent/
├── app.py                 # Flask + LangChain MCP host
├── mcp_client.py          # Local MCP client and tool allow-list
├── mcp_server.py          # FastMCP server and protected business tools
├── requirements.txt       # Python dependencies
├── .env.example           # Environment-variable template
├── templates/
│   └── index.html         # Frontend markup
└── static/
    ├── app.js             # API calls and dynamic UI updates
    └── style.css          # Responsive styling
```

## Installation and running locally

```powershell
cd "C:\Users\Shrutika Asalkar\Documents\Codex\2026-08-05\customer-support-agent"
python -m pip install -r requirements.txt
python app.py
```

Open `http://127.0.0.1:5000` in a browser.

The MCP server starts automatically when the application calls an MCP tool. You do not need to run it separately.

## Enable LangChain + OpenAI mode

Without credentials, the project uses a local fallback for request routing while still calling the real local MCP server.

To enable LLM-powered routing and response generation:

```powershell
Copy-Item .env.example .env
```

Then set your OpenAI API key in `.env`:

```env
OPENAI_API_KEY=your_api_key_here
OPENAI_MODEL=gpt-4o-mini
```

Never commit `.env` or expose API keys in source code.

## Example questions

- `Where is my order ORD-1042?`
- `I want a refund for my order.`
- `My package arrived damaged.`
- `I cannot reset my password.`

## Safety and guardrails

- **Tool allow-list:** the client permits only `customer_lookup` and `search_knowledge_base`.
- **Order ID validation:** the server accepts only IDs in the `ORD-1234` format.
- **Input bounds:** knowledge-base queries are limited to 500 characters.
- **Data minimisation:** customer names are not returned by the CRM tool.
- **Grounded responses:** the LangChain prompt instructs the model to answer from the tool result only.
- **Escalation:** unknown policy questions return a human-support escalation message.

## Future improvements

- Connect the MCP tools to a real CRM, ticketing system, and vector database.
- Add authentication, rate limiting, audit logs, and role-based access control.
- Add conversation memory and human-agent handoff.
- Deploy the MCP server with Streamable HTTP for production use.
