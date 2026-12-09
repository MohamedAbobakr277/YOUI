from fastapi import FastAPI
from app.api.routes.chat import router as chat_router
from app.api.routes.specs import router as specs_router

app = FastAPI(title="YouI API", description="YouI UI/UX Discovery Agent API")
app.include_router(chat_router)
app.include_router(specs_router)
