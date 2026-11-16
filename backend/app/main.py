from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
import os

from app.core.config import settings
from app.core.database import engine, Base, AsyncSessionLocal
from app.services.catalog_service import CatalogService
# Import all models to ensure metadata registration
import app.models  # noqa: F401
from app.api.v1.endpoints import webhooks, auth, students, universities, recommendations, financial, reports, roadmaps, settings as settings_endpoint


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Initialize database tables on startup
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    
    # Auto-bootstrap catalog, staff, and initial demo profiles
    async with AsyncSessionLocal() as session:
        try:
            await CatalogService.auto_bootstrap_initial_data(session)
        except Exception as e:
            print(f"Warning during auto-bootstrap: {e}")

    yield
    # Cleanup on shutdown
    await engine.dispose()


app = FastAPI(
    title=settings.PROJECT_NAME,
    version="1.0.0",
    description="Right Fit AI Assistant for Learn Overseas — Enterprise Decision Support System",
    lifespan=lifespan
)

# CORS Middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Production configure to settings.BACKEND_CORS_ORIGINS
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount API Routers
app.include_router(auth.router, prefix=f"{settings.API_V1_STR}/auth", tags=["Authentication & Staff RBAC"])
app.include_router(webhooks.router, prefix=f"{settings.API_V1_STR}/webhooks", tags=["CRM Webhooks"])
app.include_router(students.router, prefix=f"{settings.API_V1_STR}/students", tags=["Student Profiles"])
app.include_router(universities.router, prefix=f"{settings.API_V1_STR}/universities", tags=["University Intelligence"])
app.include_router(recommendations.router, prefix=f"{settings.API_V1_STR}/recommendations", tags=["Recommendation Engine"])
app.include_router(financial.router, prefix=f"{settings.API_V1_STR}/financial", tags=["Financial & Country Intelligence"])
app.include_router(reports.router, prefix=f"{settings.API_V1_STR}/reports", tags=["Counsellor Assessment & Reporting"])
app.include_router(roadmaps.router, prefix=f"{settings.API_V1_STR}/roadmaps", tags=["Execution Roadmaps & PDF Export"])
app.include_router(settings_endpoint.router, prefix=f"{settings.API_V1_STR}/settings", tags=["Enterprise Settings & Rules"])


@app.get("/health", tags=["Health & Diagnostics"])
async def health_check():
    return {
        "status": "healthy",
        "service": settings.PROJECT_NAME,
        "version": "1.0.0",
        "environment": "production-ready"
    }

# Mount Frontend static files
frontend_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../frontend/public"))
if os.path.exists(frontend_dir):
    app.mount("/static", StaticFiles(directory=frontend_dir), name="static")

    @app.get("/", include_in_schema=False)
    async def serve_frontend():
        index_path = os.path.join(frontend_dir, "index.html")
        return FileResponse(index_path)
