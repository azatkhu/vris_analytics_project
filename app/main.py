from pathlib import Path
from fastapi import FastAPI, Request, HTTPException
from fastapi.responses import RedirectResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles

from app.routes.algorithms import router as algorithms_router
from app.routes.auth import router as auth_router
from app.routes.tables import router as table_router
from app.routes.customers import router as customers_router 
from app.routes.etl import router as etl_runs_router   
from app.seed import init_db
from app.templates import templates


FOLDER_APP_DIR = Path(__file__).resolve().parent

app = FastAPI()

init_db()

app.mount("/static", StaticFiles(directory=FOLDER_APP_DIR / "static"), name = "static")
app.include_router(auth_router)
app.include_router(table_router)
app.include_router(algorithms_router)
app.include_router(customers_router)
app.include_router(etl_runs_router)

@app.exception_handler(401)
def not_logged_in(request: Request, exc: HTTPException):
    response = RedirectResponse("/login", status_code=302)
    response.delete_cookie("session_id")

    return response

@app.exception_handler(403)
def forbidden(request: Request, exc: HTTPException):
    return templates.TemplateResponse(
        request = request,
        name = "403.html",
        context = {"needed_role": exc.detail.get("needed_role")},
        status_code=403,
    )
    