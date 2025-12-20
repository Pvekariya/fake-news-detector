from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from .api_routes import router as api_router

app = FastAPI(
    title="Fake News Detector Backend",
    version="1.0.0",
)

# Allow frontend (Vite/React)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register routes
app.include_router(api_router)