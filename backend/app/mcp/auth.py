
from mcp.server.auth.provider import AccessToken, TokenVerifier

from app.services.auth_service import decode_access_token


class JWTTokenVerifier(TokenVerifier):
    """Verify Twiggy Genie JWT access tokens for MCP requests."""

    async def verify_token(self, token: str) -> AccessToken | None:
        try:
            payload = decode_access_token(token)

            user_id = payload.get("sub")
            if not user_id:
                return None

            return AccessToken(
                token=token,
                client_id="twiggy-genie-client",
                scopes=["orders:read", "orders:write"],
                subject=str(user_id),
                claims={
                    "user_id": str(user_id),
                },
            )

        except Exception:
            return None
