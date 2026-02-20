"""FastAPI server for RootMapper."""

from __future__ import annotations

from fastapi import FastAPI

from rootmapper import __version__
from rootmapper.api.routes import router


def create_app() -> FastAPI:
    application = FastAPI(
        title="RootMapper API",
        version=__version__,
        description="Extract causal chains from support tickets.",
    )
    application.include_router(router)
    return application


app = create_app()
