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
from app.api.v1.endpoints import webhooks, auth, students, universities, recommendations, financial, reports, roadmaps, settings as settings_endpoint, ai


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Initialize database tables on startup
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
        # Ensure new AI pillar persistence columns exist on existing SQLite tables
        def _migrate_columns(sync_conn):
            try:
                from sqlalchemy import text
                cols = {row[1] for row in sync_conn.execute(text("PRAGMA table_info(counsellor_assessments)")).fetchall()}
                for col_name, col_type in [
                    ("university_matches_analysis", "JSON"),
                    ("financial_analysis", "JSON"),
                    ("roadmap_analysis", "JSON"),
                    ("ai_model", "VARCHAR(100)"),
                ]:
                    if col_name not in cols:
                        sync_conn.execute(text(f"ALTER TABLE counsellor_assessments ADD COLUMN {col_name} {col_type}"))
                st_cols = {row[1] for row in sync_conn.execute(text("PRAGMA table_info(students)")).fetchall()}
                for col_name, col_type in [
                    ("marital_status", "VARCHAR(30)"),
                    ("passport_status", "VARCHAR(30)"),
                    ("passport_validity", "VARCHAR(40)"),
                    ("passport_expiry", "DATE"),
                ]:
                    if col_name not in st_cols:
                        sync_conn.execute(text(f"ALTER TABLE students ADD COLUMN {col_name} {col_type}"))
                fin_cols = {row[1] for row in sync_conn.execute(text("PRAGMA table_info(student_financials)")).fetchall()}
                for col_name, col_type in [
                    ("loan_plan_details", "JSON"),
                    ("is_orphan_applicant", "BOOLEAN DEFAULT 0"),
                    ("student_co_applicant_status", "VARCHAR(40) DEFAULT 'PARENTS_AVAILABLE'"),
                    ("is_currently_salaried", "BOOLEAN DEFAULT 0"),
                    ("monthly_salary_inr", "FLOAT DEFAULT 0.0"),
                ]:
                    if col_name not in fin_cols:
                        sync_conn.execute(text(f"ALTER TABLE student_financials ADD COLUMN {col_name} {col_type}"))
                acad_cols = {row[1] for row in sync_conn.execute(text("PRAGMA table_info(student_academics)")).fetchall()}
                for col_name, col_type in [
                    ("core_cs_backlogs", "INTEGER DEFAULT 0"),
                    ("last_2yr_pct", "REAL"),
                    ("academic_status", "VARCHAR(20)"),
                ]:
                    if col_name not in acad_cols:
                        sync_conn.execute(text(f"ALTER TABLE student_academics ADD COLUMN {col_name} {col_type}"))

                course_cols = {row[1] for row in sync_conn.execute(text("PRAGMA table_info(courses)")).fetchall()}
                for col_name, col_type in [
                    ("program_id", "VARCHAR(120)"),
                    ("min_10th_pct", "FLOAT"),
                    ("min_12th_pct", "FLOAT"),
                    ("min_pg_pct", "FLOAT"),
                    ("min_duolingo_overall", "INTEGER"),
                    ("accepts_det", "BOOLEAN DEFAULT 0"),
                    ("is_moi_waiver", "BOOLEAN DEFAULT 0"),
                    ("accepts_any_background", "BOOLEAN DEFAULT 0"),
                    ("is_pathway_program", "BOOLEAN DEFAULT 0"),
                    ("tuition_tbd", "BOOLEAN DEFAULT 0"),
                    ("intake_status", "VARCHAR(20) DEFAULT 'OPEN'"),
                    ("application_fee_amount", "FLOAT DEFAULT 0.0"),
                    ("application_fee_currency", "VARCHAR(10)"),
                    ("app_fee_waiver_available", "BOOLEAN DEFAULT 0"),
                    ("updated_at", "DATETIME"),
                    ("row_hash", "VARCHAR(64)"),
                    ("needs_ai_remediation", "BOOLEAN DEFAULT 0"),
                    ("spring_tuition_fee", "FLOAT"),
                    ("verification_status", "TEXT NOT NULL DEFAULT 'NEEDS_MANUAL_REVIEW'"),
                    ("is_conversion", "INTEGER NOT NULL DEFAULT 0"),
                    ("awarding_body_type", "TEXT DEFAULT 'DEGREE_GRANTING'"),
                    ("subfield_tags", "TEXT"),
                    ("admission_pathways_json", "TEXT"),
                    ("max_cleared_backlogs", "INTEGER"),
                    ("core_cs_backlog_cap", "INTEGER"),
                    ("min_last_2yr_pct", "REAL"),
                    ("min_ug_gpa_4", "REAL"),
                    ("gre_policy", "TEXT DEFAULT 'UNKNOWN'"),
                    ("gre_quant_min", "INTEGER"),
                    ("gre_verbal_min", "INTEGER"),
                    ("gre_awa_min", "REAL"),
                    ("fee_academic_year", "TEXT"),
                    ("fee_basis", "TEXT"),
                    ("priority_deadline", "DATE"),
                    ("final_deadline", "DATE"),
                    ("fee_lock_deadline", "DATE"),
                    ("delivery_mode", "TEXT DEFAULT 'ON_CAMPUS'"),
                    ("visa_eligible", "INTEGER DEFAULT 1"),
                    ("required_prereqs_json", "TEXT"),
                    ("gre_admitted_q_avg", "INTEGER"),
                    ("gre_advisory_note", "TEXT"),
                    ("selectivity_band", "TEXT"),
                ]:
                    if col_name not in course_cols:
                        sync_conn.execute(text(f"ALTER TABLE courses ADD COLUMN {col_name} {col_type}"))
                from app.services.visa_floors import seed_country_visa_floors_sync
                seed_country_visa_floors_sync(sync_conn)
                from app.services.export_qa_gate import ensure_export_audit_tables_sync
                ensure_export_audit_tables_sync(sync_conn)
                from app.services.dynamic_rules import init_percentile_tables_sync
                init_percentile_tables_sync(sync_conn)
                if "courses_staging" in insp.get_table_names():
                    stg_cols = {c["name"] for c in insp.get_columns("courses_staging")}
                    for col_name, col_type in [
                        ("spring_tuition_fee", "FLOAT"),
                        ("fee_academic_year", "VARCHAR(20)"),
                        ("fee_basis", "VARCHAR(30)"),
                        ("includes_fees", "BOOLEAN"),
                        ("quote_snippet", "TEXT"),
                        ("checked_at", "DATETIME"),
                        ("review_status", "VARCHAR(30)"),
                    ]:
                        if col_name not in stg_cols:
                            sync_conn.execute(text(f"ALTER TABLE courses_staging ADD COLUMN {col_name} {col_type}"))
                if "universities" in insp.get_table_names():
                    uni_cols = {c["name"] for c in insp.get_columns("universities")}
                    for col_name, col_type in [
                        ("annual_accommodation_local", "FLOAT"),
                        ("accommodation_currency", "VARCHAR(10)"),
                        ("accommodation_source_url", "VARCHAR(500)"),
                        ("accommodation_verified_at", "DATETIME"),
                    ]:
                        if col_name not in uni_cols:
                            sync_conn.execute(text(f"ALTER TABLE universities ADD COLUMN {col_name} {col_type}"))
            except Exception as mig_err:
                print(f"Column migration warning: {mig_err}")
        await conn.run_sync(_migrate_columns)
    
    # Auto-bootstrap catalog, staff, and initial demo profiles
    async with AsyncSessionLocal() as session:
        try:
            await CatalogService.auto_bootstrap_initial_data(session)
        except Exception as e:
            print(f"Warning during auto-bootstrap: {e}")
        try:
            from app.services.db_integrity import run_startup_catalog_integrity_cleanup
            cleanup_stats = await run_startup_catalog_integrity_cleanup(session)
            print(f"[DB_INTEGRITY] {cleanup_stats}", flush=True)
        except Exception as ce:
            print(f"Warning during DB integrity cleanup: {ce}")

    # Optional background watcher for portal-data-2026-12-11 live CSV syncing
    watcher_task = None
    if os.environ.get("PORTAL_DATA_WATCH") == "1":
        import asyncio
        async def _watch_portal_data():
            from app.services.portal_ingestion_service import PortalIngestionService
            while True:
                try:
                    target = PortalIngestionService.DEFAULT_PORTAL_DIR
                    if os.path.exists(target):
                        sig = PortalIngestionService.compute_folder_signature(target)
                        if sig != PortalIngestionService._last_signature:
                            async with AsyncSessionLocal() as watch_db:
                                res = await PortalIngestionService.ingest_portal_folder(watch_db, target)
                                print(f"[PORTAL_WATCHER] Synced: {res}", flush=True)
                except Exception as w_err:
                    print(f"[PORTAL_WATCHER] Warning: {w_err}", flush=True)
                await asyncio.sleep(30)
        watcher_task = asyncio.create_task(_watch_portal_data())

    yield
    if watcher_task:
        watcher_task.cancel()
    # Cleanup on shutdown
    await engine.dispose()


app = FastAPI(
    title=settings.PROJECT_NAME,
    version="1.0.0",
    description="Right Fit AI Assistant for Learn Overseas — Enterprise Decision Support System",
    lifespan=lifespan
)

# CORS Middleware (set CORS_ALLOW_ORIGINS comma-separated in production to restrict origins)
_cors_env = (os.environ.get("CORS_ALLOW_ORIGINS") or "").strip()
_cors_origins = [o.strip() for o in _cors_env.split(",") if o.strip()] if _cors_env else ["*"]
app.add_middleware(
    CORSMiddleware,
    allow_origins=_cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["X-Total-Count", "X-Unique-Count"],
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
app.include_router(ai.router, prefix=f"{settings.API_V1_STR}/ai", tags=["AI Engine (Phi-4 Linux Server)"])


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
        studio_path = os.path.join(frontend_dir, "studio.html")
        index_path = studio_path if os.path.exists(studio_path) else os.path.join(frontend_dir, "index.html")
        return FileResponse(
            index_path,
            headers={
                "Cache-Control": "no-cache, no-store, must-revalidate",
                "Pragma": "no-cache",
                "Expires": "0"
            }
        )
