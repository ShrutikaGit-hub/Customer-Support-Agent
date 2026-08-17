from __future__ import annotations

import os
import re
from typing import Literal

from dotenv import load_dotenv
from flask import Flask, jsonify, render_template, request
from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.tools import tool
from langchain_openai import ChatOpenAI
from pydantic import BaseModel, Field

from mcp_client import call_mcp_tool

load_dotenv()
app = Flask(__name__)

@tool
def customer_lookup(order_id: str) -> str:
    """Call the local MCP CRM server to look up an order, for example ORD-1042."""
    return call_mcp_tool("customer_lookup", {"order_id": order_id})


@tool
def search_knowledge_base(query: str) -> str:
    """Call the local MCP policy server for approved support guidance."""
    return call_mcp_tool("search_knowledge_base", {"query": query})


class RouteDecision(BaseModel):
    """Structured output produced by the LangChain coordinator."""

    specialist: Literal["Order specialist", "Billing specialist", "Technical specialist"] = Field(
        description="The specialist best equipped to handle the customer's request."
    )
    tool_name: Literal["customer_lookup", "search_knowledge_base", "none"] = Field(
        description="The single tool needed before answering."
    )
    reason: str = Field(description="A brief explanation of the routing decision.")


ROUTER_PROMPT = ChatPromptTemplate.from_messages([
    ("system", """You are the coordinator for a customer-support desk. Route each request to exactly one specialist.
Order specialist: order tracking, delivery, shipments, and order IDs.
Billing specialist: refunds, payments, invoices, and charges.
Technical specialist: password resets, login, app or account issues.
Choose customer_lookup only when an order ID is present and an order lookup is necessary. Choose search_knowledge_base for policy/support answers."""),
    ("human", "{question}"),
])

ANSWER_PROMPT = ChatPromptTemplate.from_messages([
    ("system", """You are a helpful customer-support specialist. Answer only from the provided tool result.
Be concise, friendly, and never invent policy or order information. If the result says no match was found, explain the next best action."""),
    ("human", "Customer question: {question}\n\nTool result: {tool_result}"),
])


def local_route(question: str) -> RouteDecision:
    """Credential-free fallback so the project can be demonstrated locally."""
    text = question.lower()
    if any(word in text for word in ["order", "delivery", "shipping", "track", "arrive", "ord-"]):
        return RouteDecision(specialist="Order specialist", tool_name="customer_lookup" if "ord-" in text else "none", reason="Order or delivery request")
    if any(word in text for word in ["refund", "payment", "charge", "invoice", "bill"]):
        return RouteDecision(specialist="Billing specialist", tool_name="search_knowledge_base", reason="Billing or refund request")
    return RouteDecision(specialist="Technical specialist", tool_name="search_knowledge_base", reason="Technical or general support request")


def extract_order_id(question: str) -> str | None:
    match = re.search(r"\bORD-\d+\b", question.upper())
    return match.group(0) if match else None


def use_tool(decision: RouteDecision, question: str) -> tuple[str, list[dict[str, str]]]:
    if decision.tool_name == "customer_lookup":
        order_id = extract_order_id(question)
        if not order_id:
            return "Please provide your order number, for example ORD-1042.", [{"agent": "Order specialist", "action": "Requested an order number"}]
        result = customer_lookup.invoke({"order_id": order_id})
        return result, [{"agent": "MCP CRM tool", "action": f"Looked up {order_id}"}]
    if decision.tool_name == "search_knowledge_base":
        result = search_knowledge_base.invoke({"query": question})
        return result, [{"agent": "MCP knowledge-base tool", "action": "Searched support policies"}]
    return "Please provide an order number so I can check its status.", [{"agent": "Order specialist", "action": "Requested an order number"}]


def coordinate(question: str) -> dict:
    """LangChain coordinator + tools + answer chain. Falls back only when no API key is configured."""
    api_key = os.getenv("OPENAI_API_KEY")
    if api_key:
        llm = ChatOpenAI(model=os.getenv("OPENAI_MODEL", "gpt-4o-mini"), temperature=0, api_key=api_key)
        decision = (ROUTER_PROMPT | llm.with_structured_output(RouteDecision)).invoke({"question": question})
        engine = "LangChain + OpenAI + local MCP"
    else:
        decision = local_route(question)
        engine = "Local fallback + local MCP (add OPENAI_API_KEY for LangChain + OpenAI)"

    tool_result, tool_steps = use_tool(decision, question)
    if api_key:
        answer = (ANSWER_PROMPT | llm | StrOutputParser()).invoke({"question": question, "tool_result": tool_result})
    else:
        answer = tool_result

    steps = [
        {"agent": "LangChain coordinator", "action": f"Routed to {decision.specialist}: {decision.reason}"},
        *tool_steps,
        {"agent": decision.specialist, "action": "Prepared customer-facing response"},
    ]
    return {"answer": answer, "specialist": decision.specialist, "steps": steps, "engine": engine}


@app.get("/")
def index():
    return render_template("index.html")


@app.post("/api/ask")
def ask():
    question = (request.get_json(silent=True) or {}).get("question", "").strip()
    if not question:
        return jsonify({"error": "Please enter a customer question."}), 400
    return jsonify(coordinate(question))


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
