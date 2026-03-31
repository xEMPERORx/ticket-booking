from typing import Annotated

from fastapi import APIRouter, Depends, Query, Response
from fastapi.responses import RedirectResponse

from app.core.dependency_factory import get_google_oauth_service
from app.schema.user import GoogleAuthUrlResponse, GoogleOAuthCallbackResponse
from app.services.auth.google_oauth import GoogleOAuthService


router = APIRouter(tags=["Google OAuth"])


@router.get("/login-url", response_model=GoogleAuthUrlResponse)
async def google_login_url(
    google_service: Annotated[GoogleOAuthService, Depends(get_google_oauth_service)],
):
    """Returns the Google OAuth authorization URL and state for testing."""
    payload = google_service.get_authorization_url()
    return GoogleAuthUrlResponse(**payload)


@router.get("/login")
async def google_login_redirect(
    google_service: Annotated[GoogleOAuthService, Depends(get_google_oauth_service)],
):
    """Redirects the browser directly to Google OAuth consent page."""
    payload = google_service.get_authorization_url()
    return RedirectResponse(url=payload["authorization_url"], status_code=302)


@router.get("/callback", response_model=GoogleOAuthCallbackResponse)
async def google_callback(
    response: Response,
    google_service: Annotated[GoogleOAuthService, Depends(get_google_oauth_service)],
    code: str = Query(..., description="Authorization code returned by Google"),
    state: str = Query(..., description="State returned by Google"),
):
    """Exchanges Google code for profile and logs-in or creates local user."""
    return await google_service.handle_callback(code=code, state=state, response=response)
