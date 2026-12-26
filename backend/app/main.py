
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from mcp.server.transport_security import TransportSecuritySettings

from app.api.chat import router as chat_router
from app.api.restaurants import router as restaurants_router
from app.api.auth import router as auth_router
from app.api.cart import router as cart_router
from app.api.orders import router as orders_router
from app.mcp.server import mcp


# Configure MCP transport security.
mcp_app = mcp.streamable_http_app(
    transport_security=TransportSecuritySettings(
        enable_dns_rebinding_protection=True,
        allowed_hosts=[
            "twiggy-genie-api-ddr9.onrender.com",
            "localhost:8000",
            "127.0.0.1:8000",
        ],
        allowed_origins=[
            "http://localhost:5173",
            "http://127.0.0.1:5173",
            "https://twiggy-genie-frontend-hc3t.onrender.com",
        ],
    )
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    async with mcp_app.router.lifespan_context(mcp_app):
        yield


app = FastAPI(
    title="Twiggy Genie API",
    description="AI-powered food ordering platform with MCP integration",
    version="1.0.0",
    lifespan=lifespan,
)


app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "https://twiggy-genie-frontend-hc3t.onrender.com",
    ],
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type"],
)


@app.get("/")
def home():
    return {
        "message": "Welcome to Twiggy Genie!",
        "status": "running",
    }


@app.get("/health")
def health():
    return {"status": "healthy"}


app.include_router(restaurants_router)
app.include_router(auth_router)
app.include_router(cart_router)
app.include_router(orders_router)
app.include_router(chat_router)


# Mount authenticated MCP Streamable HTTP endpoint.
app.mount("/", mcp_app, name="twiggy-mcp")
