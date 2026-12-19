from datetime import datetime
from pathlib import Path

from fastapi import APIRouter, Depends, Request, UploadFile
from fastapi.responses import HTMLResponse, RedirectResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import require_role
from app.etl import UPLOAD_DIR, run_etl
from app.models.etl_run import EtlRun
from app.models.users import Users
from app.templates import templates

router = APIRouter()


@router.get("/etl", response_class=HTMLResponse)
def etl_page(
    request: Request,
    db: Session = Depends(get_db),
    user: Users = Depends(require_role("admin")),
    msg: str | None = None,
    error: str | None = None,
):
    runs = db.scalars(select(EtlRun).order_by(EtlRun.id.desc()).limit(20)).all()
    return templates.TemplateResponse(
        request=request,
        name="etl.html",
        context={"runs": runs, "msg": msg, "error": error, "user": user},
    )


@router.post("/etl/upload")
def upload_csv(
    file: UploadFile,
    db: Session = Depends(get_db),
    user: Users = Depends(require_role("admin")),
):
    if not file.filename or not file.filename.lower().endswith(".csv"):
    
        return RedirectResponse("/etl?error=notcsv", status_code=302)

    payload = file.file.read()
    
    if len(payload) > 2 * 1024 * 1024:
        return RedirectResponse("/etl?error=big", status_code=302)

    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    safe_name = f"{datetime.now().strftime('%Y%m%d-%H%M%S')}_{Path(file.filename).name}"
    file_path = UPLOAD_DIR / safe_name
    file_path.write_bytes(payload)

    run = run_etl(db, file_path, user.id)
    
    if run.status == "failed":
    
        return RedirectResponse("/etl?error=parse", status_code=302)
    
    return RedirectResponse("/etl?msg=uploaded", status_code=302)
    