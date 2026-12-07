"""HTTP concerns of the application: CORS and API documentation."""

import secrets

from fastapi import Depends, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.openapi.docs import get_swagger_ui_html
from fastapi.responses import HTMLResponse
from fastapi.security import HTTPBasic, HTTPBasicCredentials

from src.core.config import Settings


def configure_cors(app: FastAPI, settings: Settings) -> None:
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.allowed_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )


def register_docs(app: FastAPI, settings: Settings) -> None:
    """Serve ``/docs``: behind a password when one is set, never open in production."""
    protected = bool(settings.DOCS_USERNAME and settings.DOCS_PASSWORD)
    if settings.ENVIRONMENT == "production" and not protected:
        return
    basic = HTTPBasic()

    def check_credentials(given: HTTPBasicCredentials = Depends(basic)) -> None:
        valid_user = secrets.compare_digest(
            given.username.encode(), settings.DOCS_USERNAME.encode()
        )
        valid_password = secrets.compare_digest(
            given.password.encode(), settings.DOCS_PASSWORD.encode()
        )
        if not (valid_user and valid_password):
            raise HTTPException(401, headers={"WWW-Authenticate": "Basic"})

    guards = [Depends(check_credentials)] if protected else []

    @app.get("/openapi.json", include_in_schema=False, dependencies=guards)
    async def openapi_schema() -> dict[str, object]:
        return app.openapi()

    @app.get("/docs", include_in_schema=False, dependencies=guards)
    async def swagger() -> HTMLResponse:
        return get_swagger_ui_html(openapi_url="/openapi.json", title=app.title)
