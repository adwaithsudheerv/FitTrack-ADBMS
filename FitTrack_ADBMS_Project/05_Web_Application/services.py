"""
FitTrack Domain Services Layer.
Encapsulates transactional database operations, constraint enforcement,
ORDBMS metric calculations, JSON in-place updates, and XML XPath querying.
"""

import json
import sqlite3
import time
import xml.etree.ElementTree as ET
from datetime import date
from typing import Any, Optional

from fastapi import HTTPException

from database import db_session, rows_to_dicts
from models import (
    AttendanceActionRequest,
    BookingCancelRequest,
    BookingCreateRequest,
    CartCheckoutRequest,
    CartItemAddRequest,
    DietJsonUpdateRequest,
    EquipmentStatusUpdateRequest,
    MemberCreateRequest,
    MemberProfileUpdateRequest,
    RefundCreateRequest,
    ReviewCreateRequest,
    SubscriptionCreateRequest,
    XmlXPathQueryRequest,
)

GST_RATE = 0.18


def compute_bmi(height_cm: Optional[float], weight_kg: Optional[float]) -> Optional[float]:
    """Compute Body Mass Index mirroring Task 8 Health_Metrics_Type.calculate_bmi()."""
    if not height_cm or not weight_kg or height_cm <= 0:
        return None
    height_m = height_cm / 100.0
    return round(weight_kg / (height_m * height_m), 1)


def classify_bmi(bmi: Optional[float]) -> str:
    """Classify BMI into clinical categories."""
    if bmi is None:
        return "N/A"
    if bmi < 18.5:
        return "Underweight"
    if bmi < 25.0:
        return "Normal"
    if bmi < 30.0:
        return "Overweight"
    return "Obese"


# ============================================================================
# Analytics & Reference Data Services
# ============================================================================
def get_dashboard_analytics() -> dict[str, Any]:
    """Aggregate live KPIs, chart time-series, branch metrics, and recent contracts."""
    with db_session() as conn:
        c = conn.cursor()

        total_members = c.execute("SELECT COUNT(*) FROM MEMBER").fetchone()[0]
        available_trainers = c.execute(
            "SELECT COUNT(*) FROM TRAINER WHERE availability_status = 'AVAILABLE'"
        ).fetchone()[0]
        gross_revenue = c.execute(
            "SELECT COALESCE(SUM(amount), 0) FROM PAYMENT WHERE payment_status = 'SUCCESS'"
        ).fetchone()[0]
        active_subscriptions = c.execute(
            "SELECT COUNT(*) FROM MEMBER_SUBSCRIPTION WHERE status = 'ACTIVE'"
        ).fetchone()[0]
        scheduled_classes = c.execute(
            "SELECT COUNT(*) FROM CLASS_SCHEDULE WHERE status = 'SCHEDULED'"
        ).fetchone()[0]
        operational_equipment = c.execute(
            "SELECT COALESCE(SUM(quantity), 0) FROM BRANCH_EQUIPMENT WHERE condition_status = 'OPERATIONAL'"
        ).fetchone()[0]

        monthly_rows = rows_to_dicts(
            c.execute(
                """
                SELECT SUBSTR(payment_date, 1, 7) AS month,
                       ROUND(SUM(amount), 2) AS revenue,
                       COUNT(*) AS transactions
                FROM PAYMENT
                WHERE payment_status = 'SUCCESS'
                GROUP BY SUBSTR(payment_date, 1, 7)
                ORDER BY month ASC
                """
            ).fetchall()
        )

        branch_rows = rows_to_dicts(
            c.execute(
                """
                SELECT b.branch_name,
                       COUNT(s.subscription_id) AS subscriptions,
                       COALESCE(ROUND(SUM(s.total_amount), 2), 0) AS revenue
                FROM GYM_BRANCH b
                LEFT JOIN MEMBER_SUBSCRIPTION s ON b.branch_id = s.branch_id
                GROUP BY b.branch_id, b.branch_name
                HAVING COUNT(s.subscription_id) > 0
                ORDER BY subscriptions DESC, revenue DESC
                """
            ).fetchall()
        )

        recent_contracts = rows_to_dicts(
            c.execute(
                """
                SELECT s.subscription_id,
                       m.full_name AS member_name,
                       p.plan_name,
                       s.start_date || ' to ' || s.end_date AS validity,
                       s.total_amount,
                       py.payment_mode,
                       s.status
                FROM MEMBER_SUBSCRIPTION s
                JOIN MEMBER m ON s.member_id = m.member_id
                JOIN MEMBERSHIP_PLAN p ON s.plan_id = p.plan_id
                JOIN PAYMENT py ON s.subscription_id = py.subscription_id
                ORDER BY s.subscription_id DESC
                LIMIT 10
                """
            ).fetchall()
        )

    return {
        "kpis": {
            "total_members": total_members,
            "available_trainers": available_trainers,
            "gross_revenue": round(float(gross_revenue), 2),
            "active_subscriptions": active_subscriptions,
            "scheduled_classes": scheduled_classes,
            "operational_equipment": operational_equipment,
        },
        "charts": {
            "monthly_revenue": monthly_rows,
            "branch_distribution": branch_rows,
        },
        "recent_contracts": recent_contracts,
    }


def list_branches() -> list[dict[str, Any]]:
    """Return all gym branches joined with city and street metadata."""
    with db_session() as conn:
        rows = conn.execute(
            """
            SELECT b.branch_id, b.branch_name, b.contact_phone, b.opening_time, b.closing_time,
                   a.street, a.city, a.state, a.pincode
            FROM GYM_BRANCH b
            JOIN ADDRESS a ON b.address_id = a.address_id
            ORDER BY b.branch_id ASC
            """
        ).fetchall()
        return rows_to_dicts(rows)


def list_coupons() -> list[dict[str, Any]]:
    """Return all discount coupons with dynamic active/expired status."""
    today = date.today().isoformat()
    with db_session() as conn:
        rows = conn.execute(
            """
            SELECT coupon_id, coupon_code, discount_percentage, min_order_amount, valid_until
            FROM COUPON
            ORDER BY discount_percentage DESC
            """
        ).fetchall()
        coupons = []
        for r in rows:
            item = dict(r)
            item["is_active"] = str(item["valid_until"]) >= today
            coupons.append(item)
        return coupons


def validate_coupon_in_db(
    conn: sqlite3.Connection, coupon_code: Optional[str], base_amount: float
) -> dict[str, Any]:
    """Validate coupon code directly against the COUPON table."""
    if not coupon_code or not coupon_code.strip():
        return {"coupon_id": None, "coupon_code": None, "discount_percentage": 0.0, "discount_amount": 0.0}

    code = coupon_code.strip().upper()
    row = conn.execute(
        """
        SELECT coupon_id, coupon_code, discount_percentage, min_order_amount, valid_until
        FROM COUPON
        WHERE UPPER(coupon_code) = ?
        """,
        (code,),
    ).fetchone()

    if not row:
        raise HTTPException(status_code=400, detail=f"Coupon '{code}' does not exist in COUPON registry.")

    today = date.today().isoformat()
    if str(row["valid_until"]) < today:
        raise HTTPException(
            status_code=400,
            detail=f"Coupon '{code}' expired on {row['valid_until']}. Try FITFIRST10 or ANNUALGOLD20.",
        )

    if base_amount < float(row["min_order_amount"]):
        raise HTTPException(
            status_code=400,
            detail=f"Coupon '{code}' requires a minimum base amount of INR {float(row['min_order_amount']):,.2f}.",
        )

    pct = float(row["discount_percentage"])
    discount_amt = round(base_amount * (pct / 100.0), 2)
    return {
        "coupon_id": row["coupon_id"],
        "coupon_code": row["coupon_code"],
        "discount_percentage": pct,
        "discount_amount": discount_amt,
    }


def evaluate_coupon(coupon_code: str, base_amount: float) -> dict[str, Any]:
    """Compute pricing breakdown for UI checkout preview using live DB coupon rules."""
    with db_session() as conn:
        res = validate_coupon_in_db(conn, coupon_code, base_amount)
    taxable = max(0.0, round(base_amount - res["discount_amount"], 2))
    tax_amount = round(taxable * GST_RATE, 2)
    final_total = round(taxable + tax_amount, 2)
    return {
        **res,
        "base_amount": round(base_amount, 2),
        "taxable_amount": taxable,
        "tax_amount": tax_amount,
        "final_total": final_total,
    }


# ============================================================================
# Member Management & Health Profiles
# ============================================================================
def list_members() -> list[dict[str, Any]]:
    """Fetch all members joined with branch and health profile metrics."""
    with db_session() as conn:
        rows = conn.execute(
            """
            SELECT m.member_id, m.branch_id, m.full_name, m.email, m.phone, m.join_date, m.role,
                   b.branch_name, p.dob, p.gender, p.height_cm, p.weight_kg,
                   p.emergency_contact, p.medical_notes_json
            FROM MEMBER m
            JOIN GYM_BRANCH b ON m.branch_id = b.branch_id
            LEFT JOIN MEMBER_PROFILE p ON m.member_id = p.member_id
            ORDER BY m.member_id DESC
            """
        ).fetchall()

        members = []
        for r in rows:
            d = dict(r)
            bmi = compute_bmi(d.get("height_cm"), d.get("weight_kg"))
            d["calculated_bmi"] = bmi
            d["bmi_category"] = classify_bmi(bmi)
            try:
                d["medical_notes"] = json.loads(d["medical_notes_json"]) if d["medical_notes_json"] else {}
            except json.JSONDecodeError:
                d["medical_notes"] = {}
            members.append(d)
        return members


def create_member(req: MemberCreateRequest) -> dict[str, Any]:
    """Enroll a new member and initialize their health profile atomically."""
    with db_session() as conn:
        c = conn.cursor()
        try:
            conn.execute("BEGIN TRANSACTION;")
            new_member_id = c.execute(
                "SELECT COALESCE(MAX(member_id), 300) + 1 FROM MEMBER"
            ).fetchone()[0]

            c.execute(
                """
                INSERT INTO MEMBER (member_id, branch_id, address_id, full_name, email, phone, password_hash, join_date, role)
                VALUES (?, ?, ?, ?, ?, ?, ?, DATE('now'), ?)
                """,
                (
                    new_member_id,
                    req.branch_id,
                    req.address_id,
                    req.full_name.strip(),
                    req.email,
                    req.phone.strip(),
                    f"pbkdf2_sha256${new_member_id}",
                    req.role,
                ),
            )

            new_profile_id = c.execute(
                "SELECT COALESCE(MAX(profile_id), 400) + 1 FROM MEMBER_PROFILE"
            ).fetchone()[0]
            emergency = (req.emergency_contact or req.phone).strip()
            medical_json = json.dumps(
                {
                    "blood_group": req.blood_group.strip() or "O+",
                    "allergies": [],
                    "fitness_goal": req.fitness_goal.strip() or "general_fitness",
                    "target_weight": round(req.weight_kg, 1),
                }
            )
            c.execute(
                """
                INSERT INTO MEMBER_PROFILE (profile_id, member_id, dob, gender, height_cm, weight_kg, emergency_contact, medical_notes_json)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    new_profile_id,
                    new_member_id,
                    req.dob,
                    req.gender,
                    req.height_cm,
                    req.weight_kg,
                    emergency,
                    medical_json,
                ),
            )

            # Provision an empty subscription cart for the new member
            new_cart_id = c.execute(
                "SELECT COALESCE(MAX(cart_id), 1000) + 1 FROM SUBSCRIPTION_CART"
            ).fetchone()[0]
            c.execute(
                """
                INSERT INTO SUBSCRIPTION_CART (cart_id, member_id, created_at)
                VALUES (?, ?, CURRENT_TIMESTAMP)
                """,
                (new_cart_id, new_member_id),
            )

            conn.commit()
            return {
                "status": "success",
                "member_id": new_member_id,
                "message": f"Enrolled {req.full_name.strip()} (#{new_member_id}) with health profile and shopping cart.",
            }
        except sqlite3.IntegrityError as ie:
            conn.rollback()
            raise HTTPException(status_code=400, detail=f"Integrity constraint violation: {ie}")
        except Exception as exc:
            conn.rollback()
            raise HTTPException(status_code=500, detail=str(exc))


def update_member_profile(member_id: int, req: MemberProfileUpdateRequest) -> dict[str, Any]:
    """Update physical measurements and patch semi-structured medical JSON."""
    with db_session() as conn:
        c = conn.cursor()
        exists = c.execute(
            "SELECT profile_id, medical_notes_json FROM MEMBER_PROFILE WHERE member_id = ?",
            (member_id,),
        ).fetchone()
        if not exists:
            raise HTTPException(status_code=404, detail=f"Member profile not found for member #{member_id}.")

        notes = {}
        try:
            notes = json.loads(exists["medical_notes_json"]) if exists["medical_notes_json"] else {}
        except json.JSONDecodeError:
            notes = {}

        notes["fitness_goal"] = req.fitness_goal.strip()
        if req.target_weight is not None:
            notes["target_weight"] = req.target_weight

        c.execute(
            """
            UPDATE MEMBER_PROFILE
            SET height_cm = ?, weight_kg = ?, emergency_contact = ?, medical_notes_json = ?
            WHERE member_id = ?
            """,
            (req.height_cm, req.weight_kg, req.emergency_contact.strip(), json.dumps(notes), member_id),
        )
        conn.commit()
        bmi = compute_bmi(req.height_cm, req.weight_kg)
        return {
            "status": "success",
            "member_id": member_id,
            "calculated_bmi": bmi,
            "bmi_category": classify_bmi(bmi),
            "message": f"Updated profile for member #{member_id} (BMI: {bmi}).",
        }


# ============================================================================
# Membership Plans, Shopping Cart & Atomic Subscription Checkout
# ============================================================================
def list_plans() -> list[dict[str, Any]]:
    """Return membership plans joined with category hierarchy and JSON specifications."""
    with db_session() as conn:
        rows = conn.execute(
            """
            SELECT p.plan_id, p.category_id, p.plan_name, p.duration_months, p.base_price, p.description,
                   c.category_name, s.specification_json
            FROM MEMBERSHIP_PLAN p
            JOIN PLAN_CATEGORY c ON p.category_id = c.category_id
            LEFT JOIN PLAN_SPECIFICATION s ON p.plan_id = s.plan_id
            ORDER BY p.base_price DESC
            """
        ).fetchall()
        plans = []
        for r in rows:
            d = dict(r)
            try:
                d["specifications"] = json.loads(d["specification_json"]) if d["specification_json"] else {}
            except json.JSONDecodeError:
                d["specifications"] = {}
            plans.append(d)
        return plans


def _get_or_create_cart_id(conn: sqlite3.Connection, member_id: int) -> int:
    """Resolve active cart for member or create one dynamically."""
    row = conn.execute(
        "SELECT cart_id FROM SUBSCRIPTION_CART WHERE member_id = ? ORDER BY cart_id DESC LIMIT 1",
        (member_id,),
    ).fetchone()
    if row:
        return int(row["cart_id"])

    member_exists = conn.execute(
        "SELECT 1 FROM MEMBER WHERE member_id = ?", (member_id,)
    ).fetchone()
    if not member_exists:
        raise HTTPException(status_code=404, detail=f"Member #{member_id} does not exist.")

    new_cart_id = conn.execute(
        "SELECT COALESCE(MAX(cart_id), 1000) + 1 FROM SUBSCRIPTION_CART"
    ).fetchone()[0]
    conn.execute(
        "INSERT INTO SUBSCRIPTION_CART (cart_id, member_id, created_at) VALUES (?, ?, CURRENT_TIMESTAMP)",
        (new_cart_id, member_id),
    )
    return int(new_cart_id)


def get_member_cart(member_id: int) -> dict[str, Any]:
    """Fetch cart line items and subtotal for a given member."""
    with db_session() as conn:
        cart_row = conn.execute(
            "SELECT cart_id FROM SUBSCRIPTION_CART WHERE member_id = ? ORDER BY cart_id DESC LIMIT 1",
            (member_id,),
        ).fetchone()
        if not cart_row:
            return {"member_id": member_id, "cart_id": None, "items": [], "subtotal": 0.0}

        cart_id = int(cart_row["cart_id"])
        items = rows_to_dicts(
            conn.execute(
                """
                SELECT ci.cart_item_id, ci.plan_id, ci.quantity,
                       p.plan_name, p.duration_months, p.base_price,
                       ROUND(p.base_price * ci.quantity, 2) AS line_total
                FROM CART_ITEM ci
                JOIN MEMBERSHIP_PLAN p ON ci.plan_id = p.plan_id
                WHERE ci.cart_id = ?
                ORDER BY ci.cart_item_id ASC
                """,
                (cart_id,),
            ).fetchall()
        )
        subtotal = round(sum(float(i["line_total"]) for i in items), 2)
        return {"member_id": member_id, "cart_id": cart_id, "items": items, "subtotal": subtotal}


def add_item_to_cart(req: CartItemAddRequest) -> dict[str, Any]:
    """Add or increment a membership plan in the member's shopping cart."""
    with db_session() as conn:
        c = conn.cursor()
        try:
            plan = c.execute(
                "SELECT plan_id, plan_name FROM MEMBERSHIP_PLAN WHERE plan_id = ?",
                (req.plan_id,),
            ).fetchone()
            if not plan:
                raise HTTPException(status_code=404, detail=f"Membership plan #{req.plan_id} not found.")

            cart_id = _get_or_create_cart_id(conn, req.member_id)
            existing = c.execute(
                "SELECT cart_item_id, quantity FROM CART_ITEM WHERE cart_id = ? AND plan_id = ?",
                (cart_id, req.plan_id),
            ).fetchone()

            if existing:
                new_qty = existing["quantity"] + req.quantity
                c.execute(
                    "UPDATE CART_ITEM SET quantity = ? WHERE cart_item_id = ?",
                    (new_qty, existing["cart_item_id"]),
                )
            else:
                new_ci_id = c.execute(
                    "SELECT COALESCE(MAX(cart_item_id), 1100) + 1 FROM CART_ITEM"
                ).fetchone()[0]
                c.execute(
                    "INSERT INTO CART_ITEM (cart_item_id, cart_id, plan_id, quantity) VALUES (?, ?, ?, ?)",
                    (new_ci_id, cart_id, req.plan_id, req.quantity),
                )
            conn.commit()
            return {
                "status": "success",
                "message": f"Added '{plan['plan_name']}' to member #{req.member_id}'s cart.",
            }
        except HTTPException:
            conn.rollback()
            raise
        except Exception as exc:
            conn.rollback()
            raise HTTPException(status_code=500, detail=str(exc))


def remove_cart_item(cart_item_id: int) -> dict[str, Any]:
    """Remove a single line item from CART_ITEM."""
    with db_session() as conn:
        c = conn.cursor()
        c.execute("DELETE FROM CART_ITEM WHERE cart_item_id = ?", (cart_item_id,))
        if c.rowcount == 0:
            raise HTTPException(status_code=404, detail="Cart item not found.")
        conn.commit()
        return {"status": "success", "message": "Removed item from cart."}


def _commit_subscription_transaction(
    conn: sqlite3.Connection,
    member_id: int,
    primary_plan_id: int,
    branch_id: int,
    duration_months: int,
    line_items: list[dict[str, Any]],
    payment_mode: str,
    coupon_code: Optional[str],
) -> dict[str, Any]:
    """Execute atomic multi-table subscription enrollment inside an active SQLite transaction."""
    c = conn.cursor()
    subtotal = round(sum(float(item["unit_price"]) * int(item["quantity"]) for item in line_items), 2)
    coupon_info = validate_coupon_in_db(conn, coupon_code, subtotal)

    taxable = max(0.0, round(subtotal - coupon_info["discount_amount"], 2))
    tax_amount = round(taxable * GST_RATE, 2)
    final_total = round(taxable + tax_amount, 2)

    new_sub_id = c.execute(
        "SELECT COALESCE(MAX(subscription_id), 1400) + 1 FROM MEMBER_SUBSCRIPTION"
    ).fetchone()[0]

    c.execute(
        """
        INSERT INTO MEMBER_SUBSCRIPTION (subscription_id, member_id, plan_id, branch_id, start_date, end_date, total_amount, status)
        VALUES (?, ?, ?, ?, DATE('now'), DATE('now', ?), ?, 'ACTIVE')
        """,
        (new_sub_id, member_id, primary_plan_id, branch_id, f"+{duration_months} month", final_total),
    )

    next_item_id = c.execute(
        "SELECT COALESCE(MAX(item_id), 1500) + 1 FROM SUBSCRIPTION_ITEM"
    ).fetchone()[0]
    for idx, item in enumerate(line_items):
        c.execute(
            """
            INSERT INTO SUBSCRIPTION_ITEM (item_id, subscription_id, item_name, quantity, unit_price)
            VALUES (?, ?, ?, ?, ?)
            """,
            (next_item_id + idx, new_sub_id, item["item_name"], item["quantity"], item["unit_price"]),
        )

    if coupon_info["coupon_id"] is not None:
        c.execute(
            "INSERT INTO SUBSCRIPTION_COUPON (subscription_id, coupon_id) VALUES (?, ?)",
            (new_sub_id, coupon_info["coupon_id"]),
        )

    new_pay_id = c.execute(
        "SELECT COALESCE(MAX(payment_id), 1600) + 1 FROM PAYMENT"
    ).fetchone()[0]
    c.execute(
        """
        INSERT INTO PAYMENT (payment_id, subscription_id, payment_mode, amount, payment_status, payment_date)
        VALUES (?, ?, ?, ?, 'SUCCESS', CURRENT_TIMESTAMP)
        """,
        (new_pay_id, new_sub_id, payment_mode, final_total),
    )

    new_inv_id = c.execute(
        "SELECT COALESCE(MAX(invoice_id), 1700) + 1 FROM INVOICE"
    ).fetchone()[0]
    inv_number = f"INV-FT-2026-{new_inv_id}"
    c.execute(
        """
        INSERT INTO INVOICE (invoice_id, payment_id, invoice_number, invoice_date, tax_rate_percent, tax_amount, final_total)
        VALUES (?, ?, ?, DATE('now'), 18.00, ?, ?)
        """,
        (new_inv_id, new_pay_id, inv_number, tax_amount, final_total),
    )

    return {
        "status": "success",
        "subscription_id": new_sub_id,
        "payment_id": new_pay_id,
        "invoice_number": inv_number,
        "subtotal": subtotal,
        "discount_applied": coupon_info["discount_amount"],
        "tax_amount": tax_amount,
        "amount_paid": final_total,
        "message": f"Committed subscription #{new_sub_id} and issued invoice {inv_number}.",
    }


def create_direct_subscription(req: SubscriptionCreateRequest) -> dict[str, Any]:
    """Process single-plan atomic subscription enrollment."""
    with db_session() as conn:
        try:
            conn.execute("BEGIN TRANSACTION;")
            plan = conn.execute(
                "SELECT plan_id, plan_name, duration_months, base_price FROM MEMBERSHIP_PLAN WHERE plan_id = ?",
                (req.plan_id,),
            ).fetchone()
            if not plan:
                raise HTTPException(status_code=404, detail="Selected membership plan not found.")

            result = _commit_subscription_transaction(
                conn=conn,
                member_id=req.member_id,
                primary_plan_id=req.plan_id,
                branch_id=req.branch_id,
                duration_months=int(plan["duration_months"]),
                line_items=[
                    {
                        "item_name": f"{plan['plan_name']} Enrollment",
                        "quantity": 1,
                        "unit_price": float(plan["base_price"]),
                    }
                ],
                payment_mode=req.payment_mode,
                coupon_code=req.coupon_code,
            )
            conn.commit()
            return result
        except HTTPException:
            conn.rollback()
            raise
        except sqlite3.IntegrityError as ie:
            conn.rollback()
            raise HTTPException(status_code=400, detail=f"Foreign key or integrity check failed: {ie}")
        except Exception as exc:
            conn.rollback()
            raise HTTPException(status_code=500, detail=f"Transaction rolled back: {exc}")


def checkout_member_cart(req: CartCheckoutRequest) -> dict[str, Any]:
    """Convert all items in a member's active shopping cart into an atomic subscription & invoice."""
    with db_session() as conn:
        try:
            conn.execute("BEGIN TRANSACTION;")
            cart_row = conn.execute(
                "SELECT cart_id FROM SUBSCRIPTION_CART WHERE member_id = ? ORDER BY cart_id DESC LIMIT 1",
                (req.member_id,),
            ).fetchone()
            if not cart_row:
                raise HTTPException(status_code=400, detail="Member does not have an active cart.")

            cart_id = int(cart_row["cart_id"])
            items = conn.execute(
                """
                SELECT ci.plan_id, ci.quantity, p.plan_name, p.duration_months, p.base_price
                FROM CART_ITEM ci
                JOIN MEMBERSHIP_PLAN p ON ci.plan_id = p.plan_id
                WHERE ci.cart_id = ?
                """,
                (cart_id,),
            ).fetchall()
            if not items:
                raise HTTPException(status_code=400, detail="Cart is empty. Add at least one package first.")

            line_items = [
                {
                    "item_name": f"{row['plan_name']} (x{row['quantity']})",
                    "quantity": int(row["quantity"]),
                    "unit_price": float(row["base_price"]),
                }
                for row in items
            ]
            total_months = sum(int(r["duration_months"]) * int(r["quantity"]) for r in items)

            result = _commit_subscription_transaction(
                conn=conn,
                member_id=req.member_id,
                primary_plan_id=int(items[0]["plan_id"]),
                branch_id=req.branch_id,
                duration_months=max(1, total_months),
                line_items=line_items,
                payment_mode=req.payment_mode,
                coupon_code=req.coupon_code,
            )

            # Clear cart after successful settlement
            conn.execute("DELETE FROM CART_ITEM WHERE cart_id = ?", (cart_id,))
            conn.commit()
            return result
        except HTTPException:
            conn.rollback()
            raise
        except sqlite3.IntegrityError as ie:
            conn.rollback()
            raise HTTPException(status_code=400, detail=f"Integrity constraint violation: {ie}")
        except Exception as exc:
            conn.rollback()
            raise HTTPException(status_code=500, detail=f"Cart checkout rolled back: {exc}")


# ============================================================================
# Classes, Reservations & Capacity Controls
# ============================================================================
def list_classes() -> list[dict[str, Any]]:
    """Return scheduled classes with dynamically computed remaining capacity."""
    with db_session() as conn:
        rows = conn.execute(
            """
            SELECT c.class_id, c.class_name, c.start_time, c.end_time, c.max_capacity, c.status,
                   b.branch_name, t.full_name AS trainer_name, t.specialization,
                   MAX(0, c.max_capacity - (
                       SELECT COUNT(*) FROM BOOKING bk
                       WHERE bk.class_id = c.class_id AND bk.booking_status = 'CONFIRMED'
                   )) AS available_slots
            FROM CLASS_SCHEDULE c
            JOIN GYM_BRANCH b ON c.branch_id = b.branch_id
            JOIN TRAINER t ON c.trainer_id = t.trainer_id
            ORDER BY c.start_time ASC
            """
        ).fetchall()
        return rows_to_dicts(rows)


def list_bookings() -> list[dict[str, Any]]:
    """Return reservation audit log across all members and classes."""
    with db_session() as conn:
        rows = conn.execute(
            """
            SELECT b.booking_id, b.member_id, m.full_name AS member_name, c.class_id, c.class_name,
                   b.booking_date, b.booking_status, br.branch_name, t.full_name AS trainer_name
            FROM BOOKING b
            JOIN MEMBER m ON b.member_id = m.member_id
            JOIN CLASS_SCHEDULE c ON b.class_id = c.class_id
            JOIN GYM_BRANCH br ON c.branch_id = br.branch_id
            JOIN TRAINER t ON c.trainer_id = t.trainer_id
            ORDER BY b.booking_id DESC
            """
        ).fetchall()
        return rows_to_dicts(rows)


def create_booking(req: BookingCreateRequest) -> dict[str, Any]:
    """Reserve a class seat after verifying status, capacity, and duplicate booking rules."""
    with db_session() as conn:
        c = conn.cursor()
        try:
            cls_row = c.execute(
                "SELECT max_capacity, status, class_name FROM CLASS_SCHEDULE WHERE class_id = ?",
                (req.class_id,),
            ).fetchone()
            if not cls_row:
                raise HTTPException(status_code=404, detail="Scheduled class session not found.")
            if cls_row["status"] == "CANCELLED":
                raise HTTPException(
                    status_code=400,
                    detail=f"Class '{cls_row['class_name']}' is CANCELLED and cannot be booked.",
                )

            booked = c.execute(
                "SELECT COUNT(*) FROM BOOKING WHERE class_id = ? AND booking_status = 'CONFIRMED'",
                (req.class_id,),
            ).fetchone()[0]
            if booked >= cls_row["max_capacity"]:
                raise HTTPException(status_code=400, detail="INSUFFICIENT_SLOTS: Class capacity reached.")

            duplicate = c.execute(
                "SELECT 1 FROM BOOKING WHERE member_id = ? AND class_id = ? AND booking_status = 'CONFIRMED'",
                (req.member_id, req.class_id),
            ).fetchone()
            if duplicate:
                raise HTTPException(status_code=400, detail="DUPLICATE_BOOKING: Member already booked for this session.")

            new_bid = c.execute("SELECT COALESCE(MAX(booking_id), 1300) + 1 FROM BOOKING").fetchone()[0]
            c.execute(
                """
                INSERT INTO BOOKING (booking_id, member_id, class_id, booking_date, booking_status)
                VALUES (?, ?, ?, CURRENT_TIMESTAMP, 'CONFIRMED')
                """,
                (new_bid, req.member_id, req.class_id),
            )
            conn.commit()
            return {
                "status": "success",
                "booking_id": new_bid,
                "message": f"Seat reserved! Booking #{new_bid} confirmed for '{cls_row['class_name']}'.",
            }
        except HTTPException:
            conn.rollback()
            raise
        except sqlite3.IntegrityError as ie:
            conn.rollback()
            raise HTTPException(status_code=400, detail=f"Constraint error: {ie}")


def cancel_booking(req: BookingCancelRequest) -> dict[str, Any]:
    """Cancel a confirmed booking and return the slot to class capacity."""
    with db_session() as conn:
        c = conn.cursor()
        c.execute(
            "UPDATE BOOKING SET booking_status = 'CANCELLED' WHERE booking_id = ? AND booking_status != 'CANCELLED'",
            (req.booking_id,),
        )
        if c.rowcount == 0:
            raise HTTPException(status_code=404, detail="Active booking record not found or already cancelled.")
        conn.commit()
        return {"status": "success", "message": f"Booking #{req.booking_id} cancelled and seat restored."}


# ============================================================================
# Equipment, Trainers, Reviews & Billing
# ============================================================================
def list_equipment() -> list[dict[str, Any]]:
    with db_session() as conn:
        rows = conn.execute(
            """
            SELECT e.equipment_id, e.equipment_name, e.category, b.branch_name, v.vendor_name,
                   e.quantity, e.condition_status, e.last_serviced_date
            FROM BRANCH_EQUIPMENT e
            JOIN GYM_BRANCH b ON e.branch_id = b.branch_id
            JOIN EQUIPMENT_VENDOR v ON e.vendor_id = v.vendor_id
            ORDER BY e.equipment_id ASC
            """
        ).fetchall()
        return rows_to_dicts(rows)


def update_equipment_status(req: EquipmentStatusUpdateRequest) -> dict[str, Any]:
    with db_session() as conn:
        c = conn.cursor()
        c.execute(
            """
            UPDATE BRANCH_EQUIPMENT
            SET condition_status = ?, last_serviced_date = DATE('now')
            WHERE equipment_id = ?
            """,
            (req.condition_status, req.equipment_id),
        )
        if c.rowcount == 0:
            raise HTTPException(status_code=404, detail="Equipment item not found.")
        conn.commit()
        return {"status": "success", "message": f"Equipment #{req.equipment_id} set to {req.condition_status}."}


def list_trainers() -> list[dict[str, Any]]:
    with db_session() as conn:
        rows = conn.execute(
            """
            SELECT t.trainer_id, t.full_name, t.specialization, t.hourly_rate, t.availability_status,
                   b.branch_name, COALESCE(ROUND(AVG(r.rating), 1), 5.0) AS avg_rating,
                   COUNT(r.review_id) AS total_reviews
            FROM TRAINER t
            JOIN GYM_BRANCH b ON t.branch_id = b.branch_id
            LEFT JOIN TRAINER_REVIEW r ON t.trainer_id = r.trainer_id
            GROUP BY t.trainer_id
            ORDER BY avg_rating DESC, t.trainer_id ASC
            """
        ).fetchall()
        return rows_to_dicts(rows)


def list_reviews() -> list[dict[str, Any]]:
    with db_session() as conn:
        rows = conn.execute(
            """
            SELECT r.review_id, m.full_name AS member_name, t.full_name AS trainer_name,
                   r.rating, r.comments, r.review_date
            FROM TRAINER_REVIEW r
            JOIN MEMBER m ON r.member_id = m.member_id
            JOIN TRAINER t ON r.trainer_id = t.trainer_id
            ORDER BY r.review_id DESC
            """
        ).fetchall()
        return rows_to_dicts(rows)


def create_review(req: ReviewCreateRequest) -> dict[str, Any]:
    with db_session() as conn:
        c = conn.cursor()
        try:
            new_rid = c.execute("SELECT COALESCE(MAX(review_id), 1800) + 1 FROM TRAINER_REVIEW").fetchone()[0]
            c.execute(
                """
                INSERT INTO TRAINER_REVIEW (review_id, member_id, trainer_id, rating, comments, review_date)
                VALUES (?, ?, ?, ?, ?, DATE('now'))
                """,
                (new_rid, req.member_id, req.trainer_id, req.rating, req.comments.strip()),
            )
            conn.commit()
            return {"status": "success", "review_id": new_rid, "message": "Trainer evaluation recorded."}
        except sqlite3.IntegrityError as ie:
            conn.rollback()
            raise HTTPException(status_code=400, detail=f"Constraint violation: {ie}")


def list_invoices() -> list[dict[str, Any]]:
    with db_session() as conn:
        rows = conn.execute(
            """
            SELECT i.invoice_id, i.invoice_number, i.invoice_date, i.tax_rate_percent,
                   i.tax_amount, i.final_total, p.payment_id, p.amount AS payment_amount,
                   p.payment_mode, p.payment_status, m.full_name AS member_name, s.subscription_id
            FROM INVOICE i
            JOIN PAYMENT p ON i.payment_id = p.payment_id
            JOIN MEMBER_SUBSCRIPTION s ON p.subscription_id = s.subscription_id
            JOIN MEMBER m ON s.member_id = m.member_id
            ORDER BY i.invoice_id DESC
            """
        ).fetchall()
        return rows_to_dicts(rows)


def list_refunds() -> list[dict[str, Any]]:
    with db_session() as conn:
        rows = conn.execute(
            """
            SELECT r.refund_id, r.payment_id, r.refund_amount, r.refund_reason,
                   r.refund_status, r.refund_date, m.full_name AS member_name
            FROM REFUND r
            JOIN PAYMENT p ON r.payment_id = p.payment_id
            JOIN MEMBER_SUBSCRIPTION s ON p.subscription_id = s.subscription_id
            JOIN MEMBER m ON s.member_id = m.member_id
            ORDER BY r.refund_id DESC
            """
        ).fetchall()
        return rows_to_dicts(rows)


def create_refund(req: RefundCreateRequest) -> dict[str, Any]:
    with db_session() as conn:
        c = conn.cursor()
        pay = c.execute(
            "SELECT amount FROM PAYMENT WHERE payment_id = ?", (req.payment_id,)
        ).fetchone()
        if not pay:
            raise HTTPException(status_code=404, detail="Referenced payment ID not found.")
        already_refunded = c.execute(
            "SELECT COALESCE(SUM(refund_amount), 0) FROM REFUND WHERE payment_id = ? AND refund_status != 'REJECTED'",
            (req.payment_id,),
        ).fetchone()[0]
        if already_refunded + req.refund_amount > float(pay["amount"]) * 1.18 + 0.01:
            raise HTTPException(
                status_code=400,
                detail=f"Refund exceeds settled payment amount (already refunded INR {already_refunded:,.2f}).",
            )

        new_ref_id = c.execute("SELECT COALESCE(MAX(refund_id), 2100) + 1 FROM REFUND").fetchone()[0]
        c.execute(
            """
            INSERT INTO REFUND (refund_id, payment_id, refund_amount, refund_reason, refund_status, refund_date)
            VALUES (?, ?, ?, ?, 'PROCESSED', CURRENT_TIMESTAMP)
            """,
            (new_ref_id, req.payment_id, req.refund_amount, req.refund_reason.strip()),
        )
        conn.commit()
        return {
            "status": "success",
            "refund_id": new_ref_id,
            "message": f"Refund #{new_ref_id} (INR {req.refund_amount:,.2f}) processed.",
        }


# ============================================================================
# Attendance Logs, JSON Diet Plans (Task 10) & XML XPath (Task 11)
# ============================================================================
def list_attendance() -> list[dict[str, Any]]:
    with db_session() as conn:
        rows = conn.execute(
            """
            SELECT a.log_id, a.member_id, m.full_name AS member_name, b.branch_name,
                   a.check_in_time, a.check_out_time
            FROM ATTENDANCE_LOG a
            JOIN MEMBER m ON a.member_id = m.member_id
            JOIN GYM_BRANCH b ON a.branch_id = b.branch_id
            ORDER BY a.log_id DESC
            LIMIT 20
            """
        ).fetchall()
        return rows_to_dicts(rows)


def member_check_in(req: AttendanceActionRequest) -> dict[str, Any]:
    with db_session() as conn:
        c = conn.cursor()
        open_visit = c.execute(
            "SELECT log_id FROM ATTENDANCE_LOG WHERE member_id = ? AND check_out_time IS NULL",
            (req.member_id,),
        ).fetchone()
        if open_visit:
            raise HTTPException(
                status_code=400,
                detail=f"Member #{req.member_id} is already checked in (Visit #{open_visit['log_id']}). Check out first.",
            )

        new_log_id = c.execute("SELECT COALESCE(MAX(log_id), 2000) + 1 FROM ATTENDANCE_LOG").fetchone()[0]
        c.execute(
            """
            INSERT INTO ATTENDANCE_LOG (log_id, member_id, branch_id, check_in_time, check_out_time)
            VALUES (?, ?, ?, CURRENT_TIMESTAMP, NULL)
            """,
            (new_log_id, req.member_id, req.branch_id),
        )
        conn.commit()
        return {"status": "success", "log_id": new_log_id, "message": f"Checked in member #{req.member_id} (Visit #{new_log_id})."}


def member_check_out(log_id: int) -> dict[str, Any]:
    with db_session() as conn:
        c = conn.cursor()
        c.execute(
            "UPDATE ATTENDANCE_LOG SET check_out_time = CURRENT_TIMESTAMP WHERE log_id = ? AND check_out_time IS NULL",
            (log_id,),
        )
        if c.rowcount == 0:
            raise HTTPException(status_code=404, detail="Open visit record not found.")
        conn.commit()
        return {"status": "success", "message": f"Checked out visit #{log_id}."}


def list_diet_plans() -> list[dict[str, Any]]:
    with db_session() as conn:
        rows = conn.execute(
            """
            SELECT d.diet_id, d.member_id, m.full_name AS member_name, d.plan_name, d.daily_calories,
                   json_extract(d.nutrition_spec_json, '$.diet_type') AS diet_type,
                   json_extract(d.nutrition_spec_json, '$.macros.protein_grams') AS protein_grams,
                   json_extract(d.nutrition_spec_json, '$.macros.carbs_grams') AS carbs_grams,
                   json_extract(d.nutrition_spec_json, '$.macros.fats_grams') AS fats_grams,
                   json_extract(d.nutrition_spec_json, '$.hydration_liters') AS hydration_liters,
                   d.nutrition_spec_json
            FROM MEMBER_DIET_PLAN d
            JOIN MEMBER m ON d.member_id = m.member_id
            ORDER BY d.diet_id ASC
            """
        ).fetchall()
        plans = []
        for r in rows:
            item = dict(r)
            try:
                item["nutrition_spec"] = json.loads(item["nutrition_spec_json"])
            except json.JSONDecodeError:
                item["nutrition_spec"] = {}
            plans.append(item)
        return plans


def update_diet_json_in_place(req: DietJsonUpdateRequest) -> dict[str, Any]:
    """Task 10: Perform partial in-place JSON update using SQLite json_set()."""
    with db_session() as conn:
        c = conn.cursor()
        c.execute(
            """
            UPDATE MEMBER_DIET_PLAN
            SET nutrition_spec_json = json_set(
                nutrition_spec_json,
                '$.hydration_liters', ?,
                '$.macros.protein_grams', ?
            )
            WHERE diet_id = ?
            """,
            (req.hydration_liters, req.protein_grams, req.diet_id),
        )
        if c.rowcount == 0:
            raise HTTPException(status_code=404, detail=f"Diet plan #{req.diet_id} not found.")
        conn.commit()
        return {
            "status": "success",
            "message": f"Executed SQL json_set() in-place update on Diet #{req.diet_id} (Protein={req.protein_grams}g, Water={req.hydration_liters}L).",
        }


def list_xml_orders() -> list[dict[str, Any]]:
    with db_session() as conn:
        rows = conn.execute(
            """
            SELECT x.xml_doc_id, x.order_ref, x.member_id, m.full_name AS member_name,
                   x.schema_type, x.xml_payload, x.created_at
            FROM XML_ORDER_STORE x
            JOIN MEMBER m ON x.member_id = m.member_id
            ORDER BY x.xml_doc_id ASC
            """
        ).fetchall()
        return rows_to_dicts(rows)


def run_xml_xpath(req: XmlXPathQueryRequest) -> dict[str, Any]:
    """Task 11: Execute XPath expression against stored XML order documents."""
    with db_session() as conn:
        row = conn.execute(
            "SELECT order_ref, xml_payload FROM XML_ORDER_STORE WHERE xml_doc_id = ?",
            (req.xml_doc_id,),
        ).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail=f"XML document #{req.xml_doc_id} not found.")

    try:
        root = ET.fromstring(row["xml_payload"])
        expr = req.xpath.strip()
        # Normalize leading // or /SubscriptionOrder/ for Python ElementTree XPath subset
        if expr.startswith("/SubscriptionOrder/"):
            expr = "./" + expr[len("/SubscriptionOrder/"):]
        elif expr.startswith("/") and not expr.startswith("//"):
            expr = "." + expr
        elif expr.startswith("//"):
            expr = "." + expr

        matches = root.findall(expr)
        formatted_matches = []
        for m in matches:
            text_val = (m.text or "").strip()
            children = {ch.tag: (ch.text or "").strip() for ch in list(m)}
            formatted_matches.append(
                {
                    "tag": m.tag,
                    "attributes": dict(m.attrib),
                    "text": text_val,
                    "children": children,
                }
            )
        return {
            "status": "success",
            "order_ref": row["order_ref"],
            "xpath": req.xpath,
            "match_count": len(formatted_matches),
            "matches": formatted_matches,
        }
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"XPath evaluation error: {exc}")


# ============================================================================
# ADBMS Support Registry & Dynamic SQL Console
# ============================================================================
def list_support_files() -> list[dict[str, Any]]:
    with db_session() as conn:
        rows = conn.execute(
            "SELECT * FROM new_fittrack_adbms_support_file ORDER BY deliverable_no ASC, file_id ASC;"
        ).fetchall()
        return rows_to_dicts(rows)


def _split_sql_statements(sql_text: str) -> list[str]:
    """Split multi-statement SQL outside string literals and line/block comments."""
    stmts: list[str] = []
    cur: list[str] = []
    i = 0
    n = len(sql_text)
    in_single = False
    in_double = False
    in_line_comment = False
    in_block_comment = False
    while i < n:
        ch = sql_text[i]
        nxt = sql_text[i + 1] if i + 1 < n else ""
        if in_line_comment:
            cur.append(ch)
            if ch == "\n":
                in_line_comment = False
        elif in_block_comment:
            cur.append(ch)
            if ch == "*" and nxt == "/":
                cur.append(nxt)
                i += 1
                in_block_comment = False
        elif in_single:
            cur.append(ch)
            if ch == "'" and nxt == "'":
                cur.append(nxt)
                i += 1
            elif ch == "'":
                in_single = False
        elif in_double:
            cur.append(ch)
            if ch == '"':
                in_double = False
        else:
            if ch == "-" and nxt == "-":
                in_line_comment = True
                cur.append(ch)
            elif ch == "/" and nxt == "*":
                in_block_comment = True
                cur.append(ch)
            elif ch == "'":
                in_single = True
                cur.append(ch)
            elif ch == '"':
                in_double = True
                cur.append(ch)
            elif ch == ";":
                s = "".join(cur).strip()
                if s:
                    stmts.append(s)
                cur = []
            else:
                cur.append(ch)
        i += 1
    tail = "".join(cur).strip()
    if tail:
        stmts.append(tail)
    return stmts


def execute_sql_query(sql_text: str) -> dict[str, Any]:
    """Execute single or multi-statement SQL against fittrack.db cleanly and return timing + structured rows."""
    cleaned = sql_text.strip()
    if not cleaned:
        raise HTTPException(status_code=400, detail="SQL query cannot be empty.")

    with db_session() as conn:
        c = conn.cursor()
        started = time.perf_counter()
        try:
            try:
                c.execute(cleaned)
                last_desc = c.description
                last_rows = [list(r) for r in c.fetchall()] if last_desc else []
                total_affected = max(0, c.rowcount) if not last_desc else len(last_rows)
            except sqlite3.ProgrammingError as pe:
                if "one statement" not in str(pe).lower():
                    raise
                stmts = _split_sql_statements(cleaned)
                last_desc = None
                last_rows = []
                total_affected = 0
                for stmt in stmts:
                    c.execute(stmt)
                    if c.description:
                        last_desc = c.description
                        last_rows = [list(r) for r in c.fetchall()]
                    elif c.rowcount and c.rowcount > 0:
                        total_affected += c.rowcount

            elapsed_ms = round((time.perf_counter() - started) * 1000, 2)
            conn.commit()
            if last_desc:
                columns = [col[0] for col in last_desc]
                return {
                    "status": "success",
                    "columns": columns,
                    "rows": last_rows,
                    "row_count": len(last_rows),
                    "elapsed_ms": elapsed_ms,
                }
            return {
                "status": "success",
                "columns": ["Execution Result"],
                "rows": [[f"Statements committed cleanly. Rows affected: {total_affected}"]],
                "row_count": total_affected,
                "elapsed_ms": elapsed_ms,
            }
        except Exception as exc:
            conn.rollback()
            return {
                "status": "error",
                "message": str(exc),
                "elapsed_ms": round((time.perf_counter() - started) * 1000, 2),
            }
