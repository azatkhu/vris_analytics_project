from fastapi import Request, APIRouter 
from fastapi.params import Form, Depends
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.auth import check_credentials, login_user, logout_user, hash_password
from app.database import get_db
from app.models.users import Users
from app.templates import templates


router = APIRouter()

@router.get("/login", response_class=HTMLResponse)
def st_login(request: Request, error: str = None):

    return templates.TemplateResponse(
        request = request,
        name = "login.html",
        context = {"error": error},
    )

@router.post("/api/login")
def login(
    request: Request, 
    username: str = Form(), 
    password: str = Form(), 
    db: Session = Depends(get_db),
):

    user = check_credentials(db, username, password)
    if user is None:
        
        return RedirectResponse(url = "/login?error=wrong", status_code = 302)
        
    response = RedirectResponse(url = "/homepage", status_code = 302)
    login_user(db, response, user)

    return response 

@router.post("/api/logout", response_class = RedirectResponse)
def logout(request: Request, db: Session = Depends(get_db)):
    
    response = RedirectResponse(url = "/login", status_code = 302)
    logout_user(db, request, response)

    return response 

@router.get("/registration", response_class = HTMLResponse)
def registration_page(
    request: Request,
    error: str | None = None,
):

    return templates.TemplateResponse(
        request=request,
        name="registration.html",
        context = {
            "error": error,
        }
    )

@router.post("/api/registration", response_class=RedirectResponse)
def registration(
    username: str = Form(),
    password: str = Form(),
    db: Session = Depends(get_db),
):

    username = username.strip()
    if len(username) < 3 or len(password) < 5:
        return RedirectResponse(url = "/registration?error=short", status_code = 302)

    user_exists = db.scalar(select(Users).where(Users.username==username))
    if user_exists is not None:
        return RedirectResponse(url = "/registration?error=already_exists", status_code = 302)

    new_user = Users(username=username, password=hash_password(password), role="user")
    db.add(new_user)
    db.commit()

    response = RedirectResponse(url = "/homepage", status_code = 302)
    login_user(db, response, new_user)
    
    return response
    