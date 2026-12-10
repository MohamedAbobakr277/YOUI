from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from app.repositories.builds import BuildError
from app.review.browser_check import BrowserUnavailable
from app.api.routes.builds import router as builds_router
from app.api.routes.chat import router as chat_router
from app.api.routes.conversations import router as conversations_router
from app.api.routes.specs import router as specs_router
from app.api.routes.auth import router as auth_router

app = FastAPI(title="YouI API", description="YouI UI/UX Discovery Agent API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router)
app.include_router(chat_router)
app.include_router(conversations_router)
app.include_router(specs_router)
app.include_router(builds_router)


@app.exception_handler(BuildError)
async def build_error(request: Request, exc: BuildError):
    return JSONResponse(status_code=exc.status, content={"detail": exc.detail})


@app.exception_handler(BrowserUnavailable)
async def browser_unavailable(request: Request, exc: BrowserUnavailable):
    return JSONResponse(status_code=503, content={"detail": "Browser review is unavailable."})
