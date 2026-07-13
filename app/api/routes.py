from fastapi import APIRouter

from app.schemas import CustomerRequest
from mcp_server.tools import get_customer_profile, get_open_issues


router = APIRouter()


@router.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@router.post("/customers/profile")
def customer_profile(request: CustomerRequest) -> dict:
    return get_customer_profile(request.customer_name)


@router.post("/customers/issues")
def customer_issues(request: CustomerRequest) -> dict:
    return get_open_issues(request.customer_name)