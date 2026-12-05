"""
FitTrack ADBMS Syllabus Task Registry & Live SQL Presets.
Maps all 9 Expected Deliverables and 12 Prescribed ADBMS Tasks for interactive demonstration.
"""

PRESET_TASKS: list[dict[str, str]] = [
    {
        "id": "task_support_registry",
        "category": "Deliverables",
        "title": "Deliverables Registry: new_fittrack_adbms_support_file",
        "description": "Queries the course deliverables table indexing all 9 Lab Deliverables and 12 ADBMS Syllabus Tasks.",
        "sql": """SELECT file_id, deliverable_no, deliverable_title, task_mapping, file_name, file_path, status
FROM new_fittrack_adbms_support_file
ORDER BY deliverable_no ASC, file_id ASC;""",
    },
    {
        "id": "task_01",
        "category": "Task 1: DDL/DML/TCL",
        "title": "Task 1: Multi-Table Enrollment Transaction Audit",
        "description": "Demonstrates committed ACID records spanning MEMBER_SUBSCRIPTION, MEMBER, MEMBERSHIP_PLAN, PAYMENT, and INVOICE.",
        "sql": """SELECT s.subscription_id, m.full_name, p.plan_name, s.total_amount, s.status, py.payment_mode, i.invoice_number
FROM MEMBER_SUBSCRIPTION s
JOIN MEMBER m ON s.member_id = m.member_id
JOIN MEMBERSHIP_PLAN p ON s.plan_id = p.plan_id
JOIN PAYMENT py ON s.subscription_id = py.subscription_id
JOIN INVOICE i ON py.payment_id = i.payment_id
ORDER BY s.subscription_id DESC
LIMIT 10;""",
    },
    {
        "id": "task_02_1",
        "category": "Task 2: Subqueries",
        "title": "Task 2.1: Nested Subquery (Plans > Average Price)",
        "description": "Identifies premium membership packages priced strictly higher than the global mean package price.",
        "sql": """SELECT plan_id, plan_name, duration_months, base_price
FROM MEMBERSHIP_PLAN
WHERE base_price > (SELECT AVG(base_price) FROM MEMBERSHIP_PLAN)
ORDER BY base_price DESC;""",
    },
    {
        "id": "task_02_2",
        "category": "Task 2: Subqueries",
        "title": "Task 2.2: Correlated Subquery (Latest Booking Per Member)",
        "description": "Evaluates inner aggregate per outer tuple to retrieve every member's latest class reservation.",
        "sql": """SELECT b.booking_id, b.member_id, m.full_name, b.class_id, b.booking_date, b.booking_status
FROM BOOKING b
JOIN MEMBER m ON b.member_id = m.member_id
WHERE b.booking_date = (
    SELECT MAX(sub_b.booking_date)
    FROM BOOKING sub_b
    WHERE sub_b.member_id = b.member_id
)
ORDER BY b.booking_id ASC;""",
    },
    {
        "id": "task_03_1",
        "category": "Task 3: Joins & Sets",
        "title": "Task 3.1: LEFT OUTER JOIN (All Members & Contracts)",
        "description": "Lists every registered member alongside their subscription status, preserving members with zero contracts.",
        "sql": """SELECT m.member_id, m.full_name, m.email, s.subscription_id, s.status, s.total_amount
FROM MEMBER m
LEFT OUTER JOIN MEMBER_SUBSCRIPTION s ON m.member_id = s.member_id
ORDER BY m.member_id ASC;""",
    },
    {
        "id": "task_03_2",
        "category": "Task 3: Joins & Sets",
        "title": "Task 3.2: SELF JOIN (Category Parent-Child Hierarchy)",
        "description": "Self-joins PLAN_CATEGORY to pair specialized disciplines with their parent fitness category.",
        "sql": """SELECT
    child.category_id AS sub_category_id,
    child.category_name AS sub_category_name,
    parent.category_id AS parent_category_id,
    parent.category_name AS parent_category_name
FROM PLAN_CATEGORY child
LEFT JOIN PLAN_CATEGORY parent ON child.parent_category_id = parent.category_id
ORDER BY child.category_id ASC;""",
    },
    {
        "id": "task_03_3",
        "category": "Task 3: Joins & Sets",
        "title": "Task 3.3: EXCEPT Set Operation (Strength-Only Members)",
        "description": "Uses set difference (EXCEPT) to find Strength subscribers who have never enrolled in Cardio tiers.",
        "sql": """SELECT m.member_id, m.full_name
FROM MEMBER m
JOIN MEMBER_SUBSCRIPTION s ON m.member_id = s.member_id
JOIN MEMBERSHIP_PLAN p ON s.plan_id = p.plan_id
WHERE p.category_id IN (602, 605, 606)

EXCEPT

SELECT m.member_id, m.full_name
FROM MEMBER m
JOIN MEMBER_SUBSCRIPTION s ON m.member_id = s.member_id
JOIN MEMBERSHIP_PLAN p ON s.plan_id = p.plan_id
WHERE p.category_id IN (603, 607, 608);""",
    },
    {
        "id": "task_04_1",
        "category": "Task 4: CTE & Recursion",
        "title": "Task 4.1: WITH Clause CTE (Branch Revenue Rankings)",
        "description": "Aggregates subscriptions and gross revenue per gym branch using a named Common Table Expression.",
        "sql": """WITH BranchRevenueCTE AS (
    SELECT
        b.branch_id,
        b.branch_name,
        COUNT(s.subscription_id) AS total_subscriptions,
        COALESCE(SUM(s.total_amount), 0) AS total_revenue
    FROM GYM_BRANCH b
    LEFT JOIN MEMBER_SUBSCRIPTION s ON b.branch_id = s.branch_id
    GROUP BY b.branch_id, b.branch_name
)
SELECT branch_id, branch_name, total_subscriptions, total_revenue
FROM BranchRevenueCTE
ORDER BY total_revenue DESC;""",
    },
    {
        "id": "task_04_2",
        "category": "Task 4: CTE & Recursion",
        "title": "Task 4.2: Recursive CTE (Full Category Tree Paths)",
        "description": "Recursively traverses PLAN_CATEGORY from root nodes down to leaf tiers with breadcrumb paths.",
        "sql": """WITH RECURSIVE CategoryHierarchy AS (
    SELECT
        category_id,
        category_name,
        parent_category_id,
        1 AS depth_level,
        category_name AS full_path
    FROM PLAN_CATEGORY
    WHERE parent_category_id IS NULL

    UNION ALL

    SELECT
        child.category_id,
        child.category_name,
        child.parent_category_id,
        parent.depth_level + 1 AS depth_level,
        parent.full_path || ' -> ' || child.category_name AS full_path
    FROM PLAN_CATEGORY child
    INNER JOIN CategoryHierarchy parent ON child.parent_category_id = parent.category_id
)
SELECT category_id, category_name, parent_category_id, depth_level, full_path
FROM CategoryHierarchy
ORDER BY depth_level, category_id;""",
    },
    {
        "id": "task_05",
        "category": "Task 5: Views",
        "title": "Task 5: Relational Views (Member_Subscription_View)",
        "description": "Queries the pre-compiled virtual relation combining Member profiles, Plans, and active dates.",
        "sql": """SELECT member_id, full_name, plan_name, start_date, end_date, total_amount, subscription_status
FROM Member_Subscription_View
WHERE subscription_status = 'ACTIVE'
ORDER BY subscription_id DESC;""",
    },
    {
        "id": "task_10",
        "category": "Task 10: JSON",
        "title": "Task 10: JSON Path Extraction (Diet & Macros)",
        "description": "Extracts nested JSON attributes (diet_type, protein_grams, hydration_liters) directly inside SQL.",
        "sql": """SELECT
    diet_id,
    member_id,
    plan_name,
    daily_calories,
    json_extract(nutrition_spec_json, '$.diet_type') AS diet_type,
    json_extract(nutrition_spec_json, '$.macros.protein_grams') AS protein_grams,
    json_extract(nutrition_spec_json, '$.hydration_liters') AS water_liters
FROM MEMBER_DIET_PLAN
ORDER BY daily_calories DESC;""",
    },
    {
        "id": "task_11",
        "category": "Task 11: XML",
        "title": "Task 11: Stored XML Orders Inventory",
        "description": "Inspects schema-validated XML Subscription Order documents persisted inside XML_ORDER_STORE.",
        "sql": """SELECT xml_doc_id, order_ref, member_id, schema_type, LENGTH(xml_payload) AS byte_length, created_at
FROM XML_ORDER_STORE
ORDER BY xml_doc_id ASC;""",
    },
]
