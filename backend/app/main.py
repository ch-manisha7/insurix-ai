
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.database import init_db
from app.api.routes import router


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    print("Insurix AI backend started successfully.")
    yield
    print("Insurix AI backend shutting down.")


app = FastAPI(
    title="Insurix AI",
    description=(
        "Agentic AI-powered Insurance Implementation "
        "and Configuration Copilot"
    ),
    version="1.0.0",
    lifespan=lifespan,
)


origins = [
    origin.strip()
    for origin in settings.cors_origins.split(",")
    if origin.strip()
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Register API routes
app.include_router(router)


@app.get("/")
def root():
    return {
        "message": "Welcome to Insurix AI",
        "status": "running",
        "version": "1.0.0",
    }


@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "application": "Insurix AI",
    }
