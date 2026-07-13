"""FastAPI app entry. Imports the factory and runs uvicorn only if executed directly."""

from app.presentation import app, create_app  # noqa: F401

if __name__ == "__main__":  # pragma: no cover
    import uvicorn

    from app.settings import get_settings

    s = get_settings()
    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, proxy_headers=True, log_level=s.log_level.lower())
