"""
FitTrack: Smart Gym Management System
Comprehensive Automated Test Suite (Database Integrity + End-to-End API Integration).
Re-initializes a clean database and verifies all 12 ADBMS Syllabus Tasks and 9 Deliverables.
"""

import os
import sqlite3
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

from fastapi.testclient import TestClient

ROOT_DIR = Path(__file__).resolve().parent.parent
APP_DIR = ROOT_DIR / "05_Web_Application"
XML_PATH = ROOT_DIR / "04_JSON_and_XML" / "member_order.xml"

if str(APP_DIR) not in sys.path:
    sys.path.insert(0, str(APP_DIR))

from db_init import init_database  # noqa: E402
from app import app  # noqa: E402


def run_all_tests() -> None:
    print("=" * 80)
    print("FITTRACK ENTERPRISE ADBMS & FULL-STACK TEST SUITE")
    print("=" * 80)

    db_path = init_database()
    conn = sqlite3.connect(str(db_path))
    conn.execute("PRAGMA foreign_keys = ON;")
    c = conn.cursor()

    passed = 0
    failed = 0

    def assert_test(test_id: str, desc: str, condition: bool, detail: str = "") -> None:
        nonlocal passed, failed
        if condition:
            passed += 1
            print(f"[{test_id}] PASS: {desc} {detail}")
        else:
            failed += 1
            print(f"[{test_id}] FAIL: {desc} {detail}")

    # --- PART 1: RELATIONAL INTEGRITY & SYLLABUS SQL TESTS ---
    try:
        c.execute(
            "INSERT INTO MEMBER VALUES (301, 101, 1, 'Dup Member', 'dup@test.com', '+91-0000000000', 'pwd', '2026-01-01', 'MEMBER');"
        )
        assert_test("TC-01", "Primary Key duplicate rejection", False)
    except sqlite3.IntegrityError:
        conn.rollback()
        assert_test("TC-01", "Primary Key duplicate rejection", True, "(PK enforced)")

    try:
        c.execute(
            "INSERT INTO MEMBER VALUES (399, 101, 1, 'Dup Email', 'rahul.sharma@example.com', '+91-9999999999', 'pwd', '2026-01-01', 'MEMBER');"
        )
        assert_test("TC-02", "Unique email constraint rejection", False)
    except sqlite3.IntegrityError:
        conn.rollback()
        assert_test("TC-02", "Unique email constraint rejection", True, "(UNIQUE enforced)")

    try:
        c.execute(
            "INSERT INTO MEMBER VALUES (398, 9999, 1, 'Bad FK', 'fk@test.com', '+91-9999999998', 'pwd', '2026-01-01', 'MEMBER');"
        )
        assert_test("TC-03", "Foreign Key referential integrity rejection", False)
    except sqlite3.IntegrityError:
        conn.rollback()
        assert_test("TC-03", "Foreign Key referential integrity rejection", True, "(FK enforced)")

    try:
        c.execute(
            "INSERT INTO MEMBERSHIP_PLAN VALUES (799, 601, 'Negative Plan', 1, -500, 'invalid');"
        )
        assert_test("TC-04", "CHECK constraint on negative plan price", False)
    except sqlite3.IntegrityError:
        conn.rollback()
        assert_test("TC-04", "CHECK constraint on negative plan price", True, "(base_price >= 0 enforced)")

    try:
        conn.execute("BEGIN TRANSACTION;")
        c.execute(
            "INSERT INTO MEMBER_SUBSCRIPTION VALUES (1498, 303, 701, 101, '2026-11-20', '2027-11-19', 28000.0, 'ACTIVE');"
        )
        conn.rollback()
        row = c.execute("SELECT 1 FROM MEMBER_SUBSCRIPTION WHERE subscription_id = 1498").fetchone()
        assert_test("TC-05", "TCL ROLLBACK safety verification", row is None)
    except Exception as exc:
        assert_test("TC-05", "TCL ROLLBACK safety verification", False, str(exc))

    nested_rows = c.execute(
        "SELECT plan_id FROM MEMBERSHIP_PLAN WHERE base_price > (SELECT AVG(base_price) FROM MEMBERSHIP_PLAN)"
    ).fetchall()
    assert_test("TC-06", "Task 2: Nested Subquery (Price > AVG)", len(nested_rows) > 0, f"({len(nested_rows)} plans)")

    corr_rows = c.execute(
        """
        SELECT b.booking_id FROM BOOKING b
        WHERE b.booking_date = (SELECT MAX(sb.booking_date) FROM BOOKING sb WHERE sb.member_id = b.member_id)
        """
    ).fetchall()
    assert_test("TC-07", "Task 2: Correlated Subquery (Latest Booking)", len(corr_rows) >= 8, f"({len(corr_rows)} rows)")

    rec_rows = c.execute(
        """
        WITH RECURSIVE Tree AS (
            SELECT category_id, category_name, 1 AS lvl FROM PLAN_CATEGORY WHERE parent_category_id IS NULL
            UNION ALL
            SELECT pc.category_id, pc.category_name, t.lvl + 1 FROM PLAN_CATEGORY pc JOIN Tree t ON pc.parent_category_id = t.category_id
        ) SELECT * FROM Tree
        """
    ).fetchall()
    assert_test("TC-08", "Task 4: Recursive Category Hierarchy CTE", len(rec_rows) == 10)

    view_rows = c.execute("SELECT * FROM Member_Subscription_View").fetchall()
    assert_test("TC-09", "Task 5: Relational View (Member_Subscription_View)", len(view_rows) >= 10)

    tree = ET.parse(str(XML_PATH))
    high_items = [i for i in tree.getroot().findall(".//Item") if float(i.find("UnitPrice").text) >= 5000]
    assert_test("TC-10", "Task 11: XML File Parsing & XPath Predicate", len(high_items) == 2, f"({len(high_items)} high-value items)")
    conn.close()

    # --- PART 2: LIVE FASTAPI END-TO-END DYNAMIC WORKFLOW TESTS ---
    client = TestClient(app)

    res = client.get("/api/health")
    assert_test("API-01", "Health check endpoint", res.status_code == 200 and res.json()["status"] == "healthy")

    res = client.get("/")
    assert_test("API-02", "Modular HTML shell served", res.status_code == 200 and "/static/js/app.js" in res.text)

    res = client.get("/api/branches")
    assert_test("API-03", "All 10 Gym Branches fetched dynamically", res.status_code == 200 and len(res.json()) == 10)

    # Dynamic Member Registration + BMI Profile Update
    res = client.post(
        "/api/members",
        json={
            "full_name": "Kiran Deshmukh",
            "email": "kiran.deshmukh@fittrack.test",
            "phone": "+91-9898001122",
            "branch_id": 103,
            "height_cm": 180.0,
            "weight_kg": 81.0,
            "fitness_goal": "strength",
        },
    )
    assert_test("API-04", "Dynamic Member Enrollment (parameterized SQL + Cart)", res.status_code == 200)
    new_member_id = res.json()["member_id"]

    res = client.put(
        f"/api/members/{new_member_id}/profile",
        json={
            "height_cm": 180.0,
            "weight_kg": 77.5,
            "emergency_contact": "+91-9898001199",
            "fitness_goal": "athletic_conditioning",
        },
    )
    assert_test("API-05", "ORDBMS BMI & Medical JSON Profile Update", res.status_code == 200 and res.json()["calculated_bmi"] == 23.9)

    # Dynamic DB Coupon Validation (Expired coupon rejected, active accepted)
    res_exp = client.post("/api/coupons/validate", json={"coupon_code": "DIWALI25", "base_amount": 28000})
    assert_test("API-06", "DB Coupon Expiry Enforcement (DIWALI25)", res_exp.status_code == 400)

    res_ok = client.post("/api/coupons/validate", json={"coupon_code": "ANNUALGOLD20", "base_amount": 28000})
    assert_test("API-07", "DB Coupon Validation (ANNUALGOLD20 = 20%)", res_ok.status_code == 200 and res_ok.json()["discount_amount"] == 5600.0)

    # Cart Workflow: Add Item -> Checkout Cart Atomically
    res_add = client.post("/api/cart/items", json={"member_id": new_member_id, "plan_id": 701, "quantity": 1})
    assert_test("API-08", "Shopping Cart Add Item", res_add.status_code == 200)

    res_co = client.post(
        "/api/cart/checkout",
        json={"member_id": new_member_id, "branch_id": 103, "payment_mode": "UPI", "coupon_code": "ANNUALGOLD20"},
    )
    assert_test("API-09", "Atomic Cart Checkout + SUBSCRIPTION_COUPON + GST Invoice", res_co.status_code == 200 and res_co.json()["amount_paid"] == 26432.0)

    # Class Booking, Duplicate Prevention, Cancellation & Seat Restoration
    res_bk = client.post("/api/book", json={"member_id": new_member_id, "class_id": 1204})
    assert_test("API-10", "Class Seat Reservation", res_bk.status_code == 200)
    booking_id = res_bk.json()["booking_id"]

    res_dup = client.post("/api/book", json={"member_id": new_member_id, "class_id": 1204})
    assert_test("API-11", "Duplicate Booking Exception Caught", res_dup.status_code == 400)

    res_can = client.post("/api/bookings/cancel", json={"booking_id": booking_id})
    assert_test("API-12", "Booking Cancellation & Seat Restoration", res_can.status_code == 200)

    # Turnstile Attendance Check-In & Check-Out
    res_in = client.post("/api/attendance/checkin", json={"member_id": new_member_id, "branch_id": 103})
    assert_test("API-13", "Attendance Turnstile Check-In", res_in.status_code == 200)
    log_id = res_in.json()["log_id"]

    res_out = client.post(f"/api/attendance/{log_id}/checkout", json={})
    assert_test("API-14", "Attendance Turnstile Check-Out", res_out.status_code == 200)

    # Task 10 Live JSON json_set + Task 11 DB XML XPath
    res_json = client.post("/api/diet-plans/update-json", json={"diet_id": 5001, "hydration_liters": 4.2, "protein_grams": 210})
    assert_test("API-15", "Task 10 Live SQL json_set() Update", res_json.status_code == 200)

    res_xml = client.post("/api/xml-orders/xpath", json={"xml_doc_id": 1, "xpath": ".//Item"})
    assert_test("API-16", "Task 11 DB XML XPath Evaluation", res_xml.status_code == 200 and res_xml.json()["match_count"] == 3)

    # Deliverables Registry & Live SQL Runner
    res_sup = client.post("/api/adbms/run_query", json={"sql": "SELECT * FROM new_fittrack_adbms_support_file;"})
    assert_test("API-17", "SELECT * FROM new_fittrack_adbms_support_file", res_sup.status_code == 200 and res_sup.json()["row_count"] == 13)

    # Restore fresh clean seed state after API mutation tests
    init_database()

    total = passed + failed
    print("=" * 80)
    print(f"TEST SUMMARY: {passed} / {total} PASSED ({(passed / total) * 100:.1f}% Success Rate)")
    print("=" * 80)
    if failed > 0:
        sys.exit(1)


if __name__ == "__main__":
    run_all_tests()
