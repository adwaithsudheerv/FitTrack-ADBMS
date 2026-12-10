"""
FitTrack Database Initializer & Bootloader.
Builds and verifies the SQLite database directly from the canonical SQL,
JSON, and XML deliverable scripts so the application runs with zero external setup.
"""

import os
import sqlite3
from pathlib import Path

BASE_APP_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = BASE_APP_DIR.parent

DB_PATH = BASE_APP_DIR / "fittrack.db"
DDL_PATH = PROJECT_ROOT / "02_Database_Scripts" / "schema_ddl.sql"
DML_PATH = PROJECT_ROOT / "02_Database_Scripts" / "mock_data_dml.sql"
TASK10_SQL_PATH = PROJECT_ROOT / "04_JSON_and_XML" / "task_10_json_operations.sql"
XML_ORDER_PATH = PROJECT_ROOT / "04_JSON_and_XML" / "member_order.xml"


def _extract_diet_inserts(sql_path: Path) -> list[str]:
    """Extract multi-line INSERT statements for MEMBER_DIET_PLAN from Task 10 SQL."""
    if not sql_path.exists():
        return []
    inserts: list[str] = []
    current: list[str] = []
    capturing = False
    for line in sql_path.read_text(encoding="utf-8").splitlines(keepends=True):
        if "INSERT INTO MEMBER_DIET_PLAN" in line:
            capturing = True
        if capturing:
            current.append(line)
            if line.strip().endswith(";"):
                inserts.append("".join(current))
                current = []
                capturing = False
    return inserts


def _seed_xml_orders(cursor: sqlite3.Cursor) -> None:
    """Seed Task 11 XML documents into XML_ORDER_STORE for DB-backed XPath queries."""
    if XML_ORDER_PATH.exists():
        primary_xml = XML_ORDER_PATH.read_text(encoding="utf-8")
        cursor.execute(
            """
            INSERT OR IGNORE INTO XML_ORDER_STORE (xml_doc_id, order_ref, member_id, xml_payload, schema_type)
            VALUES (?, ?, ?, ?, ?)
            """,
            (1, "SO-2026-9001", 301, primary_xml, "XSD_VALIDATED"),
        )

    secondary_xml = """<?xml version="1.0" encoding="UTF-8"?>
<SubscriptionOrder orderId="SO-2026-9002" status="CONFIRMED">
    <OrderDate>2026-11-18</OrderDate>
    <Member id="302">
        <FullName>Priya Patel</FullName>
        <Email>priya.patel@example.com</Email>
        <Phone>+91-9876500002</Phone>
        <HomeBranch branchId="101">FitTrack Elite - Indiranagar</HomeBranch>
    </Member>
    <SubscriptionDetails>
        <PlanId>707</PlanId>
        <PlanName>All-Access Black Diamond Annual</PlanName>
        <Category>Strength &amp; Hypertrophy</Category>
        <DurationMonths>12</DurationMonths>
        <StartDate>2026-11-18</StartDate>
        <EndDate>2027-11-17</EndDate>
    </SubscriptionDetails>
    <Items>
        <Item itemId="1511">
            <ItemName>Black Diamond All-Access Annual Pass</ItemName>
            <Quantity>1</Quantity>
            <UnitPrice currency="INR">38000.00</UnitPrice>
        </Item>
        <Item itemId="1512">
            <ItemName>Biometric Body Composition Scan Pack</ItemName>
            <Quantity>2</Quantity>
            <UnitPrice currency="INR">1500.00</UnitPrice>
        </Item>
    </Items>
    <PricingSummary>
        <Subtotal currency="INR">41000.00</Subtotal>
        <DiscountApplied coupon="FITFIRST10" percentage="10">4100.00</DiscountApplied>
        <TaxableAmount currency="INR">36900.00</TaxableAmount>
        <TaxRate percent="18.0">6642.00</TaxRate>
        <FinalTotal currency="INR">43542.00</FinalTotal>
    </PricingSummary>
    <PaymentTransaction mode="CREDIT_CARD" status="SUCCESS">
        <TxnId>TXN-CC-774411220</TxnId>
        <Timestamp>2026-11-18T14:22:10</Timestamp>
    </PaymentTransaction>
</SubscriptionOrder>"""
    cursor.execute(
        """
        INSERT OR IGNORE INTO XML_ORDER_STORE (xml_doc_id, order_ref, member_id, xml_payload, schema_type)
        VALUES (?, ?, ?, ?, ?)
        """,
        (2, "SO-2026-9002", 302, secondary_xml, "DTD_VALIDATED"),
    )


def init_database(db_path: Path | str | None = None) -> Path:
    """Create and seed a fresh FitTrack SQLite database from all canonical SQL/XML assets."""
    target_path = Path(db_path) if db_path else DB_PATH
    if target_path.exists():
        try:
            target_path.unlink()
        except OSError:
            pass

    conn = sqlite3.connect(str(target_path))
    try:
        cursor = conn.cursor()
        cursor.execute("PRAGMA foreign_keys = ON;")

        ddl_script = DDL_PATH.read_text(encoding="utf-8")
        cursor.executescript(ddl_script)

        dml_script = DML_PATH.read_text(encoding="utf-8")
        cursor.executescript(dml_script)

        for stmt in _extract_diet_inserts(TASK10_SQL_PATH):
            cursor.execute(stmt)

        _seed_xml_orders(cursor)
        conn.commit()
    finally:
        conn.close()

    print(f"FitTrack database successfully initialized at: {target_path}")
    return target_path


def ensure_database_ready(db_path: Path | str | None = None) -> Path:
    """Verify required tables exist and auto-initialize if database is absent or incomplete."""
    target_path = Path(db_path) if db_path else DB_PATH
    if not target_path.exists():
        return init_database(target_path)

    required_tables = {
        "MEMBER",
        "MEMBERSHIP_PLAN",
        "CLASS_SCHEDULE",
        "MEMBER_DIET_PLAN",
        "XML_ORDER_STORE",
        "new_fittrack_adbms_support_file",
        "BRANCH_SPATIAL_COORDS",
        "ECA_AUDIT_LOG",
    }
    conn = sqlite3.connect(str(target_path))
    try:
        existing = {
            row[0]
            for row in conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table'"
            ).fetchall()
        }
        if not required_tables.issubset(existing):
            conn.close()
            return init_database(target_path)

        support_count = conn.execute(
            "SELECT COUNT(*) FROM new_fittrack_adbms_support_file"
        ).fetchone()[0]
        if support_count == 0:
            conn.close()
            return init_database(target_path)
    finally:
        try:
            conn.close()
        except Exception:
            pass

    return target_path


if __name__ == "__main__":
    init_database()
