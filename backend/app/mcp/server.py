from mcp.server.mcpserver import MCPServer
from mcp.server.auth.settings import AuthSettings

from app.mcp.auth import JWTTokenVerifier

from app.mcp.tools import (
    register_restaurant_tools,
    register_cart_tools,
    register_order_tools,
)

MCP_AUTH = AuthSettings(
    issuer_url="http://localhost:8000",
    resource_server_url="http://localhost:8000/mcp",
    validate_token_resource=False,
    required_scopes=["orders:read", "orders:write"],
    scopes_supported=["orders:read", "orders:write"],
)

mcp = MCPServer(
    name="Twiggy Genie",
    version="1.0.0",
    instructions=(
        "Twiggy Genie is a food-ordering assistant. "
        "Use the available tools to search restaurants, inspect menus, "
        "manage carts, preview orders, place confirmed orders, "
        "track orders, and cancel eligible orders. "
        "Never place an order without a valid preview confirmation."
    ),
    token_verifier=JWTTokenVerifier(),
    auth=MCP_AUTH,
)

register_restaurant_tools(mcp)
register_cart_tools(mcp)
register_order_tools(mcp)