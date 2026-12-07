from fastapi import APIRouter, Depends, FastAPI

from src.core.config import Settings, get_settings
from src.core.logging import configure_logging
from src.core.web import configure_cors, register_docs
from src.modules.auth.presentation.dependencies import get_current_user
from src.modules.auth.presentation.router import router as auth_router
from src.modules.health.presentation.router import router as health_router
from src.modules.users.presentation.router import router as users_router
from src.shared.exceptions.handlers import register_exception_handlers


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or get_settings()
    configure_logging(settings.DEBUG)
    # No FastAPI debug mode: it would send tracebacks to the client.
    app = FastAPI(
        title=settings.APP_NAME, docs_url=None, redoc_url=None, openapi_url=None
    )
    configure_cors(app, settings)
    register_exception_handlers(app)
    register_docs(app, settings)
    app.include_router(health_router)
    app.include_router(auth_router)

    # Business routers go here: authentication is required by default.
    protected = APIRouter(dependencies=[Depends(get_current_user)])
    protected.include_router(users_router)
    app.include_router(protected)
    return app


app = create_app()
