# FitTrack: Smart Gym Management System
## Deliverable 1: Problem Definition, Project Objectives & System Architecture

### 1. Problem Statement
Modern fitness centers and multi-branch gym chains face operational and analytical bottlenecks. Traditional gym management relies on fragmented paper registers, disparate spreadsheets, and disconnected third-party POS machines. These disconnected systems lead to:
1. **Inefficient Member Onboarding & Profile Tracking**: Inability to seamlessly maintain member health metrics (BMI, cardiovascular stats, dietary restrictions), active subscriptions, and emergency contact details across gym branches.
2. **Branch & Equipment Inventory Discrepancies**: Uncoordinated inventory of strength/cardio machines, lack of preventive maintenance tracking, and unsynchronized equipment distribution across city centers.
3. **Class Scheduling & Capacity Overbooking**: Chaotic booking workflows for specialized group workouts (CrossFit, Zumba, Pilates, Yoga) causing class overcrowding, trainer allocation clashes, and no waitlist controls.
4. **Subscription, Billing & Refund Inconsistencies**: Financial transaction errors during plan renewal, proration calculations for mid-cycle upgrades, coupon validation failures, and uncoordinated refund processing.
5. **Lack of Advanced Analytics & Semi-Structured Data Storage**: Relational tables struggle to store diverse workout regimens, customizable macronutrient diet charts, and multi-sensor wearable telemetry.

**FitTrack** solves this by establishing an enterprise-grade, Advanced Database Management System (ADBMS) tailored for smart gym chains. FitTrack unites members, personal trainers, branch administrators, and equipment vendors into a unified, transactionally sound, and analytically powerful database-backed web application.

---

### 2. Project Objectives
- **Centralized Multi-Branch Operations**: Deliver an extensible schema supporting multiple gym branches with independent equipment inventories and trainer schedules.
- **Robust Transaction Management (ACID Compliance)**: Guarantee strict consistency during member enrollment, slot bookings, coupon redemption, and fee payment via atomic multi-statement transactions with automated rollback on failure.
- **Advanced Querying & Performance**: Leverage complex nested subqueries, correlated subqueries, set operations, common table expressions (CTEs), and recursive hierarchical queries to provide real-time reporting.
- **Procedural Logic & Exception Handling**: Implement business logic directly inside the database tier via PL/SQL stored procedures, functions, packages, and custom exception handlers.
- **Object-Relational Capabilities**: Integrate Object-Relational Database (ORDBMS) concepts such as User-Defined Types (UDTs), member methods, and type inheritance for health profiling and specialized membership packages.
- **Semi-Structured Data Integration**: Store dynamic nutrition plans and workout telemetry using native JSON columns and document-based XML formats, validated against DTD and XSD schemas, and queried via XPath/XQuery.
- **Interactive Python Web Application**: Provide a Python (FastAPI/SQLAlchemy) interface for member registration, class reservations, plan purchases, and an interactive **Live ADBMS Task Explorer** for professor/evaluator demonstration.

---

### 3. Team Member Work Breakdown (3-Member Group Allocation)

| Team Member | University Roll Number | Role Title | Key Responsibilities & ADBMS Task Ownership |
| :--- | :---: | :--- | :--- |
| **Adwaith Sudheer** | `my.ac.e2mca26001` | Team Lead, Full-Stack & Semi-Structured Data Specialist | - Task 10: JSON in Databases (JSON storage, path queries, `json_set()` updates)<br>- Task 11: XML Databases (DTD, XSD, XPath & DB XML store)<br>- Task 12: JSON vs. XML analysis & Python/FastAPI modular application<br>- Cloud Deployment (GitHub + Render), Test Runner (`run_tests.py`) & Final Report |
| **Pavan Kumar** | `my.ac.e2mca26014` | PL/SQL & Object-Relational Engineer | - Task 5: Relational Views, Updatability & Complex View Restrictions<br>- Task 6: PL/SQL Procedures, Functions & Menu-driven `CASE` Blocks<br>- Task 7: Predefined & User-Defined Exception Handling<br>- Task 8: Object-Relational UDTs, Member Methods (`calculate_bmi`) & Type Inheritance<br>- Task 9: Table Inheritance, Array Types (`TEXT[]`) & `ONLY` Queries |
| **Sonal Yadav** | `my.ac.e2mca26021` | Database Architect & Core SQL Lead | - Deliverable 1–2: Problem Definition, ER Modeling & Relational Schema (3NF/BCNF)<br>- Task 1: 26-Table DDL, Mock Data DML (10 records/table), DCL & TCL (`COMMIT`/`ROLLBACK`)<br>- Task 2: Nested & Correlated Subqueries<br>- Task 3: Joins (`INNER`, `LEFT`, `SELF`) & Set Operations (`UNION`, `INTERSECT`, `EXCEPT`)<br>- Task 4: `EXISTS`, CTEs (`WITH`), and Recursive Category Hierarchy |

---

### 4. Functional Modules Overview

```mermaid
flowchart TD
    subgraph Core Platform
        M1["Module 1: Member Registration & Profile"]
        M2["Module 2: Branch & Equipment Inventory"]
        M3["Module 3: Membership Plans & Packages"]
        M4["Module 4: Trainer Allocation & Class Booking"]
    end
    subgraph Transaction & Analytics
        M5["Module 5: Payment, Billing & Invoicing"]
        M6["Module 6: Workout Regimens & Diet (JSON/XML)"]
        M7["Module 7: Reviews, Ratings & Referral Coupons"]
        M8["Module 8: Admin Analytics & Financial Reports"]
    end
    M1 --> M3 --> M5
    M1 --> M4 --> M5
    M2 --> M4
    M3 --> M6
    M5 --> M7
    M5 --> M8
```

1. **Module 1: Member Registration & Profile Management**: Manages credentials, contact info, multi-branch home gyms, emergency contacts, and personal health metrics.
2. **Module 2: Gym Branch & Equipment Inventory**: Tracks physical branches, fitness equipment categorized by muscle group/cardio, purchase dates, and maintenance alert thresholds.
3. **Module 3: Membership Plans & Packages**: Hierarchical plan structures (Parent categories like Strength/Cardio/Wellness down to Silver, Gold, Platinum, HIIT), duration, and base rates.
4. **Module 4: Trainer Allocation & Class Scheduling**: Trainer certification specializations, hourly billables, class capacities, calendar time slots, and slot booking validations.
5. **Module 5: Billing, Invoicing & Payments**: Transaction tracking across UPI, Credit/Debit Card, and Net Banking; tax/discount computations, order invoice emission, and refund handling.
6. **Module 6: Workout Plans, Nutrition & Semi-Structured Data**: Flexible workout routines and calorie-macronutrient diet plans stored as native JSON and structured XML.
7. **Module 7: Member Feedback, Ratings & Coupons**: Trainer star ratings, qualitative member testimonials, and time-bound promotional discount coupons.
8. **Module 8: Administration, Executive Reporting & Audit**: High-level sales summaries, top spenders, branch revenue rankings, and attendance logs.
