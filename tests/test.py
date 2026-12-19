import pytest
from pydantic import ValidationError

from app.models.customers import Customers
from app.schemas import CustomerIn


def test_homepage_redirects_without_login(client):
    res = client.get("/homepage", follow_redirects=False)
    assert res.status_code == 302
    assert res.headers["location"] == "/login"


def test_etl_forbidden_for_regular_user(user_client):
    res = user_client.get("/etl")
    assert res.status_code == 403


def test_customer_schema_valid():
    c = CustomerIn(customer_id="  C100  ", customer_age=25, customer_city="Moscow")
    assert c.customer_id == "C100"
    assert c.customer_age == 25


def test_customer_schema_invalid_age():
    with pytest.raises(ValidationError):
        CustomerIn(customer_id="C101", customer_age=200)


def test_create_customer_api_saves_to_db(admin_client, db_session):
    payload = {"customer_id": "C999", "customer_age": 30, "customer_city": "Kazan"}
    res = admin_client.post("/api/customers", json=payload)
    assert res.status_code == 201
    saved = db_session.get(Customers, "C999")
    assert saved is not None
    assert saved.customer_city == "Kazan"
    