from fastapi import APIRouter, Depends, Request, Form, HTTPException
from fastapi.responses import HTMLResponse, RedirectResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.users import Users
from app.models.customers import Customers 
from app.dependencies import require_user, require_role
from app.database import get_db
from app.schemas import CustomerIn, CustomerOut
from app.templates import templates


router = APIRouter()

@router.get("/customers", response_class=HTMLResponse)
def list_customers(
    request: Request,
    db: Session = Depends(get_db),
    user: Users = Depends(require_user),
):
    customers = db.scalars(select(Customers).order_by(Customers.customer_id)).all()

    return templates.TemplateResponse(
        request=request,
        name="customers.html",
        context={
            "customers": customers,
            "user": user,
        },
    )

@router.get("/customers/create", response_class = HTMLResponse)
def create_customer_page(
    request: Request,
    user: Users = Depends(require_role("moderator")),
):
    return templates.TemplateResponse(
        request = request,
        name = "customer_new.html",
        context = {"user": user},
    )

@router.post("/api/customers", response_model=CustomerOut, status_code=201)
def api_create_customer(
    payload: CustomerIn,
    db: Session = Depends(get_db),
    user: Users = Depends(require_role("moderator")),
):
    customer = db.get(Customers, payload.customer_id)

    if customer: 
        raise HTTPException(status_code=400, detail = "Покупатель с таким id уже существует")

    customer = Customers(**payload.model_dump())
    db.add(customer)
    db.commit()
    db.refresh(customer)

    return customer

@router.get("/customers/{customer_id}", response_class = HTMLResponse)
def get_customer_details(
    request: Request,
    customer_id: str,
    db: Session = Depends(get_db),
    user: Users = Depends(require_user),
):
    customer = db.get(Customers, customer_id)

    if not customer:
        raise HTTPException(status_code = 404, detail = "Покупатель не найден")

    return templates.TemplateResponse(
        request = request,
        name = "customer_detail.html",
        context = {"customer": customer, "user": user},
    )

@router.get("/customers/{customer_id}/edit", response_class = HTMLResponse)
def edit_customer_page(
    request: Request,
    customer_id: str,
    db: Session = Depends(get_db),
    user: Users = Depends(require_role("moderator")),
):
    customer = db.get(Customers, customer_id)
    if not customer:
        raise HTTPException(status_code=404, detail = "Покупатель не найден")

    return templates.TemplateResponse(
        request = request,
        name = "customer_edit.html",
        context = {
            "customer": customer,
            "user": user,
        },
    )

@router.post("/customers/{customer_id}/edit")
def edit_customer(
    customer_id: str,
    customer_age: int | None = Form(default = None),
    customer_city: str = Form(default = ""),
    customer_income: float | None = Form(default = None),
    membership_tier: str = Form(default = ""),
    db: Session = Depends(get_db),
    user: Users = Depends(require_role("moderator")),
):
    customer = db.get(Customers, customer_id)

    if not customer:
        raise HTTPException(status_code = 404, detail = "Покупатель не найден")

    customer.customer_age = customer_age
    customer.customer_city = customer_city.strip()
    customer.customer_income = customer_income
    customer.membership_tier = membership_tier.strip()

    db.commit()

    return RedirectResponse(url = f"/customers/{customer_id}", status_code = 302)

@router.post("/customers/{customer_id}/delete")
def delete_customer(
    customer_id: str,
    db: Session = Depends(get_db),
    user: Users = Depends(require_role("admin")),
):
    customer = db.get(Customers, customer_id)

    if customer:

        db.delete(customer)
        db.commit()

    return RedirectResponse(url = "/customers", status_code = 302)
