from fastapi import APIRouter, Request
from fastapi.params import Depends, Form
from fastapi.responses import HTMLResponse, RedirectResponse
from sqlalchemy.orm import Session
from sqlalchemy import select 

from app.database import get_db
from app.dependencies import require_user
from app.models.sales_overview import SalesOverview
from app.models.users import Users
from app.structures.min_heap import get_top_k_sales
from app.structures.segment_tree import SegmentTree 
from app.templates import templates


router = APIRouter()

segment_tree_cache = None

def get_gross_profit_segment_tree(db: Session):

    global segment_tree_cache

    if segment_tree_cache is None:
        sql_request = (
            select(SalesOverview.transaction_id, SalesOverview.transaction_date, SalesOverview.gross_profit)
            .where(SalesOverview.gross_profit.is_not(None))
            .order_by(SalesOverview.transaction_date, SalesOverview.transaction_id)
        )

        rows = db.execute(sql_request).all()
        profits = [float(row[2]) for row in rows]
        meta = [{
            "id": row[0], 
            "date": str(row[1]), 
            "profit": float(row[2]),
        } for row in rows]

        segment_tree = SegmentTree(profits)
        segment_tree_cache = (segment_tree, meta)

    return segment_tree_cache

@router.get("/segment_tree", response_class=HTMLResponse)
def segment_tree_page(
    request: Request,
    db: Session = Depends(get_db),
    user: Users = Depends(require_user),
    left: int | None = None,
    right: int | None = None,
):

    segment_tree, meta = get_gross_profit_segment_tree(db)
    total_transactions_count = segment_tree.size
    total_profit_in_range = None
    error = None
    chart_data = {
        "labels": [], 
        "values": [],
    }

    if left is not None and right is not None:
        if left < 0 or right >= total_transactions_count or left > right: 
            error = f"Нужно ввести корректный диапазон индексов от 0 до {total_transactions_count - 1}"
        
        else:
            total_profit_in_range = segment_tree.query(left, right)
            total_profit_in_range = round(total_profit_in_range, 2)
            step = max(1, (right - left + 1) // 30)

            for i in range(left, right + 1, step):
                sale_date = meta[i]["date"]
                profit_value = round(segment_tree.a[i] ,2)
                chart_data["labels"].append(f"№{i} - ({sale_date})") # это х
                chart_data["values"].append(profit_value) # это у 

    return templates.TemplateResponse(
        request = request,
        name = "segment_tree.html",
        context = {
            "total_transactions_count": total_transactions_count,
            "left": left if left is not None else 0,
            "right": right if right is not None else min(100, total_transactions_count-1),
            "total_profit_in_range": total_profit_in_range,
            "error": error,
            "chart_data": chart_data,
        },
    )

@router.post("/segment_tree/update")
def segment_tree_update(
    pos: int  = Form(),
    new_profit: float = Form(),
    left: int = Form(0),
    right: int = Form(100),
    db: Session = Depends(get_db),
    user: Users = Depends(require_user), 
):

    segment_tree, meta = get_gross_profit_segment_tree(db)

    if 0 <= pos < segment_tree.size:
        segment_tree.update(pos, new_profit)
        meta[pos]["profit"] = new_profit

    return RedirectResponse(url=f"/segment_tree?left={left}&right={right}", status_code=303)

top_k_sales_cache = None


def get_sales_records_for_top_k(db: Session):
    global top_k_sales_cache

    if top_k_sales_cache is None:
        stmt = (
            select(
                SalesOverview.transaction_id,
                SalesOverview.transaction_date,
                SalesOverview.product_name,
                SalesOverview.quantity,
                SalesOverview.total_amount,
                SalesOverview.gross_profit,
            )
            .where(
                SalesOverview.quantity.is_not(None),
                SalesOverview.total_amount.is_not(None),
                SalesOverview.gross_profit.is_not(None),
            )
            .limit(10000)
        )
        rows = db.execute(stmt).all()
        top_k_sales_cache = [
            {
                "transaction_id": row.transaction_id,
                "transaction_date": row.transaction_date,
                "product_name": row.product_name,
                "quantity": row.quantity,
                "total_amount": row.total_amount,
                "gross_profit": row.gross_profit,
            }
            for row in rows
        ]

    return top_k_sales_cache


allowed_rows = {
    "gross_profit": "Чистая прибыль (gross_profit)",
    "total_amount": "Сумма чека (total_amount)",
    "quantity": "Количество товаров (quantity)",
}

@router.get("/top_k_heap", response_class=HTMLResponse)
def top_k_heap_page(
    request: Request,
    db: Session = Depends(get_db),
    user: Users = Depends(require_user),
    metric: str = "gross_profit",
    k: int = 10,
):
    transactions = get_sales_records_for_top_k(db)
    top_transactions = []
    chart_data = {"labels": [], "values": []}
    error = None

    if metric not in allowed_rows:
        error = "Некорректный столбец для сортировки"

    elif k < 1 or k > 50:
        error = "Количество элементов K должно быть от 1 до 50"

    elif transactions:
        top_transactions = get_top_k_sales(transactions, metric=metric, k=k)
        chart_data["labels"] = [transaction["transaction_id"] for transaction in top_transactions]
        chart_data["values"] = [round(float(transaction[metric]), 2) for transaction in top_transactions]

    return templates.TemplateResponse(
        request=request,
        name="heap.html",
        context={
            "metrics": allowed_rows,
            "selected_metric": metric,
            "k": k,
            "top_records": top_transactions,
            "chart_data": chart_data,
            "error": error,
        },
    )

