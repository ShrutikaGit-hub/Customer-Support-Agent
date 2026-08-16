"""Local MCP server exposing only approved support-data tools over stdio."""

import re

from mcp.server.fastmcp import FastMCP

mcp = FastMCP("AgentDesk Support Tools")

# This data intentionally lives in the MCP server, not in the Flask host.
ORDERS = {
    "ORD-1042": {"status": "Shipped", "item": "Wireless Headphones", "eta": "Tomorrow", "customer": "Aarav Patel"},
    "ORD-2981": {"status": "Processing", "item": "Smart Watch", "eta": "Friday", "customer": "Maya Singh"},
}
KNOWLEDGE_BASE = {
    "refund": "Refunds are available within 30 days of delivery. Once approved, banks usually take 5–7 business days to post the amount.",
    "password": "Use the ‘Forgot password’ link on the sign-in page. The reset email expires after 30 minutes.",
    "shipping": "Standard delivery takes 3–5 business days. Express delivery takes 1–2 business days.",
    "damaged": "We’re sorry your item arrived damaged. Please share a photo and your order number so we can arrange a replacement or refund.",
}


@mcp.tool()
def customer_lookup(order_id: str) -> str:
    """Look up one customer order by a valid ID such as ORD-1042."""
    normalized_id = order_id.upper().strip()
    if not re.fullmatch(r"ORD-\d+", normalized_id):
        return "Invalid order ID. Use the format ORD-1042."
    order = ORDERS.get(normalized_id)
    if not order:
        return f"No order was found for {normalized_id}."
    # Do not return the customer's name: this is a basic data-minimisation guardrail.
    return f"Order {normalized_id}: status={order['status']}; item={order['item']}; estimated arrival={order['eta']}."


@mcp.tool()
def search_knowledge_base(query: str) -> str:
    """Search approved company policies for refunds, passwords, shipping, or damaged items."""
    sanitized_query = query.lower().strip()[:500]  # Bound untrusted input length.
    matches = [text for keyword, text in KNOWLEDGE_BASE.items() if keyword in sanitized_query]
    return matches[0] if matches else "No exact policy match was found. Escalate this request to a human support agent."


if __name__ == "__main__":
    mcp.run(transport="stdio")
