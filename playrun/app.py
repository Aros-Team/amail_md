"""
FastAPI playground for amail-md.

The playground is a separate, optional application: the library core never
imports ``fastapi``. It exists to exercise amail-md with a real HTTP request, so
it is installed through the ``playrun`` optional-dependency extra rather than as
part of the base package.

HTTP contract:

- ``GET /health`` returns ``{"status": "ok"}`` with status ``200``.
- ``POST /render`` accepts ``{"markdown": "..."}`` and returns
  ``{"html": "..."}`` with the rendered email HTML.
- Empty or whitespace-only ``markdown`` is a client error and returns ``400``.
- A missing or non-string ``markdown`` field fails request validation with
  ``422``, which is FastAPI's schema error for the declared payload.
"""

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

import amail_md

app = FastAPI(
    title="amail-md playrun",
    description="Render Markdown documents to email-safe HTML.",
    version="0.1.0",
)


class RenderRequest(BaseModel):
    """Payload accepted by the render endpoint."""

    markdown: str


class RenderResponse(BaseModel):
    """Rendered email returned by the render endpoint."""

    html: str


@app.get("/health")
def health() -> dict[str, str]:
    """Report that the playground is running."""
    return {"status": "ok"}


@app.post("/render")
def render(request: RenderRequest) -> RenderResponse:
    """
    Render one Markdown document to email-safe HTML.

    Args:
        request: Markdown source to convert.

    Returns:
        The rendered HTML wrapped in a response payload.

    Raises:
        HTTPException: With status ``400`` when ``markdown`` is empty or
            whitespace-only. A missing or non-string ``markdown`` field is
            rejected earlier by request validation with status ``422``.

    """
    if not request.markdown.strip():
        raise HTTPException(status_code=400, detail="markdown must not be empty")

    result = amail_md.markdown_to_email(request.markdown)
    return RenderResponse(html=result["html"])
