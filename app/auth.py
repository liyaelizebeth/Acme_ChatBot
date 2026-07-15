from typing import Any
from collections.abc import Callable
from typing import Any
import httpx
from fastapi import Depends, HTTPException, status
from fastapi.security import (
    HTTPAuthorizationCredentials,
    HTTPBearer,
)
from jose import JWTError, jwt

from app.config import get_settings

APP_ROLES = {
    "sales_user",
    "support_user",
    "admin",
}

settings = get_settings()

bearer_scheme = HTTPBearer(
    auto_error=False,
)


async def get_signing_key(
    token: str,
) -> dict[str, Any]:
    try:
        header = jwt.get_unverified_header(token)
        key_id = header.get("kid")

        if not key_id:
            raise ValueError(
                "Token does not contain a key ID"
            )

        async with httpx.AsyncClient(
            timeout=10
        ) as client:
            response = await client.get(
                settings.keycloak_jwks_url
            )
            response.raise_for_status()

        jwks = response.json()

        for key in jwks.get("keys", []):
            if key.get("kid") == key_id:
                return key

    except (
        httpx.HTTPError,
        JWTError,
        ValueError,
    ) as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Unable to validate access token",
            headers={
                "WWW-Authenticate": "Bearer"
            },
        ) from exc

    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Token signing key was not found",
        headers={
            "WWW-Authenticate": "Bearer"
        },
    )


async def get_current_user(
    credentials: (
        HTTPAuthorizationCredentials | None
    ) = Depends(bearer_scheme),
) -> dict[str, Any]:
    if credentials is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing bearer token",
            headers={
                "WWW-Authenticate": "Bearer"
            },
        )

    token = credentials.credentials
    signing_key = await get_signing_key(token)

    try:
        payload = jwt.decode(
            token,
            signing_key,
            algorithms=["RS256"],
            issuer=settings.keycloak_issuer,
            options={
                "verify_aud": False,
            },
        )

    except JWTError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired access token",
            headers={
                "WWW-Authenticate": "Bearer"
            },
        ) from exc

    authorised_party = payload.get("azp")

    if (
        authorised_party
        != settings.keycloak_client_id
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=(
                "Token was issued for another client"
            ),
        )

    username = payload.get(
        "preferred_username"
    )

    if not username:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=(
                "Token does not contain a username"
            ),
        )

    return payload

def get_user_roles(
    payload: dict[str, Any],
) -> set[str]:
    realm_access = payload.get(
        "realm_access",
        {},
    )

    token_roles = realm_access.get(
        "roles",
        [],
    )

    if not isinstance(token_roles, list):
        return set()

    return {
        str(role)
        for role in token_roles
        if role in APP_ROLES
    }

def require_roles(
    *allowed_roles: str,
) -> Callable[..., Any]:
    allowed = set(allowed_roles)

    async def role_checker(
        current_user: dict[str, Any] = Depends(
            get_current_user
        ),
    ) -> dict[str, Any]:
        user_roles = get_user_roles(
            current_user
        )

        if not user_roles.intersection(allowed):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail={
                    "message": (
                        "You do not have permission "
                        "to perform this operation."
                    ),
                    "required_roles": sorted(allowed),
                    "user_roles": sorted(user_roles),
                },
            )

        # Add normalized application roles so routes
        # do not need to parse the JWT again.
        return {
            **current_user,
            "app_roles": sorted(user_roles),
        }

    return role_checker