"""Aplicación development aislada; no forma parte de D098."""
from pathlib import Path
from fastapi import FastAPI
from .dialogue_development_sessions import DevelopmentDialogueSessionService
from .routes.dialogue_development import router


def create_development_app(*, cohort_path: Path, session_root: Path, enabled: bool = False) -> FastAPI:
    app=FastAPI(title="Atlas DialogueVPR Development Station",version="1.0")
    app.state.dialogue_development_service=DevelopmentDialogueSessionService(cohort_path=cohort_path,session_root=session_root,enabled=enabled)
    app.include_router(router)
    return app
