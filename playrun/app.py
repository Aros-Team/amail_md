"""
FastAPI playground for amail-md.

The playground is a separate, optional application: the library core never
imports ``fastapi``. It exists to exercise amail-md with a real HTTP request, so
it is installed through the ``playrun`` optional-dependency extra rather than as
part of the base package.

HTTP contract:

- ``GET /health`` returns ``{"status": "ok"}`` with status ``200``.
- ``POST /render`` accepts ``{"markdown": "..."}`` and returns
  ``{"html": "...", "text": "...", "meta": {...}, "warnings": [...]}`` built
  from the library result. ``html`` is always present.
- Empty or whitespace-only ``markdown`` is a client error and returns ``400``.
- A missing or non-string ``markdown`` field fails request validation with
  ``422``, which is FastAPI's schema error for the declared payload.
- Cross-origin browser requests are allowed for the origins listed in
  ``PLAYRUN_ALLOWED_ORIGINS`` (comma-separated), defaulting to the local Vite
  development origins.
"""

import os
from typing import Any

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

import amail_md

DEFAULT_ALLOWED_ORIGINS = (
    "http://localhost:5173",
    "http://127.0.0.1:5173",
)

ALLOWED_ORIGINS_ENV = "PLAYRUN_ALLOWED_ORIGINS"


def allowed_origins_from_env(raw: str | None = None) -> list[str]:
    """
    Resolve the CORS allowlist from the environment or an explicit value.

    Args:
        raw: Comma-separated origins. When ``None``, ``PLAYRUN_ALLOWED_ORIGINS``
            is read from the process environment.

    Returns:
        The trimmed, non-empty origins. A missing or blank value yields the
        local Vite development defaults.

    """
    if raw is None:
        raw = os.environ.get(ALLOWED_ORIGINS_ENV)

    if raw is None or not raw.strip():
        return list(DEFAULT_ALLOWED_ORIGINS)

    return [origin.strip() for origin in raw.split(",") if origin.strip()]


class RenderRequest(BaseModel):
    """Payload accepted by the render endpoint."""

    markdown: str


class RenderResponse(BaseModel):
    """Rendered email returned by the render endpoint."""

    html: str
    text: str = ""
    meta: dict[str, Any] = Field(default_factory=dict)
    warnings: list[dict[str, Any]] = Field(default_factory=list)


def _warning_to_dict(warning: object) -> dict[str, Any]:
    """Convert a library warning object into a JSON-serializable mapping."""
    if isinstance(warning, dict):
        return dict(warning)

    attributes = getattr(warning, "__dict__", None)
    if isinstance(attributes, dict):
        return {str(key): value for key, value in attributes.items()}

    return {"message": str(warning)}


def create_app(allowed_origins: list[str] | None = None) -> FastAPI:
    """
    Build the FastAPI application with CORS configured for the playground.

    Args:
        allowed_origins: Origins permitted to call the API. When ``None``, the
            list is resolved from ``PLAYRUN_ALLOWED_ORIGINS``.

    Returns:
        A configured :class:`fastapi.FastAPI` instance.

    """
    application = FastAPI(
        title="amail-md playrun",
        description="Render Markdown documents to email-safe HTML.",
        version="0.1.0",
    )
    application.add_middleware(
        CORSMiddleware,
        allow_origins=(
            allowed_origins
            if allowed_origins is not None
            else allowed_origins_from_env()
        ),
        allow_methods=["GET", "POST", "OPTIONS"],
        allow_headers=["Content-Type"],
    )

    @application.get("/health")
    def health() -> dict[str, str]:
        """Report that the playground is running."""
        return {"status": "ok"}

    @application.post("/render")
    def render(request: RenderRequest) -> RenderResponse:
        """
        Render one Markdown document to email-safe HTML.

        Args:
            request: Markdown source to convert.

        Returns:
            The rendered HTML, plain text, resolved theme and lint warnings.

        Raises:
            HTTPException: With status ``400`` when ``markdown`` is empty or
                whitespace-only. A missing or non-string ``markdown`` field is
                rejected earlier by request validation with status ``422``.

        """
        if not request.markdown.strip():
            raise HTTPException(status_code=400, detail="markdown must not be empty")

        result = amail_md.markdown_to_email(request.markdown)
        return RenderResponse(
            html=result["html"],
            text=result["text"],
            meta=result["meta"],
            warnings=[_warning_to_dict(warning) for warning in result["warnings"]],
        )

    return application


app = create_app()
