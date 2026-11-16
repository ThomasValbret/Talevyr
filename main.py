import os
from contextlib import asynccontextmanager
from pathlib import Path
from fastapi import FastAPI, Request
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, RedirectResponse
from fastapi.middleware.cors import CORSMiddleware
from api.routes import router as compile_router
from api.collaboration import router as collab_router
from api.runner import router as runner_router
from api.artifacts import router as artifacts_router
from core.artifact_registry import bootstrap_builtin_manifests
from branch_demo.router import router as play_router
from branch_demo.provider_settings import router as provider_settings_router
from branch_demo.engine import get_game_session as get_play_game_session
from core.runtime_security import configured_allowed_origins
import db


SERVER_PROFILE = str(os.environ.get('TALEVYR_SERVER_PROFILE') or 'rpg').strip().lower()
if SERVER_PROFILE not in {'rpg', 'workbench'}:
    raise RuntimeError('TALEVYR_SERVER_PROFILE must be either "rpg" or "workbench".')


@asynccontextmanager
async def lifespan(app: FastAPI):
    bootstrap_builtin_manifests()
    yield


app = FastAPI(
    title="Graphwrite-RPG",
    description="Local-first AI-assisted tabletop RPG runtime; legacy graph authoring remains an optional secondary workbench.",
    version="0.2.97",
    lifespan=lifespan,
)
app.state.server_profile = SERVER_PROFILE

app.add_middleware(
    CORSMiddleware,
    allow_origins=sorted(configured_allowed_origins()),
    allow_origin_regex=r"https?://(?:localhost|127\.0\.0\.1|\[::1\])(?::\d+)?",
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get('/healthz', include_in_schema=False)
def health_check():
    from contextlib import closing
    from db.database import get_db
    with closing(get_db()) as connection:
        connection.execute('SELECT 1 FROM projects LIMIT 1').fetchone()
    return {'status': 'ok', 'release': 'lot13'}

from branch_demo.regie_routes import router as regie_router
from branch_demo.regie import CaptureMiddleware
app.add_middleware(CaptureMiddleware)

@app.get('/ai-costs', include_in_schema=False)
def ai_costs_page():
    return FileResponse(Path(__file__).parent / 'branch_demo_static' / 'ai-costs.html')

@app.get('/regie', include_in_schema=False)
def regie_page():
    return FileResponse(Path(__file__).parent / 'branch_demo_static' / 'regie.html')

if SERVER_PROFILE == 'rpg':
    app.include_router(regie_router)
    app.include_router(play_router)
    app.include_router(provider_settings_router)
else:
    app.include_router(compile_router)
    app.include_router(collab_router)
    app.include_router(runner_router)
    app.include_router(artifacts_router)

STATIC_DIR = Path(__file__).parent / "static"
BRANCH_STATIC_DIR = Path(__file__).parent / "branch_demo_static"

if SERVER_PROFILE == 'workbench' and STATIC_DIR.exists() and (STATIC_DIR / "assets").exists():
    app.mount("/assets", StaticFiles(directory=str(STATIC_DIR / "assets")), name="assets")

if SERVER_PROFILE == 'rpg' and BRANCH_STATIC_DIR.exists():
    play_assets_dir = BRANCH_STATIC_DIR / "play-assets"
    if play_assets_dir.exists():
        app.mount("/play-assets", StaticFiles(directory=str(play_assets_dir)), name="play-assets")

    @app.get("/play")
    async def serve_play_mode(request: Request):
        session_id = str(request.query_params.get('session') or '').strip()
        if session_id:
            try:
                bundle = get_play_game_session(session_id)
            except Exception:
                bundle = None
            lobby = (bundle or {}).get('lobby') if isinstance((bundle or {}).get('lobby'), dict) else {}
            state = (bundle or {}).get('state') if isinstance((bundle or {}).get('state'), dict) else {}
            # An unknown or unavailable session must not be treated as an
            # already-started table.  Keep the setup shell visible so the host
            # receives an understandable recovery path instead of a redirect to
            # an empty player table.
            if bundle is not None and request.query_params.get('host') != '1' and str(lobby.get('phase') or ((state.get('lobby') or {}).get('phase') if isinstance(state.get('lobby'), dict) else '') or '') == 'in_play':
                return RedirectResponse(url=f"/table?session={session_id}", status_code=307)
        play_file = BRANCH_STATIC_DIR / "play.html"
        if play_file.exists():
            return FileResponse(play_file)
        return {"detail": "play shell unavailable"}

    @app.get("/character-studio")
    async def serve_character_studio():
        page = BRANCH_STATIC_DIR / "character-studio.html"
        if page.exists():
            return FileResponse(page)
        return FileResponse(BRANCH_STATIC_DIR / "play.html")

    @app.get("/world-studio")
    async def serve_world_studio():
        page = BRANCH_STATIC_DIR / "world-studio.html"
        if page.exists():
            return FileResponse(page)
        return FileResponse(BRANCH_STATIC_DIR / "play.html")

    @app.get("/campaign-studio")
    async def serve_campaign_studio():
        page = BRANCH_STATIC_DIR / "campaign-studio.html"
        if page.exists():
            return FileResponse(page)
        return FileResponse(BRANCH_STATIC_DIR / "play.html")

    @app.get('/memory-studio')
    async def serve_memory_studio():
        page = BRANCH_STATIC_DIR / 'memory-studio.html'
        if page.exists():
            return FileResponse(page)
        return FileResponse(BRANCH_STATIC_DIR / 'play.html')


    @app.get('/generation-guide')
    async def serve_generation_guide():
        page = BRANCH_STATIC_DIR / 'generation-guide.html'
        if page.exists():
            return FileResponse(page)
        return FileResponse(BRANCH_STATIC_DIR / 'play.html')


    @app.get('/table')
    async def serve_player_table():
        page = BRANCH_STATIC_DIR / 'table.html'
        if page.exists():
            return FileResponse(page)
        return FileResponse(BRANCH_STATIC_DIR / 'play.html')

    @app.get('/player')
    async def serve_player_client():
        page = BRANCH_STATIC_DIR / 'table.html'
        if page.exists():
            return FileResponse(page)
        return FileResponse(BRANCH_STATIC_DIR / 'play.html')

if SERVER_PROFILE == 'workbench' and STATIC_DIR.exists() and (STATIC_DIR / "index.html").exists():
    @app.get("/{full_path:path}")
    async def serve_spa(full_path: str):
        file_path = STATIC_DIR / full_path
        if file_path.is_file():
            return FileResponse(file_path)
        return FileResponse(STATIC_DIR / "index.html")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host=os.environ.get("LANGSUITE_HOST", "127.0.0.1"),
        port=int(os.environ.get("LANGSUITE_PORT", "8000")),
        reload=os.environ.get("LANGSUITE_RELOAD", "").strip().lower() in {"1", "true", "yes", "on"},
    )
