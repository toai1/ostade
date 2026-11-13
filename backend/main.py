import sys
import os
import asyncio

# ensure stdout/stderr are flushed immediately
sys.stdout.reconfigure(line_buffering=True)
sys.stderr.reconfigure(line_buffering=True)

try:
    # Patch: ensure IS_DESKTOP env is cleanly parseable before pydantic sees it
    raw = os.environ.get("IS_DESKTOP", "")
    if raw.strip().lower() in ("true", "1", "yes", "on"):
        os.environ["IS_DESKTOP"] = "true"
    elif raw.strip().lower() in ("false", "0", "no", "off"):
        os.environ["IS_DESKTOP"] = "false"

    from fastapi import FastAPI
    from fastapi.middleware.cors import CORSMiddleware
    from fastapi.staticfiles import StaticFiles
    from contextlib import asynccontextmanager

    from app.core.config import settings
    from app.core.database import init_db, engine
    from app.agent.engine import warm_llm
    from app.api import auth, users, files, conversions, scanner, ocr, enhancement, pdf_editor, billing
    from app.api import feed, lawyers, library, messages, schedule, agent
    from app.api import matters, clients, invoices, signatures, firms, reviews, search, verification, payments
    from app.api import admin as admin_api
    from app.core.security import AuthRateLimitMiddleware, SecurityHeadersMiddleware
except Exception as e:
    print(f"FATAL IMPORT ERROR: {e}", flush=True)
    import traceback
    traceback.print_exc(file=sys.stdout)
    sys.stdout.flush()
    sys.exit(1)


@asynccontextmanager
async def lifespan(app: FastAPI):
    try:
        await init_db()
    except Exception as e:
        print(f"Database init skipped: {e}")
    os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
    os.makedirs(settings.PROCESSED_DIR, exist_ok=True)
    # Prompt warming is opt-in: by default the local model is only loaded when
    # Ostade is opened, and burning CPU on three system prompts at every launch
    # made the machine unusable for other work.
    warm_task = None
    warm_flag = (
        os.environ.get("OSTADE_WARM_LLM")
        or os.environ.get("MIZAN_WARM_LLM")
        or ""
    ).strip().lower()
    if warm_flag in ("1", "true", "yes", "on"):
        warm_task = asyncio.create_task(warm_llm(wait_seconds=60))
    yield
    if warm_task is not None:
        warm_task.cancel()
        try:
            await warm_task
        except asyncio.CancelledError:
            pass
        except Exception:
            pass
    try:
        await engine.dispose()
    except Exception as e:
        print(f"Engine dispose skipped: {e}")


app = FastAPI(
    title="Ostade",
    description="The private network for lawyers, with a local FileManager",
    version="1.1.0",
    lifespan=lifespan
)

# Cross-origin access is only needed when the UI is served from a different
# origin than the API. The desktop app and the static export are same-origin, so
# this list stays empty there and a wildcard is never exposed.
_allowed_origins = settings.cors_origins()
if _allowed_origins:
    app.add_middleware(
        CORSMiddleware,
        allow_origins=_allowed_origins,
        allow_credentials=False,  # sessions travel as Bearer tokens, not cookies
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=["Authorization", "Content-Type"],
        expose_headers=["Content-Disposition"],
        max_age=600,
    )

# Added in this order so the security headers wrap every response, including
# the rate limiter's 429s.
app.add_middleware(AuthRateLimitMiddleware)
app.add_middleware(SecurityHeadersMiddleware)

app.include_router(auth.router, prefix="/api/auth", tags=["Auth"])
app.include_router(users.router, prefix="/api/users", tags=["Users"])
app.include_router(files.router, prefix="/api/files", tags=["Files"])
app.include_router(conversions.router, prefix="/api/conversions", tags=["Conversions"])
app.include_router(scanner.router, prefix="/api/scanner", tags=["Scanner"])
app.include_router(ocr.router, prefix="/api/ocr", tags=["OCR"])
app.include_router(enhancement.router, prefix="/api/enhancement", tags=["Enhancement"])
app.include_router(pdf_editor.router, prefix="/api/pdf-editor", tags=["PDF Editor"])
app.include_router(billing.router, prefix="/api/billing", tags=["Billing"])
app.include_router(feed.router, prefix="/api/feed", tags=["Feed"])
app.include_router(lawyers.router, prefix="/api/lawyers", tags=["Lawyers"])
app.include_router(library.router, prefix="/api/library", tags=["FileManager"])
app.include_router(messages.router, prefix="/api/messages", tags=["Messages"])
app.include_router(schedule.router, prefix="/api/schedule", tags=["Schedule"])
app.include_router(agent.router, prefix="/api/agent", tags=["Ostade"])
app.include_router(matters.router, prefix="/api/matters", tags=["Matters"])
app.include_router(clients.router, prefix="/api/clients", tags=["Clients"])
app.include_router(invoices.router, prefix="/api/invoices", tags=["Invoices"])
app.include_router(signatures.router, prefix="/api/signatures", tags=["Signatures"])
app.include_router(firms.router, prefix="/api/firms", tags=["Firms"])
app.include_router(reviews.router, prefix="/api/reviews", tags=["Reviews"])
app.include_router(search.router, prefix="/api/search", tags=["Search"])
app.include_router(verification.router, prefix="/api/verification", tags=["Verification"])
app.include_router(payments.router, prefix="/api/payments", tags=["Payments"])
app.include_router(admin_api.router, prefix="/api/admin", tags=["Administration"])


@app.get("/api/meta")
async def platform_meta():
    from app.api.feed import CATEGORIES
    return {
        "name": "Ostade",
        "tagline": "The operating system for legal practice",
        "categories": CATEGORIES,
        "file_manager": "Ostade FileManager",
        "modules": [
            "matters", "clients", "intake", "portal", "invoices", "signatures",
            "firms", "reviews", "search", "verification", "audit",
        ],
    }


@app.get("/health")
async def health_check():
    return {"status": "healthy", "desktop": settings.IS_DESKTOP}


@app.get("/api/desktop/info")
async def desktop_info():
    return {
        "is_desktop": settings.IS_DESKTOP,
        "version": settings.VERSION,
        "frontend_dir": settings.FRONTEND_DIR if settings.FRONTEND_DIR else None,
    }


frontend_dir = settings.FRONTEND_DIR
if frontend_dir and os.path.isdir(frontend_dir):
    app.mount("/", StaticFiles(directory=frontend_dir, html=True), name="frontend")

if __name__ == "__main__":
    import uvicorn
    port = int(os.environ.get("PORT", "9876"))
    host = settings.BIND_HOST or "127.0.0.1"
    print(
        f"Ostade API listening on http://{host}:{port} "
        f"(environment={settings.ENVIRONMENT}, desktop={settings.IS_DESKTOP})",
        flush=True,
    )
    uvicorn.run(
        app,
        host=host,
        port=port,
        log_level="info",
        proxy_headers=settings.TRUST_PROXY_HEADERS,
    )
