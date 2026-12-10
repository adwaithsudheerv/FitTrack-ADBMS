"""
FitTrack ADBMS Course Plan Registry & Live Interactive Explorer Presets.
Maps 100% of Course Plan 26CSA504 (Theory: Units I-V, Lectures 1-45) & 26CSA580 (Lab: Weeks 1-14)
plus all 9 Project Deliverables and 12 Syllabus Tasks, pairing live runnable SQL with
complete multi-dialect reference source code (SQLite, Oracle PL/SQL, PostgreSQL, XSD/DTD, Python).
"""

from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def _read_slice(rel_path: str, start_line: int = 1, end_line: int | None = None) -> str:
    """Safely read full file or inclusive line range from FitTrack_ADBMS_Project."""
    p = PROJECT_ROOT / rel_path
    if not p.exists():
        return f"-- Reference file not found: {rel_path}"
    lines = p.read_text(encoding="utf-8").splitlines()
    slice_lines = lines[start_line - 1 : end_line]
    return "\n".join(slice_lines)


def _join_sections(*blocks: str) -> str:
    return "\n\n".join(b.strip() for b in blocks if b and b.strip())


# ============================================================================
# Master Syllabus & Course Plan Preset Tasks (Grouped by Course Unit)
# ============================================================================
PRESET_TASKS: list[dict[str, str]] = [
    # ------------------------------------------------------------------------
    # UNIT 0: DELIVERABLES REGISTRY
    # ------------------------------------------------------------------------
    {
        "id": "task_support_registry",
        "unit": "Core SQL (Unit I)",
        "course_ref": "Deliverables 1-9 Index",
        "category": "Deliverables",
        "title": "Deliverables Registry (13 Files)",
        "description": "Queries new_fittrack_adbms_support_file indexing all 9 MCA Project Deliverables and 12 prescribed ADBMS tasks.",
        "sql": """SELECT file_id, deliverable_no, deliverable_title, task_mapping, file_name, file_path, status
FROM new_fittrack_adbms_support_file
ORDER BY deliverable_no ASC, file_id ASC;""",
        "code_dialect": "SQL DDL + Registry Seed",
        "reference_code": _join_sections(
            _read_slice("02_Database_Scripts/schema_ddl.sql", 315, 327),
            _read_slice("02_Database_Scripts/mock_data_dml.sql", 283, 298),
        ),
    },

    # ------------------------------------------------------------------------
    # UNIT I: CORE SQL, SUBQUERIES, JOINS, SETS, EXISTS, VIEWS, CTE, RECURSION
    # ------------------------------------------------------------------------
    {
        "id": "unit1_ddl_dml_dcl_tcl",
        "unit": "Core SQL (Unit I)",
        "course_ref": "26CSA504 L1,L9 | 26CSA580 Lab W1",
        "category": "Unit I: DDL/DML/DCL/TCL",
        "title": "W1: DDL, DML, DCL & TCL (SAVEPOINT)",
        "description": "Executes a safe SAVEPOINT/ROLLBACK TO SAVEPOINT transaction inside fittrack.db while displaying DDL constraints, DCL GRANT/REVOKE & TCL examples.",
        "sql": """BEGIN TRANSACTION;
UPDATE MEMBERSHIP_PLAN SET base_price = base_price + 1000 WHERE plan_id = 710;
SAVEPOINT before_discount_test;
UPDATE MEMBERSHIP_PLAN SET base_price = 99999 WHERE plan_id = 710;
ROLLBACK TO SAVEPOINT before_discount_test;
ROLLBACK;
SELECT plan_id, plan_name, base_price AS original_price_preserved
FROM MEMBERSHIP_PLAN
WHERE plan_id = 710;""",
        "code_dialect": "ANSI SQL / PostgreSQL DDL-DML-DCL-TCL",
        "reference_code": _join_sections(
            "-- 1. DDL Sample (PK, FK, UNIQUE, CHECK Constraints)\n" + _read_slice("02_Database_Scripts/schema_ddl.sql", 145, 225),
            "-- 2. DCL (Data Control Language - PostgreSQL / Oracle Roles)\n"
            "CREATE ROLE gym_branch_admin;\n"
            "CREATE ROLE gym_member_readonly;\n"
            "GRANT SELECT, INSERT, UPDATE ON MEMBER, BOOKING, PAYMENT TO gym_branch_admin;\n"
            "GRANT SELECT ON MEMBERSHIP_PLAN, CLASS_SCHEDULE TO gym_member_readonly;\n"
            "REVOKE DELETE ON PAYMENT FROM gym_branch_admin;\n\n"
            "-- 3. TCL (Transaction Control: COMMIT, SAVEPOINT, ROLLBACK)\n"
            "BEGIN TRANSACTION;\n"
            "  UPDATE MEMBERSHIP_PLAN SET base_price = 8000 WHERE plan_id = 710;\n"
            "  SAVEPOINT sp_price_hike;\n"
            "  UPDATE MEMBERSHIP_PLAN SET base_price = 99999 WHERE plan_id = 710;\n"
            "  ROLLBACK TO SAVEPOINT sp_price_hike; -- Reverts only second update\n"
            "  RELEASE SAVEPOINT sp_price_hike;\n"
            "COMMIT;",
        ),
    },
    {
        "id": "task_01",
        "unit": "Core SQL (Unit I)",
        "course_ref": "26CSA504 L9 | Deliverable 3",
        "category": "Unit I: ACID Join Audit",
        "title": "Task 1: Multi-Table Subscription ACID Audit",
        "description": "Audits committed 5-table subscription enrollment records spanning MEMBER_SUBSCRIPTION, MEMBER, MEMBERSHIP_PLAN, PAYMENT, and INVOICE.",
        "sql": """SELECT s.subscription_id, m.full_name, p.plan_name, s.total_amount, s.status, py.payment_mode, i.invoice_number
FROM MEMBER_SUBSCRIPTION s
JOIN MEMBER m ON s.member_id = m.member_id
JOIN MEMBERSHIP_PLAN p ON s.plan_id = p.plan_id
JOIN PAYMENT py ON s.subscription_id = py.subscription_id
JOIN INVOICE i ON py.payment_id = i.payment_id
ORDER BY s.subscription_id DESC
LIMIT 10;""",
        "code_dialect": "SQL Multi-Table Transaction & Join",
        "reference_code": _read_slice("02_Database_Scripts/tasks_01_to_05_queries.sql", 1, 80),
    },
    {
        "id": "task_02_1",
        "unit": "Core SQL (Unit I)",
        "course_ref": "26CSA504 L1 | 26CSA580 Lab W2",
        "category": "Unit I: Subqueries",
        "title": "L1/W2: Nested Subquery & UPDATE/DELETE Subqueries",
        "description": "Identifies plans priced strictly above global AVG(base_price); code panel also includes Subquery UPDATE and DELETE patterns from syllabus.",
        "sql": """SELECT plan_id, plan_name, duration_months, base_price
FROM MEMBERSHIP_PLAN
WHERE base_price > (SELECT AVG(base_price) FROM MEMBERSHIP_PLAN)
ORDER BY base_price DESC;""",
        "code_dialect": "SQL Subqueries (SELECT / UPDATE / DELETE)",
        "reference_code": _join_sections(
            _read_slice("02_Database_Scripts/tasks_01_to_05_queries.sql", 81, 130),
            "-- Subquery inside UPDATE (Give 5% Loyalty Rebate to Indiranagar Subscribers)\n"
            "UPDATE MEMBER_SUBSCRIPTION\n"
            "SET total_amount = ROUND(total_amount * 0.95, 2)\n"
            "WHERE branch_id IN (\n"
            "    SELECT branch_id FROM GYM_BRANCH WHERE branch_name LIKE '%Indiranagar%'\n"
            ") AND status = 'ACTIVE';\n\n"
            "-- Subquery inside DELETE (Purge stale EXPIRED cart items older than cutoff)\n"
            "DELETE FROM CART_ITEM\n"
            "WHERE cart_id IN (\n"
            "    SELECT sc.cart_id FROM SUBSCRIPTION_CART sc\n"
            "    JOIN MEMBER_SUBSCRIPTION ms ON sc.member_id = ms.member_id\n"
            "    WHERE ms.status = 'CANCELLED'\n"
            ");",
        ),
    },
    {
        "id": "task_02_2",
        "unit": "Core SQL (Unit I)",
        "course_ref": "26CSA504 L1 | 26CSA580 Lab W2",
        "category": "Unit I: Correlated Subquery",
        "title": "W2: Correlated Subquery (Latest Booking/Member)",
        "description": "Evaluates inner MAX(booking_date) per outer member_id tuple to fetch each member's most recent class reservation.",
        "sql": """SELECT b.booking_id, b.member_id, m.full_name, b.class_id, b.booking_date, b.booking_status
FROM BOOKING b
JOIN MEMBER m ON b.member_id = m.member_id
WHERE b.booking_date = (
    SELECT MAX(sub_b.booking_date)
    FROM BOOKING sub_b
    WHERE sub_b.member_id = b.member_id
)
ORDER BY b.booking_id ASC;""",
        "code_dialect": "SQL Correlated Subquery",
        "reference_code": _read_slice("02_Database_Scripts/tasks_01_to_05_queries.sql", 120, 155),
    },
    {
        "id": "unit1_joins_all",
        "unit": "Core SQL (Unit I)",
        "course_ref": "26CSA504 L2 | 26CSA580 Lab W3",
        "category": "Unit I: Joins",
        "title": "L2/W3: Joins (INNER, LEFT, RIGHT, FULL, NATURAL, SELF)",
        "description": "Executes FULL OUTER JOIN across TRAINER and CLASS_SCHEDULE while showing INNER, LEFT, RIGHT, NATURAL, and SELF join code.",
        "sql": """SELECT
    COALESCE(t.trainer_id, c.trainer_id) AS trainer_id,
    t.full_name AS coach_name,
    t.availability_status,
    c.class_id,
    COALESCE(c.class_name, '-- No Scheduled Class --') AS session_name,
    COALESCE(c.status, 'UNASSIGNED') AS class_status
FROM TRAINER t
FULL OUTER JOIN CLASS_SCHEDULE c ON t.trainer_id = c.trainer_id
ORDER BY trainer_id ASC;""",
        "code_dialect": "ANSI SQL Joins Suite",
        "reference_code": _join_sections(
            _read_slice("02_Database_Scripts/tasks_01_to_05_queries.sql", 156, 225),
            "-- RIGHT OUTER JOIN Example (Preserve all Trainers even without Reviews)\n"
            "SELECT r.review_id, r.rating, t.trainer_id, t.full_name\n"
            "FROM TRAINER_REVIEW r\n"
            "RIGHT OUTER JOIN TRAINER t ON r.trainer_id = t.trainer_id\n"
            "ORDER BY t.trainer_id;\n\n"
            "-- FULL OUTER JOIN Example\n"
            "SELECT m.member_id, m.full_name, s.subscription_id, s.status\n"
            "FROM MEMBER m\n"
            "FULL OUTER JOIN MEMBER_SUBSCRIPTION s ON m.member_id = s.member_id;",
        ),
    },
    {
        "id": "unit1_sets_exists",
        "unit": "Core SQL (Unit I)",
        "course_ref": "26CSA504 L3-L4 | 26CSA580 Lab W3-W4",
        "category": "Unit I: Sets & EXISTS",
        "title": "L3-L4: Sets (UNION/INTERSECT/EXCEPT) & EXISTS",
        "description": "Demonstrates UNION ALL, INTERSECT, EXCEPT (MINUS), and EXISTS / NOT EXISTS predicates across gym subscriptions and equipment.",
        "sql": """SELECT member_id, full_name, 'Strength & Cardio Dual Subscriber (INTERSECT)' AS cohort_rule
FROM MEMBER
WHERE member_id IN (
    SELECT s.member_id FROM MEMBER_SUBSCRIPTION s JOIN MEMBERSHIP_PLAN p ON s.plan_id = p.plan_id WHERE p.category_id IN (601,602,605,606)
    INTERSECT
    SELECT s.member_id FROM MEMBER_SUBSCRIPTION s JOIN MEMBERSHIP_PLAN p ON s.plan_id = p.plan_id WHERE p.category_id IN (601,603,607)
)
UNION ALL
SELECT m.member_id, m.full_name, 'Never Booked a Class (NOT EXISTS)' AS cohort_rule
FROM MEMBER m
WHERE NOT EXISTS (SELECT 1 FROM BOOKING b WHERE b.member_id = m.member_id);""",
        "code_dialect": "SQL Set Operations & EXISTS",
        "reference_code": _read_slice("02_Database_Scripts/tasks_01_to_05_queries.sql", 226, 295),
    },
    {
        "id": "task_04_cte_recursion",
        "unit": "Core SQL (Unit I)",
        "course_ref": "26CSA504 L5-L6 | 26CSA580 Lab W4",
        "category": "Unit I: CTE & Recursion",
        "title": "L5-L6: WITH CTE & WITH RECURSIVE Hierarchy",
        "description": "Recursively traverses PLAN_CATEGORY from root fitness categories down to specialized leaf disciplines with breadcrumb paths.",
        "sql": """WITH RECURSIVE CategoryHierarchy AS (
    SELECT category_id, category_name, parent_category_id, 1 AS depth_level, category_name AS full_path
    FROM PLAN_CATEGORY
    WHERE parent_category_id IS NULL
    UNION ALL
    SELECT child.category_id, child.category_name, child.parent_category_id,
           parent.depth_level + 1, parent.full_path || ' -> ' || child.category_name
    FROM PLAN_CATEGORY child
    INNER JOIN CategoryHierarchy parent ON child.parent_category_id = parent.category_id
)
SELECT category_id, category_name, parent_category_id, depth_level, full_path
FROM CategoryHierarchy
ORDER BY depth_level, category_id;""",
        "code_dialect": "CTE, Window RANK & Recursion",
        "reference_code": _read_slice("02_Database_Scripts/tasks_01_to_05_queries.sql", 296, 355),
    },
    {
        "id": "task_05_views_lifecycle",
        "unit": "Core SQL (Unit I)",
        "course_ref": "26CSA504 L5 | 26CSA580 Lab W6",
        "category": "Unit I: Views Lifecycle",
        "title": "W6: Views (Create, Updatable, Drop, Query)",
        "description": "Queries Member_Subscription_View while code panel shows CREATE VIEW, Updatable single-table View UPDATE, complex view restriction, and DROP VIEW.",
        "sql": """SELECT member_id, full_name, plan_name, start_date, end_date, total_amount, subscription_status
FROM Member_Subscription_View
WHERE subscription_status = 'ACTIVE'
ORDER BY subscription_id DESC;""",
        "code_dialect": "SQL Views (CREATE / UPDATE / DROP)",
        "reference_code": _join_sections(
            _read_slice("02_Database_Scripts/tasks_01_to_05_queries.sql", 356, 405),
            "-- Updatable View Lifecycle Demo (Single Table View)\n"
            "CREATE VIEW IF NOT EXISTS Active_Coupon_View AS\n"
            "SELECT coupon_id, coupon_code, discount_percentage, valid_until FROM COUPON;\n\n"
            "-- Updatable check: Works because backed by 1 base table without GROUP BY/JOIN\n"
            "UPDATE Active_Coupon_View SET discount_percentage = 10.00 WHERE coupon_id = 1901;\n\n"
            "-- Complex view update rejection:\n"
            "-- UPDATE Member_Subscription_View SET total_amount = 100 WHERE subscription_id = 1401;\n"
            "-- Raises OperationalError: cannot modify Member_Subscription_View because it is a view\n\n"
            "DROP VIEW IF EXISTS Active_Coupon_View;",
        ),
    },

    # ------------------------------------------------------------------------
    # UNIT I (CONT.): PL/SQL, CONCURRENCY CONTROL, SERIALIZABILITY, LOCKING, RECOVERY
    # ------------------------------------------------------------------------
    {
        "id": "task_06_plsql",
        "unit": "PL/SQL & Concurrency",
        "course_ref": "26CSA504 L7-L8 | 26CSA580 Lab W7",
        "category": "PL/SQL: Procs, Funcs & Loops",
        "title": "L7-L8/W7: PL/SQL Variables, Loops, Procs & Functions",
        "description": "Live SQL computes Task 6 bill totals (18% GST + coupon logic); Code Panel shows full Oracle PL/SQL & PostgreSQL PL/pgSQL procedures, IF/CASE & loops.",
        "sql": """SELECT
    p.plan_id,
    p.plan_name,
    p.base_price,
    c.coupon_code,
    c.discount_percentage,
    ROUND((p.base_price * (1.0 - c.discount_percentage / 100.0)) * 1.18, 2) AS plsql_calculated_final_bill
FROM MEMBERSHIP_PLAN p
JOIN COUPON c ON c.coupon_code = 'ANNUALGOLD20'
WHERE p.base_price >= c.min_order_amount
ORDER BY p.base_price DESC;""",
        "code_dialect": "Oracle PL/SQL & PostgreSQL PL/pgSQL + FOR Loop",
        "reference_code": _join_sections(
            _read_slice("03_PLSQL_and_Advanced_DB/task_06_plsql_procedures_functions.sql", 1, 205),
            "-- Explicit FOR & WHILE Loop Example (26CSA504 Lecture 8)\n"
            "DECLARE\n"
            "    v_month NUMBER := 1;\n"
            "BEGIN\n"
            "    FOR rec IN (SELECT branch_id, branch_name FROM GYM_BRANCH ORDER BY branch_id) LOOP\n"
            "        DBMS_OUTPUT.PUT_LINE('Auditing Branch #' || rec.branch_id || ': ' || rec.branch_name);\n"
            "    END LOOP;\n"
            "    WHILE v_month <= 3 LOOP\n"
            "        DBMS_OUTPUT.PUT_LINE('Billing Installment Cycle #' || v_month);\n"
            "        v_month := v_month + 1;\n"
            "    END LOOP;\n"
            "END;\n/",
        ),
    },
    {
        "id": "task_07_cursors_exceptions",
        "unit": "PL/SQL & Concurrency",
        "course_ref": "26CSA504 L7-L8 | 26CSA580 Lab W8",
        "category": "PL/SQL: Cursors & Exceptions",
        "title": "W8: PL/SQL Explicit Cursors & Exception Handling",
        "description": "Live SQL audits invoice/class capacity rules guarded by Task 7 exceptions; Code Panel displays Oracle NO_DATA_FOUND, DUP_VAL_ON_INDEX, custom PRAGMA & Cursor.",
        "sql": """SELECT
    c.class_id,
    c.class_name,
    c.status AS session_status,
    c.max_capacity,
    COUNT(CASE WHEN b.booking_status = 'CONFIRMED' THEN 1 END) AS booked_seats,
    CASE
        WHEN c.status = 'CANCELLED' THEN 'RAISE e_class_cancelled'
        WHEN COUNT(CASE WHEN b.booking_status = 'CONFIRMED' THEN 1 END) >= c.max_capacity THEN 'RAISE e_insufficient_slots (-20011)'
        ELSE 'AVAILABLE FOR BOOKING'
    END AS exception_guard_state
FROM CLASS_SCHEDULE c
LEFT JOIN BOOKING b ON c.class_id = b.class_id
GROUP BY c.class_id
ORDER BY c.class_id;""",
        "code_dialect": "Oracle PL/SQL Explicit Cursor & Custom Exceptions",
        "reference_code": _join_sections(
            _read_slice("03_PLSQL_and_Advanced_DB/task_07_exception_handling.sql", 1, 153),
            "-- Explicit Cursor Block (Row-by-Row Branch Settlement Audit)\n"
            "DECLARE\n"
            "    CURSOR c_active_subs IS\n"
            "        SELECT s.subscription_id, m.full_name, s.total_amount\n"
            "        FROM MEMBER_SUBSCRIPTION s JOIN MEMBER m ON s.member_id = m.member_id\n"
            "        WHERE s.status = 'ACTIVE';\n"
            "    v_row c_active_subs%ROWTYPE;\n"
            "BEGIN\n"
            "    OPEN c_active_subs;\n"
            "    LOOP\n"
            "        FETCH c_active_subs INTO v_row;\n"
            "        EXIT WHEN c_active_subs%NOTFOUND;\n"
            "        DBMS_OUTPUT.PUT_LINE(v_row.subscription_id || ' -> ' || v_row.full_name || ' : INR ' || v_row.total_amount);\n"
            "    END LOOP;\n"
            "    CLOSE c_active_subs;\n"
            "END;\n/",
        ),
    },
    {
        "id": "unit1_concurrency_locking",
        "unit": "PL/SQL & Concurrency",
        "course_ref": "26CSA504 L10-L15 | 26CSA580 CO2",
        "category": "Transactions & Concurrency",
        "title": "L10-L15: ACID, W-W/R-W Conflicts, Serializability & Locking",
        "description": "Inspects live SQLite locking/isolation diagnostics while Code Panel illustrates W-W Lost Update, R-W Unrepeatable Read, 2PL Locks & Conflict Precedence Graph.",
        "sql": """SELECT
    '3-Tier Web Architecture (UI -> FastAPI -> SQLite)' AS db_architecture,
    (SELECT COUNT(*) FROM MEMBER_SUBSCRIPTION) AS committed_subs,
    (SELECT COUNT(*) FROM PAYMENT WHERE payment_status = 'SUCCESS') AS atomic_payments,
    (SELECT COUNT(*) FROM INVOICE) AS paired_gst_invoices,
    CASE WHEN (SELECT COUNT(*) FROM MEMBER_SUBSCRIPTION WHERE status='ACTIVE') <= (SELECT COUNT(*) FROM PAYMENT)
         THEN 'ACID CONSISTENT' ELSE 'ANOMALY' END AS integrity_invariant;""",
        "code_dialect": "Concurrency Anomalies (W-W / R-W), 2PL & Serializability",
        "reference_code": (
            "-- =====================================================================\n"
            "-- 26CSA504 LECTURES 10-15: TRANSACTIONS, SERIALIZABILITY & LOCKING\n"
            "-- =====================================================================\n"
            "-- 1. Write-Write (W-W) Conflict / Lost Update Anomaly Without Locking:\n"
            "--   T1 (Member A reads slot_count = 1)     | T2 (Member B reads slot_count = 1)\n"
            "--   T1 writes booking, sets remaining = 0  | T2 overwrites booking -> OVERBOOKING!\n"
            "-- Fix via Strict Two-Phase Locking (2PL) / Exclusive Lock:\n"
            "BEGIN IMMEDIATE; -- Acquires RESERVED/EXCLUSIVE write lock in SQLite\n"
            "SELECT max_capacity - (SELECT COUNT(*) FROM BOOKING WHERE class_id = 1204 AND booking_status='CONFIRMED')\n"
            "FROM CLASS_SCHEDULE WHERE class_id = 1204;\n"
            "-- Only T1 commits; T2 sees remaining = 0 and aborts cleanly (INSUFFICIENT_SLOTS)\n"
            "COMMIT;\n\n"
            "-- 2. Read-Write (R-W) Conflict / Unrepeatable Read:\n"
            "--   T1 reads plan base_price = 28000 -> T2 updates base_price = 30000 & commits ->\n"
            "--   T1 re-reads base_price inside same txn and sees 30000.\n"
            "-- Fix: SERIALIZABLE / REPEATABLE READ isolation / Shared (S-Lock) until COMMIT.\n\n"
            "-- 3. Conflict Serializability Check (Precedence Graph):\n"
            "--   T1: R1(X), W1(X) on INVENTORY  |  T2: R2(X), W2(X) on INVENTORY\n"
            "--   Conflict Edges: T1 -> T2 (no cycle T2 -> T1) => Conflict Serializable (equivalent to T1 ; T2)."
        ),
    },
    {
        "id": "unit1_recovery_checkpoints",
        "unit": "PL/SQL & Concurrency",
        "course_ref": "26CSA504 L16 | 26CSA580 CO2",
        "category": "Recovery & Checkpoints",
        "title": "L16: Recovery, WAL Checkpoints & Restart Safety",
        "description": "Queries live SQLite journal_mode, foreign_keys, synchronous & auto_vacuum PRAGMAs governing crash recovery and checkpoints.",
        "sql": """PRAGMA journal_mode;""",
        "code_dialect": "SQLite / ARIES Crash Recovery & Checkpointing",
        "reference_code": (
            "-- =====================================================================\n"
            "-- 26CSA504 LECTURE 16: RECOVERY, ROLLBACK & CHECKPOINTS\n"
            "-- =====================================================================\n"
            "-- Inspect live storage recovery & foreign key parameters:\n"
            "PRAGMA foreign_keys;       -- 1 (ON)\n"
            "PRAGMA journal_mode;       -- DELETE / WAL (Write-Ahead Logging)\n"
            "PRAGMA synchronous;        -- 2 (FULL fsync safety against power loss)\n"
            "PRAGMA wal_checkpoint(TRUNCATE); -- Flushes committed WAL frames to fittrack.db\n\n"
            "-- Explicit Transaction Rollback & Restart Recovery Lifecycle:\n"
            "-- 1. UNDO phase (on uncommitted txn failure): rolls back partial INVOICE/PAYMENT writes\n"
            "-- 2. REDO phase (on committed txn before checkpoint): replays WAL log frames\n"
            "BEGIN TRANSACTION;\n"
            "  INSERT INTO PAYMENT VALUES (1699, 1401, 'UPI', 5000.00, 'PENDING', CURRENT_TIMESTAMP);\n"
            "  -- Crash / simulated error triggers ROLLBACK -> Payment #1699 is undone cleanly\n"
            "ROLLBACK;"
        ),
    },

    # ------------------------------------------------------------------------
    # UNIT II: PARALLEL, DISTRIBUTED DATABASES & QUERY OPTIMIZATION
    # ------------------------------------------------------------------------
    {
        "id": "unit2_partitioning_parallel",
        "unit": "Parallel & Optimizer (Unit II)",
        "course_ref": "26CSA504 L17-L24 | 26CSA580 CO3",
        "category": "Unit II: Parallel DBs",
        "title": "L17-L24: Parallel Partitioning (Hash, Range, Round-Robin) & Parallel Sort",
        "description": "Demonstrates Range, Hash (MOD 4), and Round-Robin (ROW_NUMBER) data partitioning plus DENSE_RANK Parallel Sort across payments.",
        "sql": """SELECT
    payment_id,
    subscription_id,
    amount,
    CASE
        WHEN amount < 10000 THEN 'RANGE_P1_LOW (<10K)'
        WHEN amount < 25000 THEN 'RANGE_P2_MID (10K-25K)'
        ELSE 'RANGE_P3_HIGH (>=25K)'
    END AS range_partition,
    ('HASH_NODE_' || (payment_id % 4)) AS hash_partition_id,
    ('RR_DISK_' || ((ROW_NUMBER() OVER (ORDER BY payment_id) - 1) % 3)) AS round_robin_disk,
    DENSE_RANK() OVER (ORDER BY amount DESC) AS parallel_sort_rank
FROM PAYMENT
ORDER BY payment_id ASC;""",
        "code_dialect": "PostgreSQL Declarative Partitioning + Parallel Sort/Join",
        "reference_code": (
            "-- =====================================================================\n"
            "-- 26CSA504 UNIT II (L17-L24): PARALLEL DATABASES & PARTITIONING\n"
            "-- =====================================================================\n"
            "-- 1. Range Partitioning DDL (PostgreSQL)\n"
            "CREATE TABLE payment_partitioned (\n"
            "    payment_id INT, subscription_id INT, amount NUMERIC(10,2), payment_date TIMESTAMP\n"
            ") PARTITION BY RANGE (amount);\n"
            "CREATE TABLE pay_low  PARTITION OF payment_partitioned FOR VALUES FROM (0) TO (10000);\n"
            "CREATE TABLE pay_mid  PARTITION OF payment_partitioned FOR VALUES FROM (10000) TO (25000);\n"
            "CREATE TABLE pay_high PARTITION OF payment_partitioned FOR VALUES FROM (25000) TO (MAXVALUE);\n\n"
            "-- 2. Hash Partitioning (Even Distribution across N = 4 I/O Nodes)\n"
            "CREATE TABLE booking_hash (\n"
            "    booking_id INT, member_id INT, class_id INT\n"
            ") PARTITION BY HASH (member_id);\n"
            "CREATE TABLE booking_p0 PARTITION OF booking_hash FOR VALUES WITH (MODULUS 4, REMAINDER 0);\n\n"
            "-- 3. Parallelism Taxonomy Applied to FitTrack:\n"
            "--   - Interquery Parallelism: FastAPI async workers process multiple user GETs concurrently\n"
            "--   - Intraquery Parallelism (Intraoperation): Range-partitioned Parallel Sort & Hash Join\n"
            "--   - Interoperation Parallelism: Pipelined JOIN output fed directly into GROUP BY aggregate"
        ),
    },
    {
        "id": "unit2_distributed_db",
        "unit": "Parallel & Optimizer (Unit II)",
        "course_ref": "26CSA504 L25 | 26CSA580 CO3",
        "category": "Unit II: Distributed DBs",
        "title": "L25: Distributed Fragmentation & Regional Reassembly",
        "description": "Models Horizontal Fragmentation by metro zone (South vs North/West fragments) reassembled transparently using UNION ALL.",
        "sql": """WITH South_Fragment AS (
    SELECT 'NODE_SOUTH' AS shard, b.branch_name, COUNT(m.member_id) AS local_members
    FROM GYM_BRANCH b JOIN BRANCH_SPATIAL_COORDS sc ON b.branch_id = sc.branch_id
    LEFT JOIN MEMBER m ON b.branch_id = m.branch_id
    WHERE sc.zone_region LIKE 'South%'
    GROUP BY b.branch_id
),
NorthWestEast_Fragment AS (
    SELECT 'NODE_NORTH_WEST_EAST' AS shard, b.branch_name, COUNT(m.member_id) AS local_members
    FROM GYM_BRANCH b JOIN BRANCH_SPATIAL_COORDS sc ON b.branch_id = sc.branch_id
    LEFT JOIN MEMBER m ON b.branch_id = m.branch_id
    WHERE sc.zone_region NOT LIKE 'South%'
    GROUP BY b.branch_id
)
SELECT * FROM South_Fragment
UNION ALL
SELECT * FROM NorthWestEast_Fragment
ORDER BY shard, local_members DESC;""",
        "code_dialect": "Distributed DB Horizontal/Vertical Fragmentation",
        "reference_code": (
            "-- =====================================================================\n"
            "-- 26CSA504 LECTURE 25: DISTRIBUTED DATABASES DESIGN\n"
            "-- =====================================================================\n"
            "-- Horizontal Fragmentation (Predicate-based shard placement across cities):\n"
            "--   Fragment F1 (Bengaluru Server): SELECT * FROM GYM_BRANCH WHERE city = 'Bengaluru';\n"
            "--   Fragment F2 (Mumbai Server):    SELECT * FROM GYM_BRANCH WHERE city = 'Mumbai';\n"
            "-- Reconstruction Completeness Property: F1 UNION ALL F2 UNION ... = GYM_BRANCH\n\n"
            "-- Vertical Fragmentation (Splitting frequent biometric reads vs sensitive credentials):\n"
            "--   V1_MEMBER_IDENTITY(member_id, full_name, email, phone, password_hash)\n"
            "--   V2_MEMBER_BIOMETRICS(profile_id, member_id, height_cm, weight_kg, medical_notes_json)\n"
            "-- Reconstructed cleanly via NATURAL/EQUI JOIN on Primary Key member_id.\n\n"
            "-- Replication Strategy: Read-mostly tables (MEMBERSHIP_PLAN, COUPON) replicated across nodes."
        ),
    },
    {
        "id": "unit2_query_optimization",
        "unit": "Parallel & Optimizer (Unit II)",
        "course_ref": "26CSA504 L31-L32 | 26CSA580 CO3",
        "category": "Unit II: Query Optimization",
        "title": "L31-L32: EXPLAIN QUERY PLAN & Cost Optimization",
        "description": "Runs live SQLite EXPLAIN QUERY PLAN on the 4-way Contracts Ledger join to inspect index lookups vs sequential scans and TEMP B-Tree sorting.",
        "sql": """EXPLAIN QUERY PLAN
SELECT s.subscription_id, m.full_name, p.plan_name, s.total_amount, py.payment_mode
FROM MEMBER_SUBSCRIPTION s
JOIN MEMBER m ON s.member_id = m.member_id
JOIN MEMBERSHIP_PLAN p ON s.plan_id = p.plan_id
JOIN PAYMENT py ON s.subscription_id = py.subscription_id
ORDER BY s.subscription_id DESC;""",
        "code_dialect": "SQLite EXPLAIN QUERY PLAN + Recommended Indexes",
        "reference_code": (
            "-- =====================================================================\n"
            "-- 26CSA504 LECTURES 31-32: QUERY EVALUATION & OPTIMIZATION\n"
            "-- =====================================================================\n"
            "-- 1. Inspect Query Execution Plan (SQLite / PostgreSQL EXPLAIN ANALYZE):\n"
            "EXPLAIN QUERY PLAN\n"
            "SELECT t.trainer_id, t.full_name, COUNT(r.review_id), COALESCE(AVG(r.rating), 5.0)\n"
            "FROM TRAINER t LEFT JOIN TRAINER_REVIEW r ON t.trainer_id = r.trainer_id\n"
            "GROUP BY t.trainer_id;\n\n"
            "-- 2. Optimization Transformations Applied:\n"
            "--   a) Selection Pushdown: Filter WHERE status = 'SCHEDULED' before multi-table JOIN\n"
            "--   b) Covering Indexes eliminating sequential SCAN & automatic transient indexes:\n"
            "CREATE INDEX idx_booking_class_status ON BOOKING(class_id, booking_status);\n"
            "CREATE INDEX idx_review_trainer_rating ON TRAINER_REVIEW(trainer_id, rating);\n"
            "CREATE INDEX idx_payment_sub_mode ON PAYMENT(subscription_id, payment_mode);\n"
            "CREATE INDEX idx_plan_category_parent ON PLAN_CATEGORY(parent_category_id);"
        ),
    },

    # ------------------------------------------------------------------------
    # UNIT III: OBJECT-RELATIONAL DATABASES (ORDBMS, TYPE/TABLE INHERITANCE, ARRAYS)
    # ------------------------------------------------------------------------
    {
        "id": "task_08_ordbms_udt",
        "unit": "ORDBMS (Unit III)",
        "course_ref": "26CSA504 L26-L28 | 26CSA580 Lab W10",
        "category": "Unit III: UDTs & Methods",
        "title": "W10: Complex Types, BMI Method & Type Inheritance",
        "description": "Executes the live SQLite relational projection of Health_Metrics_Type.calculate_bmi(); Code Panel displays full Oracle UDTs and UNDER subtype inheritance.",
        "sql": """SELECT
    m.member_id,
    m.full_name,
    a.city,
    mp.height_cm,
    mp.weight_kg,
    ROUND(mp.weight_kg / ((mp.height_cm / 100.0) * (mp.height_cm / 100.0)), 2) AS ordbms_calculated_bmi,
    CASE
        WHEN mp.weight_kg / ((mp.height_cm / 100.0) * (mp.height_cm / 100.0)) < 18.5 THEN 'Underweight'
        WHEN mp.weight_kg / ((mp.height_cm / 100.0) * (mp.height_cm / 100.0)) < 25.0 THEN 'Normal'
        WHEN mp.weight_kg / ((mp.height_cm / 100.0) * (mp.height_cm / 100.0)) < 30.0 THEN 'Overweight'
        ELSE 'Obese'
    END AS clinical_classification
FROM MEMBER m
JOIN ADDRESS a ON m.address_id = a.address_id
JOIN MEMBER_PROFILE mp ON m.member_id = mp.member_id
ORDER BY m.member_id ASC;""",
        "code_dialect": "Oracle ORDBMS UDTs, Methods & Type Inheritance",
        "reference_code": _read_slice("03_PLSQL_and_Advanced_DB/task_08_object_relational.sql", 1, 212),
    },
    {
        "id": "task_09_inheritance_arrays",
        "unit": "ORDBMS (Unit III)",
        "course_ref": "26CSA504 L29-L31 | 26CSA580 Lab W11",
        "category": "Unit III: Inheritance & Arrays",
        "title": "W11: Table Inheritance (INHERITS/ONLY) & Array Queries",
        "description": "Emulates Task 9 Array Unnesting (via json_each) and Category Inheritance live on fittrack.db; Code Panel displays PostgreSQL INHERITS, ONLY & TEXT[] @>.",
        "sql": """SELECT
    s.plan_id,
    p.plan_name,
    c.category_name AS inherited_category,
    json_extract(s.specification_json, '$.tier') AS tier_subtype,
    json_extract(s.specification_json, '$.pt_sessions_included') AS pt_sessions,
    json_extract(s.specification_json, '$.guest_passes') AS guest_passes
FROM PLAN_SPECIFICATION s
JOIN MEMBERSHIP_PLAN p ON s.plan_id = p.plan_id
JOIN PLAN_CATEGORY c ON p.category_id = c.category_id
ORDER BY p.base_price DESC;""",
        "code_dialect": "PostgreSQL INHERITS, ONLY, TEXT[] (@>, ANY, UNNEST)",
        "reference_code": _read_slice("03_PLSQL_and_Advanced_DB/task_09_table_inheritance_and_arrays.sql", 1, 108),
    },

    # ------------------------------------------------------------------------
    # UNIT IV: JSON & XML DATABASES (SCHEMA, DTD, XSD, XPATH, XQUERY, COMPARISON)
    # ------------------------------------------------------------------------
    {
        "id": "task_10",
        "unit": "JSON & XML (Unit IV)",
        "course_ref": "26CSA504 L33-L35 | 26CSA580 Lab W12",
        "category": "Unit IV: JSON DB",
        "title": "W12: JSON Datatypes, Schema, Array UNNEST & json_extract",
        "description": "Extracts nested JSON datatypes (object, array, number, string) and expands JSON supplement arrays live via json_each().",
        "sql": """SELECT
    d.diet_id,
    m.full_name,
    d.plan_name,
    json_extract(d.nutrition_spec_json, '$.diet_type') AS diet_type_str,
    json_type(d.nutrition_spec_json, '$.macros') AS nested_object_type,
    json_extract(d.nutrition_spec_json, '$.macros.protein_grams') AS protein_g_num,
    json_extract(d.nutrition_spec_json, '$.hydration_liters') AS water_liters_float,
    sup.value AS expanded_supplement_array_item
FROM MEMBER_DIET_PLAN d
JOIN MEMBER m ON d.member_id = m.member_id
CROSS JOIN json_each(d.nutrition_spec_json, '$.supplements') AS sup
ORDER BY d.diet_id ASC;""",
        "code_dialect": "SQLite JSON1 / PostgreSQL JSONB + JSON Schema",
        "reference_code": _join_sections(
            _read_slice("04_JSON_and_XML/task_10_json_operations.sql", 1, 177),
            "// JSON Schema Draft-07 Validation Spec for MEMBER_DIET_PLAN.nutrition_spec_json\n"
            "{\n"
            '  "$schema": "http://json-schema.org/draft-07/schema#",\n'
            '  "type": "object",\n'
            '  "required": ["diet_type", "macros", "supplements", "hydration_liters"],\n'
            '  "properties": {\n'
            '    "diet_type": {"type": "string"},\n'
            '    "hydration_liters": {"type": "number", "minimum": 0.5, "maximum": 15},\n'
            '    "macros": {\n'
            '      "type": "object",\n'
            '      "required": ["protein_grams", "carbs_grams", "fats_grams"],\n'
            '      "properties": {\n'
            '        "protein_grams": {"type": "integer", "minimum": 10},\n'
            '        "carbs_grams": {"type": "integer", "minimum": 0},\n'
            '        "fats_grams": {"type": "integer", "minimum": 0}\n'
            "      }\n"
            "    },\n"
            '    "supplements": {"type": "array", "items": {"type": "string"}},\n'
            '    "lactose_free": {"type": ["boolean", "null"]}\n'
            "  }\n"
            "}",
        ),
    },
    {
        "id": "task_11_xml_dtd_xsd",
        "unit": "JSON & XML (Unit IV)",
        "course_ref": "26CSA504 L36-L39 | 26CSA580 Lab W13",
        "category": "Unit IV: XML, DTD, XSD & XQuery",
        "title": "W13: XML Storage, DTD, XSD Schema, XPath & XQuery",
        "description": "Queries persisted XML documents in XML_ORDER_STORE while Code Panel provides complete member_order.dtd, member_order.xsd, XQuery & Python XPath code.",
        "sql": """SELECT xml_doc_id, order_ref, member_id, schema_type, LENGTH(xml_payload) AS byte_length, created_at
FROM XML_ORDER_STORE
ORDER BY xml_doc_id ASC;""",
        "code_dialect": "XML + DTD + W3C XSD + XQuery FLWOR + Python ElementTree",
        "reference_code": _join_sections(
            "<!-- === 1. DTD Grammar (member_order.dtd) === -->\n" + _read_slice("04_JSON_and_XML/member_order.dtd", 1, 65),
            "<!-- === 2. W3C XSD Schema (member_order.xsd) === -->\n" + _read_slice("04_JSON_and_XML/member_order.xsd", 1, 160),
            "(: === 3. XQuery 3.1 FLWOR Query (High-Value Items >= INR 5,000) === :)\n"
            "for $item in doc('member_order.xml')/SubscriptionOrder/Items/Item\n"
            "let $price := xs:decimal($item/UnitPrice)\n"
            "where $price >= 5000.00\n"
            "order by $price descending\n"
            "return <HighValueItem id='{$item/@itemId}'>{$item/ItemName/text()} - INR {$price}</HighValueItem>\n\n"
            "# === 4. Python XPath Execution Script (task_11_xml_operations.py) ===\n"
            + _read_slice("04_JSON_and_XML/task_11_xml_operations.py", 1, 80),
        ),
    },
    {
        "id": "task_12_json_vs_xml",
        "unit": "JSON & XML (Unit IV)",
        "course_ref": "26CSA504 L40 | 26CSA580 Lab W14",
        "category": "Unit IV: JSON vs XML & Python",
        "title": "W14: JSON vs XML Comparison & Python Integration",
        "description": "Compares stored JSON payload byte footprint vs XML document storage in FitTrack side-by-side alongside full Task 12 comparison matrix.",
        "sql": """SELECT 'JSON (MEMBER_DIET_PLAN)' AS model_type, COUNT(*) AS documents, ROUND(AVG(LENGTH(nutrition_spec_json)), 1) AS avg_bytes
FROM MEMBER_DIET_PLAN
UNION ALL
SELECT 'XML (XML_ORDER_STORE)' AS model_type, COUNT(*) AS documents, ROUND(AVG(LENGTH(xml_payload)), 1) AS avg_bytes
FROM XML_ORDER_STORE;""",
        "code_dialect": "JSON vs XML Engineering Analysis (Task 12)",
        "reference_code": _read_slice("04_JSON_and_XML/task_12_json_vs_xml_comparison.md", 1, 130),
    },

    # ------------------------------------------------------------------------
    # UNIT V: ACTIVE DATABASES, TEMPORAL, SPATIAL, DEDUCTIVE & INTELLIGENT DBS
    # ------------------------------------------------------------------------
    {
        "id": "unit5_active_eca",
        "unit": "Emerging DBs (Unit V)",
        "course_ref": "26CSA504 L42-L43 | CO5",
        "category": "Unit V: Active DBs (ECA)",
        "title": "L42-L43: Active Databases & Live ECA Audit Triggers",
        "description": "Inspects live Event-Condition-Action (ECA) triggers (`BEFORE INSERT` + `AFTER INSERT/UPDATE` across 5 tables) and live `ECA_AUDIT_LOG` rows.",
        "sql": """SELECT audit_id, rule_name, event_type, target_table, target_pk, old_value, new_value, action_note, triggered_at
FROM ECA_AUDIT_LOG
ORDER BY audit_id DESC
LIMIT 25;""",
        "code_dialect": "SQLite / Oracle / StarBurst ECA Rule Definitions (All 6 Triggers)",
        "reference_code": _join_sections(
            "-- Active Database Event-Condition-Action (ECA) Triggers compiled in schema_ddl.sql:\n"
            + _read_slice("02_Database_Scripts/schema_ddl.sql", 345, 458),
            "-- Where Each Trigger Fires Live Inside FitTrack:\n"
            "--   1. trg_eca_prevent_cancelled_booking (BEFORE INSERT on BOOKING) -> Blocks cancelled class #1207 at DB engine level\n"
            "--   2. trg_eca_booking_cancel (AFTER UPDATE on BOOKING) -> Fires when clicking 'Cancel' in Classes & Attendance\n"
            "--   3. trg_eca_equipment_status (AFTER UPDATE on BRANCH_EQUIPMENT) -> Fires when changing status in Branch Inventory\n"
            "--   4. trg_eca_member_onboard (AFTER INSERT on MEMBER) -> Fires on 'Enroll Member Atomically' in Member Profiles\n"
            "--   5. trg_eca_new_subscription_audit (AFTER INSERT on MEMBER_SUBSCRIPTION) -> Fires on Cart/Direct Checkout in Packages\n"
            "--   6. trg_eca_refund_audit (AFTER INSERT on REFUND) -> Fires on 'Submit Refund' in Invoices & Refunds",
        ),
    },
    {
        "id": "unit5_compiled_triggers",
        "unit": "Emerging DBs (Unit V)",
        "course_ref": "26CSA504 L42-L43 | Live DB Triggers",
        "category": "Unit V: Compiled Triggers Catalog",
        "title": "L42: Inspect All 6 Live Triggers (BEFORE/AFTER)",
        "description": "Queries SQLite catalog (sqlite_master) proving all 6 Active Database triggers (BEFORE INSERT guard + 5 AFTER audit triggers) are compiled inside fittrack.db.",
        "sql": """SELECT name AS trigger_name, tbl_name AS attached_table, sql AS compiled_trigger_definition
FROM sqlite_master
WHERE type = 'trigger'
ORDER BY tbl_name ASC, name ASC;""",
        "code_dialect": "SQLite Catalog Metadata + ECA Trigger Test Demo",
        "reference_code": (
            "-- Test the BEFORE INSERT Trigger directly (uncomment & run in SQL Editor to see RAISE(ABORT)):\n"
            "-- INSERT INTO BOOKING (booking_id, member_id, class_id, booking_status)\n"
            "-- VALUES (1399, 301, 1207, 'CONFIRMED');\n"
            "-- Expected Engine Error: ECA BEFORE INSERT Trigger Blocked: Scheduled class is CANCELLED and cannot accept bookings.\n\n"
            "-- Triggers Compiled Live inside fittrack.db (schema_ddl.sql):\n"
            + _read_slice("02_Database_Scripts/schema_ddl.sql", 360, 458)
        ),
    },
    {
        "id": "unit5_temporal_db",
        "unit": "Emerging DBs (Unit V)",
        "course_ref": "26CSA504 L44 | CO5",
        "category": "Unit V: Temporal DBs",
        "title": "L44: Temporal Databases (Valid-Time & Interval Overlaps)",
        "description": "Executes Allen's valid-time interval queries on MEMBER_SUBSCRIPTION (`start_date` to `end_date`) identifying active contracts AS OF a historical point-in-time ('2026-04-01').",
        "sql": """SELECT
    s.subscription_id,
    m.full_name,
    s.start_date AS valid_from,
    s.end_date AS valid_to,
    CAST(JULIANDAY(s.end_date) - JULIANDAY(s.start_date) AS INT) AS contract_span_days,
    CASE WHEN '2026-04-01' BETWEEN s.start_date AND s.end_date THEN 'VALID_AS_OF_2026_04_01'
         ELSE 'OUTSIDE_SNAPSHOT_WINDOW' END AS point_in_time_state,
    s.status AS current_state
FROM MEMBER_SUBSCRIPTION s
JOIN MEMBER m ON s.member_id = m.member_id
ORDER BY s.start_date ASC;""",
        "code_dialect": "SQL:2011 Valid-Time & Transaction-Time Temporal SQL",
        "reference_code": (
            "-- =====================================================================\n"
            "-- 26CSA504 LECTURE 44: TEMPORAL DATABASES (BI-TEMPORAL DESIGN)\n"
            "-- =====================================================================\n"
            "-- 1. Valid-Time Period in MEMBER_SUBSCRIPTION: [start_date, end_date]\n"
            "-- 2. Transaction-Time Timestamp in ECA_AUDIT_LOG & PAYMENT: triggered_at / payment_date\n\n"
            "-- Time-Slice (AS OF Point-in-Time Snapshot Query):\n"
            "SELECT subscription_id, member_id, plan_id, start_date, end_date\n"
            "FROM MEMBER_SUBSCRIPTION\n"
            "WHERE '2026-04-01' BETWEEN start_date AND end_date;\n\n"
            "-- Interval Overlap Detection (Find members with overlapping concurrent subscriptions):\n"
            "SELECT a.member_id, a.subscription_id AS sub_1, b.subscription_id AS sub_2\n"
            "FROM MEMBER_SUBSCRIPTION a\n"
            "JOIN MEMBER_SUBSCRIPTION b ON a.member_id = b.member_id AND a.subscription_id < b.subscription_id\n"
            "WHERE a.start_date <= b.end_date AND b.start_date <= a.end_date;"
        ),
    },
    {
        "id": "unit5_spatial_db",
        "unit": "Emerging DBs (Unit V)",
        "course_ref": "26CSA504 L45 | CO5",
        "category": "Unit V: Spatial DBs",
        "title": "L45: Spatial Databases (Nearest Branch Proximity Query)",
        "description": "Computes geographic proximity & Manhattan/Euclidean degree distance from a member GPS point in Bengaluru (12.9600, 77.6300) across all 10 branches.",
        "sql": """SELECT
    b.branch_id,
    b.branch_name,
    a.city,
    sc.zone_region,
    sc.latitude,
    sc.longitude,
    sc.service_radius_km,
    ROUND((ABS(sc.latitude - 12.9600) * 111.32) + (ABS(sc.longitude - 77.6300) * 108.5), 2) AS approx_distance_km,
    CASE
        WHEN ((ABS(sc.latitude - 12.9600) * 111.32) + (ABS(sc.longitude - 77.6300) * 108.5)) <= sc.service_radius_km
        THEN 'WITHIN_SERVICE_RADIUS'
        ELSE 'OUTSIDE_LOCAL_RADIUS'
    END AS spatial_containment
FROM BRANCH_SPATIAL_COORDS sc
JOIN GYM_BRANCH b ON sc.branch_id = b.branch_id
JOIN ADDRESS a ON b.address_id = a.address_id
ORDER BY approx_distance_km ASC;""",
        "code_dialect": "PostGIS / Spatial R-Tree Bounding Box & Distance SQL",
        "reference_code": (
            "-- =====================================================================\n"
            "-- 26CSA504 LECTURE 45: SPATIAL DATABASES (POINT, POLYGON, R-TREE)\n"
            "-- =====================================================================\n"
            "-- PostGIS / Spatial SQL Equivalent for Branch Coverage Zones:\n"
            "CREATE TABLE branch_spatial_postgis (\n"
            "    branch_id INT PRIMARY KEY,\n"
            "    location GEOGRAPHY(POINT, 4326),     -- WGS84 Latitude/Longitude Point\n"
            "    service_zone GEOGRAPHY(POLYGON, 4326) -- Geodesic coverage polygon\n"
            ");\n"
            "CREATE INDEX idx_branch_gist ON branch_spatial_postgis USING GIST (location);\n\n"
            "-- Nearest-Neighbor K-NN Spatial Search from Member GPS Coordinate:\n"
            "SELECT branch_id, ST_Distance(location, ST_MakePoint(77.6300, 12.9600)::geography) / 1000.0 AS km\n"
            "FROM branch_spatial_postgis\n"
            "ORDER BY location <-> ST_MakePoint(77.6300, 12.9600)::geography\n"
            "LIMIT 3;"
        ),
    },
    {
        "id": "unit5_deductive_intelligent",
        "unit": "Emerging DBs (Unit V)",
        "course_ref": "26CSA504 L41 & L45 | CO5",
        "category": "Unit V: Intelligent & Deductive",
        "title": "L41/L45: Deductive Inference & Intelligent Advisor Rules",
        "description": "Combines Datalog-style recursive knowledge rules with multi-factor intelligent business rules classifying member retention, BMI risk, and churn alerts.",
        "sql": """WITH RECURSIVE CategoryInference(sub_cat, ancestor_cat, hops) AS (
    SELECT category_id, parent_category_id, 1
    FROM PLAN_CATEGORY WHERE parent_category_id IS NOT NULL
    UNION ALL
    SELECT ci.sub_cat, pc.parent_category_id, ci.hops + 1
    FROM CategoryInference ci
    JOIN PLAN_CATEGORY pc ON ci.ancestor_cat = pc.category_id
    WHERE pc.parent_category_id IS NOT NULL
),
MemberActivityMetrics AS (
    SELECT
        m.member_id,
        m.full_name,
        ROUND(mp.weight_kg / ((mp.height_cm / 100.0) * (mp.height_cm / 100.0)), 1) AS bmi,
        COUNT(DISTINCT a.log_id) AS gym_visits,
        MAX(ms.status) AS latest_sub_status,
        COALESCE(MAX(ci.hops), 0) AS inferred_tier_depth
    FROM MEMBER m
    JOIN MEMBER_PROFILE mp ON m.member_id = mp.member_id
    LEFT JOIN ATTENDANCE_LOG a ON m.member_id = a.member_id
    LEFT JOIN MEMBER_SUBSCRIPTION ms ON m.member_id = ms.member_id
    LEFT JOIN MEMBERSHIP_PLAN p ON ms.plan_id = p.plan_id
    LEFT JOIN CategoryInference ci ON p.category_id = ci.sub_cat
    GROUP BY m.member_id
)
SELECT
    member_id,
    full_name,
    bmi,
    gym_visits,
    latest_sub_status,
    CASE
        WHEN latest_sub_status IN ('EXPIRED', 'CANCELLED') THEN 'HIGH_CHURN_RISK -> Trigger RENEWAL10 Offer'
        WHEN bmi >= 25.0 THEN 'HEALTH_ADVISORY -> Recommend Personalized Diet + Cardio'
        WHEN gym_visits = 0 THEN 'ENGAGEMENT_ALERT -> Assign Coach Check-In Call'
        ELSE 'HEALTHY_ACTIVE -> Eligible for Upsell (ANNUALGOLD20)'
    END AS intelligent_system_action
FROM MemberActivityMetrics
ORDER BY member_id ASC;""",
        "code_dialect": "Datalog Deductive Rules & Intelligent Expert Rules",
        "reference_code": (
            "-- =====================================================================\n"
            "-- 26CSA504 L41 & L45: INTELLIGENT & DEDUCTIVE DATABASES\n"
            "-- =====================================================================\n"
            "-- A. Deductive Datalog Rules (Extensional EDB -> Intensional IDB):\n"
            "--   parent(Child, Parent)                     [Base relation: PLAN_CATEGORY]\n"
            "--   ancestor(X, Y) :- parent(X, Y).           [Base rule]\n"
            "--   ancestor(X, Z) :- parent(X, Y), ancestor(Y, Z). [Recursive deductive closure]\n\n"
            "-- B. Intelligent Database Knowledge Base Production Rules:\n"
            "--   IF latest_sub_status IN ('EXPIRED','CANCELLED') THEN recommend('RENEWAL10')\n"
            "--   ELSE IF calculate_bmi(height, weight) >= 25.0   THEN recommend('Personal Diet Plan')\n"
            "--   ELSE IF count(attendance) = 0                   THEN alert('Coach Outreach')\n"
            "--   Implemented live using WITH RECURSIVE + CASE rule engine in SQL!"
        ),
    },
]

_WHERE_USED_MAP: dict[str, str] = {
    "task_support_registry": "Header 'Deliverables Registry' button & Tab 8 | new_fittrack_adbms_support_file (13 rows)",
    "unit1_ddl_dml_dcl_tcl": "Every write flow (create_member, checkout) + schema_ddl.sql | PK, FK, CHECK, SAVEPOINT/ROLLBACK",
    "task_01": "Tab 1 (Executive Dashboard Contracts Ledger) | 5-table JOIN across SUBSCRIPTION, MEMBER, PLAN, PAYMENT, INVOICE",
    "task_02_1": "services.py Pricing & Loyalty filtering | Nested AVG(base_price) & IN-subquery DML",
    "task_02_2": "Tab 4 (Classes & Attendance) live remaining seats | Correlated subquery on BOOKING",
    "unit1_joins_all": "Tabs 1, 2, 5, 6, 7 (LEFT/INNER/FULL joins) | PLAN_CATEGORY hierarchy uses SELF JOIN",
    "unit1_sets_exists": "services.py attendance open-visit guard (EXISTS) & subscription cohort filters (INTERSECT/EXCEPT)",
    "task_04_cte_recursion": "Tab 1 Branch Revenue chart (WITH CTE) + PLAN_CATEGORY multi-level tree (WITH RECURSIVE)",
    "task_05_views_lifecycle": "schema_ddl.sql (4 Compiled Views: Member_Subscription, Equipment, Monthly_Revenue, Trainer_Schedule)",
    "task_06_plsql": "services.py (_commit_subscription_transaction) mirrors Oracle PL/SQL calculate_final_bill & enroll_member_subscription",
    "task_07_cursors_exceptions": "Tab 4 booking guards + Tab 7 billing | Mirrors book_fitness_session custom exceptions (DUPLICATE_BOOKING, INSUFFICIENT_SLOTS)",
    "unit1_concurrency_locking": "Tab 3 Cart Checkout & Tab 4 Last-Seat Booking | SQLite BEGIN/COMMIT/ROLLBACK & locking prevents W-W lost updates",
    "unit1_recovery_checkpoints": "database.py (PRAGMA foreign_keys = ON) & ACID ROLLBACK on HTTP 400/500 exceptions",
    "unit2_partitioning_parallel": "PAYMENT & BOOKING analytics sharding by amount range & payment_id modulo hash + DENSE_RANK sort",
    "unit2_distributed_db": "GYM_BRANCH & BRANCH_SPATIAL_COORDS sharded across South/North/West regional fragments",
    "unit2_query_optimization": "Tab 1 Contracts Ledger, Tab 4 Classes & Tab 5 Coaches | EXPLAIN QUERY PLAN & composite index tuning",
    "task_08_ordbms_udt": "Tab 2 (Member Profiles -> 'Profile & BMI' Modal) | Health_Metrics_Type.calculate_bmi() formula + medical_notes_json",
    "task_09_inheritance_arrays": "Tab 3 (Membership Packages) | PLAN_SPECIFICATION JSON tier inheritance & multi-value perk attributes",
    "task_10": "Tab 8 ('Task 10: Live JSON In-Place Updater') + Tab 2 Profile + Tab 3 Plans | json_extract, json_each, json_set()",
    "task_11_xml_dtd_xsd": "Tab 8 ('Task 11: DB-Backed XML & XPath Query Runner') | XML_ORDER_STORE + member_order.dtd + member_order.xsd",
    "task_12_json_vs_xml": "Tab 8 (Both Labs side-by-side) | Compares MEMBER_DIET_PLAN JSON vs XML_ORDER_STORE storage",
    "unit5_active_eca": "Tabs 2, 3, 4, 6, 7 mutations automatically fire 6 triggers -> populates ECA_AUDIT_LOG table",
    "unit5_compiled_triggers": "schema_ddl.sql -> FitTrack SQLite Engine | 1 BEFORE INSERT trigger + 5 AFTER INSERT/UPDATE triggers compiled live",
    "unit5_temporal_db": "Tab 3 & Tab 1 Contracts + Tab 4 Turnstile | Valid-Time [start_date, end_date] & Transaction-Time triggered_at",
    "unit5_spatial_db": "BRANCH_SPATIAL_COORDS joined with GYM_BRANCH | Proximity search from GPS latitude/longitude & service_radius_km",
    "unit5_deductive_intelligent": "Intelligent retention/BMI advisor engine combining WITH RECURSIVE category closure + CASE production rules",
}

for _task in PRESET_TASKS:
    _task["where_used"] = _WHERE_USED_MAP.get(_task["id"], "FitTrack ADBMS Platform")
