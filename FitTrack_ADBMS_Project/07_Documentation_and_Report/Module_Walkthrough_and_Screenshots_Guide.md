# FitTrack: Smart Gym Management System
## Deliverable 8: Application Module Walkthrough & Evaluation Guide

**Team Members**: Adwaith Sudheer (`MY.P2MCA26001`), Pavan Kumar (`MY.P2MCA26014`), Sonal Yadav (`MY.P2MCA26021`)  
**Submitted To**: Dr. Pushpa B R, Assistant Professor, Department of MCA, Amrita Vishwa Vidyapeetham, Mysuru

This guide documents all 8 live web application modules, how to launch the server locally or via Render, and what evaluators should demonstrate during viva.

---

### 1. How to Launch the Application
From the repository root:
```bash
pip install -r requirements.txt
python main.py
```
Open **`http://127.0.0.1:8000`** in any browser.

---

### 2. All 8 Live Application Modules

```mermaid
flowchart LR
    H["FitTrack Pro (8 Tabs)"] --> T1["1. Executive Dashboard"]
    H --> T2["2. Member Profiles"]
    H --> T3["3. Packages & Cart"]
    H --> T4["4. Classes & Attendance"]
    H --> T5["5. Trainers & Reviews"]
    H --> T6["6. Branch Inventory"]
    H --> T7["7. Invoices & Refunds"]
    H --> T8["8. ADBMS Task Explorer"]
```

1. **Executive Dashboard (`#tab-analytics`)**: Live SQL-driven KPIs (`Gross Revenue`, `Enrolled Members`, `Active Subscriptions`, `Certified Trainers`), dynamic Chart.js charts populated via `GROUP BY` SQL queries, and a 4-way relational contract ledger.
2. **Member Profiles (`#tab-members`)**: Atomic multi-table onboarding (`MEMBER`, `MEMBER_PROFILE`, `SUBSCRIPTION_CART`), live search across all 10 branches, ORDBMS BMI calculation, and editable `Profile & BMI` modal updating physical measurements and semi-structured medical JSON.
3. **Packages & Cart (`#tab-plans`)**: Filterable package cards rendering JSON perks (`tier`, `pt_sessions_included`, `guest_passes`, `spa_access`), persistent shopping cart (`SUBSCRIPTION_CART`, `CART_ITEM`), live `COUPON` table validation (rejects expired codes like `DIWALI25` and accepts `FITFIRST10`, `ANNUALGOLD20`), and atomic 18% GST checkout.
4. **Classes & Attendance (`#tab-classes`)**: Live scheduled classes with remaining capacity (`max_capacity - confirmed`), duplicate-booking guard, cancellation with seat restoration, and Branch Turnstile Check-In / Check-Out logged in `ATTENDANCE_LOG`.
5. **Trainers & Reviews (`#tab-trainers`)**: Coach directory with dynamic `AVG(rating)` and review count, plus evaluation form enforcing `CHECK (rating BETWEEN 1 AND 5)`.
6. **Branch Inventory (`#tab-equipment`)**: Machine/apparatus inventory joined with branches and suppliers; inline dropdown updates condition status (`OPERATIONAL`, `UNDER_MAINTENANCE`, `RETIRED`).
7. **Invoices & Refunds (`#tab-billing`)**: 18% GST tax invoices ledger and bounded refund modal verifying refund totals do not exceed original payments.
8. **ADBMS Task Explorer (`#tab-adbms_console`)**:
   - One-click **Deliverables Registry** (`SELECT * FROM new_fittrack_adbms_support_file`) returning all 13 file mappings.
   - Interactive SQL console with preset buttons for all **12 Syllabus Tasks** and CSV export.
   - **Task 10 Live JSON Updater**: Runs SQL `json_set()` in-place updates on `MEMBER_DIET_PLAN`.
   - **Task 11 XML XPath Runner**: Executes XPath queries (e.g. `.//Item`) directly on `XML_ORDER_STORE`.

---

### 3. Live Visual Module Captures
Captured live from the running FastAPI web server and embedded inside the presentation deck (`FitTrack_ADBMS_Presentation.pptx`) and report (`FitTrack_ADBMS_Project_Report.docx`):
- `screenshots/01_dashboard.png` — Executive Dashboard & Live SQL Charts
- `screenshots/02_members.png` — Member Onboarding & BMI Directory
- `screenshots/03_plans_cart.png` — Membership Packages & Cart Checkout
- `screenshots/04_classes_attendance.png` — Classes, Reservations & Turnstile Attendance
- `screenshots/05_adbms_explorer.png` — ADBMS Task Explorer, Deliverables Registry, JSON & XML Labs
