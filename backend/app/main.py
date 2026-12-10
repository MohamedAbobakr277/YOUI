from anthropic import APIConnectionError as AnthropicConnectionError, APIError as AnthropicAPIError
from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from google.genai.errors import APIError
from langchain_google_genai.chat_models import ChatGoogleGenerativeAIError
from pymongo.errors import ConnectionFailure
from app.review.assets import DIRECTORY, SCRIPTS
from app.repositories.builds import BuildError
from app.review.browser_check import BrowserUnavailable
from app.api.routes.builds import router as builds_router
from app.api.routes.chat import router as chat_router
from app.api.routes.conversations import router as conversations_router
from app.api.routes.specs import router as specs_router
from app.api.routes.auth import router as auth_router

api = FastAPI(title="YouI API", description="YouI UI/UX Discovery Agent API")

api.include_router(auth_router)
api.include_router(chat_router)
api.include_router(conversations_router)
api.include_router(specs_router)
api.include_router(builds_router)


@api.get("/preview-assets/{name}", include_in_schema=False)
def preview_asset(name: str):
    if name not in SCRIPTS:
        raise HTTPException(404)
    asset = DIRECTORY / name
    if not asset.is_file():
        raise HTTPException(503, "Install preview assets with python -m app.review.assets.")
    return FileResponse(asset, media_type="application/javascript", headers={"Cache-Control": "public, max-age=3600"})


@api.exception_handler(BuildError)
async def build_error(request: Request, exc: BuildError):
    return JSONResponse(status_code=exc.status, content={"detail": exc.detail})


@api.exception_handler(BrowserUnavailable)
async def browser_unavailable(request: Request, exc: BrowserUnavailable):
    return JSONResponse(status_code=503, content={"detail": "Browser review is unavailable."})


@api.exception_handler(AnthropicAPIError)
async def anthropic_error(request: Request, exc: AnthropicAPIError):
    status = getattr(exc, "status_code", None)
    api_message = getattr(exc, "api_message", None)
    if status == 400:
        detail = api_message or "Claude rejected the request (HTTP 400)."
        return JSONResponse(status_code=402 if "credit" in detail.lower() else 502, content={"detail": detail})
    if status == 429:
        return JSONResponse(status_code=503, content={"detail": "Claude's request limit was reached. Check the project's API quota."})
    if status in (401, 403, 404):
        return JSONResponse(
            status_code=502,
            content={"detail": f"Claude rejected the configured model request (HTTP {status}). Check model and API key access."},
        )
    if status in (500, 503, 529):
        return JSONResponse(status_code=503, content={"detail": f"Claude is temporarily unavailable (HTTP {status})."})
    if isinstance(exc, AnthropicConnectionError):
        return JSONResponse(status_code=503, content={"detail": "Could not reach Claude API. Check network connectivity."})
    return JSONResponse(
        status_code=502,
        content={"detail": api_message or "The configured Claude model request failed. Check the backend log."},
    )


@api.exception_handler(APIError)
@api.exception_handler(ChatGoogleGenerativeAIError)
async def gemini_error(request: Request, exc: Exception):
    status = getattr(exc, "code", None) or getattr(exc.__cause__, "code", None)
    if status == 429:
        message = "Gemini's request limit was reached. Check the project's model quota."
    elif status in (401, 403, 404):
        message = f"Gemini rejected the configured model request (HTTP {status}). Check model and key access."
    elif status == 503:
        message = "Gemini is temporarily unavailable (HTTP 503)."
    else:
        message = "The configured Gemini model request failed. Check the backend log."
    return JSONResponse(status_code=503 if status in (429, 503) else 502, content={"detail": message})


@api.exception_handler(ConnectionFailure)
async def database_unavailable(request: Request, exc: ConnectionFailure):
    return JSONResponse(status_code=503, content={"detail": "YOUI lost its connection to MongoDB."})


# Keep CORS outside FastAPI's server-error handler so the browser can read 500 responses.
app = CORSMiddleware(
    api,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
