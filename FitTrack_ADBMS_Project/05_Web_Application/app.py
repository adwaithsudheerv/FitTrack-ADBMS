"""
FitTrack Pro: Enterprise Smart Gym Management System
FastAPI Application Router & Lifecycle Manager.
"""

from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles

import services
from adbms_presets import PRESET_TASKS
from database import bootstrap_database
from models import (
    AttendanceActionRequest,
    BookingCancelRequest,
    BookingCreateRequest,
    CartCheckoutRequest,
    CartItemAddRequest,
    CouponValidateRequest,
    DietJsonUpdateRequest,
    EquipmentStatusUpdateRequest,
    MemberCreateRequest,
    MemberProfileUpdateRequest,
    QueryExecuteRequest,
    RefundCreateRequest,
    ReviewCreateRequest,
    SubscriptionCreateRequest,
    XmlXPathQueryRequest,
)

APP_DIR = Path(__file__).resolve().parent
TEMPLATES_DIR = APP_DIR / "templates"
STATIC_DIR = APP_DIR / "static"


@asynccontextmanager
async def lifespan(_: FastAPI):
    """Initialize and verify the SQLite database on application startup."""
    bootstrap_database()
    yield


app = FastAPI(
    title="FitTrack Pro Enterprise ADBMS Platform",
    version="4.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

STATIC_DIR.mkdir(parents=True, exist_ok=True)
app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")

# Ensure DB exists even when imported directly by ASGI/TestClient without lifespan
bootstrap_database()


# ============================================================================
# UI & Health Routes
# ============================================================================
@app.get("/favicon.ico", include_in_schema=False)
async def favicon() -> Response:
    return Response(status_code=204)


@app.get("/api/health")
def health_check() -> dict[str, str]:
    return {"status": "healthy", "service": "FitTrack Pro ADBMS Engine", "version": "4.0.0"}


@app.get("/", response_class=HTMLResponse)
async def serve_home() -> HTMLResponse:
    index_path = TEMPLATES_DIR / "index.html"
    return HTMLResponse(
        content=index_path.read_text(encoding="utf-8"),
        headers={
            "Cache-Control": "no-cache, no-store, must-revalidate",
            "Pragma": "no-cache",
            "Expires": "0",
        },
    )


# ============================================================================
# Dashboard, Branches & Coupons
# ============================================================================
@app.get("/api/dashboard/stats")
def get_dashboard_stats():
    analytics = services.get_dashboard_analytics()
    # Preserve top-level KPI keys for backward compatibility alongside rich payload
    return {
        **analytics["kpis"],
        "charts": analytics["charts"],
        "recent_contracts": analytics["recent_contracts"],
    }


@app.get("/api/branches")
def get_branches():
    return services.list_branches()


@app.get("/api/coupons")
def get_coupons():
    return services.list_coupons()


@app.post("/api/coupons/validate")
def validate_coupon(req: CouponValidateRequest):
    return services.evaluate_coupon(req.coupon_code, req.base_amount)


# ============================================================================
# Members & Health Profiles
# ============================================================================
@app.get("/api/members")
def get_members():
    return services.list_members()


@app.post("/api/members")
def register_member(req: MemberCreateRequest):
    return services.create_member(req)


@app.put("/api/members/{member_id}/profile")
def update_profile(member_id: int, req: MemberProfileUpdateRequest):
    return services.update_member_profile(member_id, req)


# ============================================================================
# Plans, Shopping Cart & Atomic Checkout
# ============================================================================
@app.get("/api/plans")
def get_plans():
    return services.list_plans()


@app.get("/api/cart/{member_id}")
def get_cart(member_id: int):
    return services.get_member_cart(member_id)


@app.post("/api/cart/items")
def add_to_cart(req: CartItemAddRequest):
    return services.add_item_to_cart(req)


@app.delete("/api/cart/items/{cart_item_id}")
def delete_cart_item(cart_item_id: int):
    return services.remove_cart_item(cart_item_id)


@app.post("/api/cart/checkout")
def checkout_cart(req: CartCheckoutRequest):
    return services.checkout_member_cart(req)


@app.post("/api/subscribe")
def create_subscription(req: SubscriptionCreateRequest):
    return services.create_direct_subscription(req)


# ============================================================================
# Classes, Reservations & Attendance
# ============================================================================
@app.get("/api/classes")
def get_classes():
    return services.list_classes()


@app.get("/api/bookings")
def get_bookings():
    return services.list_bookings()


@app.post("/api/book")
def book_class(req: BookingCreateRequest):
    return services.create_booking(req)


@app.post("/api/bookings/cancel")
def cancel_booking(req: BookingCancelRequest):
    return services.cancel_booking(req)


@app.get("/api/attendance")
def get_attendance():
    return services.list_attendance()


@app.post("/api/attendance/checkin")
def check_in(req: AttendanceActionRequest):
    return services.member_check_in(req)


@app.post("/api/attendance/{log_id}/checkout")
def check_out(log_id: int):
    return services.member_check_out(log_id)


# ============================================================================
# Equipment, Trainers, Reviews & Billing
# ============================================================================
@app.get("/api/equipment")
def get_equipment():
    return services.list_equipment()


@app.post("/api/equipment/status")
def update_equipment_status(req: EquipmentStatusUpdateRequest):
    return services.update_equipment_status(req)


@app.get("/api/trainers")
def get_trainers():
    return services.list_trainers()


@app.get("/api/reviews")
def get_reviews():
    return services.list_reviews()


@app.post("/api/reviews")
def submit_review(req: ReviewCreateRequest):
    return services.create_review(req)


@app.get("/api/invoices")
def get_invoices():
    return services.list_invoices()


@app.get("/api/refunds")
def get_refunds():
    return services.list_refunds()


@app.post("/api/refunds")
def submit_refund(req: RefundCreateRequest):
    return services.create_refund(req)


# ============================================================================
# Task 10 (JSON Diet Plans), Task 11 (XML XPath) & ADBMS SQL Console
# ============================================================================
@app.get("/api/diet-plans")
def get_diet_plans():
    return services.list_diet_plans()


@app.post("/api/diet-plans/update-json")
def update_diet_json(req: DietJsonUpdateRequest):
    return services.update_diet_json_in_place(req)


@app.get("/api/xml-orders")
def get_xml_orders():
    return services.list_xml_orders()


@app.post("/api/xml-orders/xpath")
def evaluate_xml_xpath(req: XmlXPathQueryRequest):
    return services.run_xml_xpath(req)


@app.get("/api/adbms/tasks")
def get_adbms_tasks():
    return PRESET_TASKS


@app.get("/api/adbms/support_files")
def get_support_files():
    return services.list_support_files()


@app.post("/api/adbms/run_query")
def run_custom_query(req: QueryExecuteRequest):
    return services.execute_sql_query(req.sql)


if __name__ == "__main__":
    import os
    import uvicorn

    port = int(os.environ.get("PORT", 8000))
    uvicorn.run("app:app", host="0.0.0.0", port=port, reload=False)
