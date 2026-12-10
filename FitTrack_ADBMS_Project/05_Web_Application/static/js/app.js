/**
 * FitTrack Enterprise UI Controller.
 * Zero inline HTML event handlers; uses clean DOM event delegation and state synchronization.
 */

import { api, escapeHtml, formatInr, showToast } from "./api.js";
import { renderDashboardCharts } from "./charts.js";
import { state } from "./state.js";

function statusBadge(status) {
    const s = String(status || "").toUpperCase();
    if (["ACTIVE", "CONFIRMED", "OPERATIONAL", "AVAILABLE", "PROCESSED", "SUCCESS"].includes(s)) {
        return `<span class="badge badge-active">${escapeHtml(s)}</span>`;
    }
    if (["CANCELLED", "RETIRED", "FAILED", "REJECTED"].includes(s)) {
        return `<span class="badge badge-cancelled">${escapeHtml(s)}</span>`;
    }
    if (["UNDER_MAINTENANCE", "IN_SESSION", "EXPIRED", "REQUESTED", "PENDING"].includes(s)) {
        return `<span class="badge badge-warning">${escapeHtml(s)}</span>`;
    }
    return `<span class="badge badge-info">${escapeHtml(s)}</span>`;
}

export function openModal(modalId) {
    const el = document.getElementById(modalId);
    if (el) el.classList.add("active");
}

export function closeModal(modalId) {
    const el = document.getElementById(modalId);
    if (el) el.classList.remove("active");
}

export function switchTab(tabId) {
    if (!document.getElementById(`tab-${tabId}`)) return;
    state.activeTab = tabId;

    document.querySelectorAll(".tab-section").forEach((sec) => {
        sec.classList.toggle("active", sec.id === `tab-${tabId}`);
    });

    document.querySelectorAll(".nav-link").forEach((btn) => {
        btn.classList.toggle("active", btn.dataset.tab === tabId);
    });

    const url = new URL(window.location.href);
    url.searchParams.set("tab", tabId);
    window.history.replaceState({}, "", url);

    refreshTabData(tabId);
}

async function refreshTabData(tabId) {
    try {
        if (tabId === "analytics") await loadDashboard();
        else if (tabId === "members") await loadMembers();
        else if (tabId === "plans") await Promise.all([loadPlans(), loadCart()]);
        else if (tabId === "classes") await Promise.all([loadClasses(), loadBookings(), loadAttendance()]);
        else if (tabId === "trainers") await Promise.all([loadTrainers(), loadReviews()]);
        else if (tabId === "equipment") await loadEquipment();
        else if (tabId === "billing") await Promise.all([loadInvoices(), loadRefunds()]);
        else if (tabId === "adbms_console") await Promise.all([loadADBMSConsole(), loadDietPlans(), loadXmlOrders()]);
    } catch (err) {
        showToast("error", "Refresh Failed", err.message);
    }
}

// ============================================================================
// 1. Dashboard & Reference Bootstrapping
// ============================================================================
async function loadBranches() {
    state.branches = await api.get("/api/branches");
    const branchOptions = state.branches
        .map((b) => `<option value="${b.branch_id}">${escapeHtml(b.branch_name)} (${escapeHtml(b.city)})</option>`)
        .join("");

    ["member-branch", "attendance-branch", "checkout-branch", "modal-branch-select"].forEach((id) => {
        const el = document.getElementById(id);
        if (el) el.innerHTML = branchOptions;
    });
}

async function loadCoupons() {
    state.coupons = await api.get("/api/coupons");
    const el = document.getElementById("available-coupons-hint");
    if (el) {
        const active = state.coupons.filter((c) => c.is_active).slice(0, 4);
        el.textContent = "Active Coupons: " + active.map((c) => `${c.coupon_code} (${c.discount_percentage}%)`).join(" | ");
    }
}

async function loadDashboard() {
    const data = await api.get("/api/dashboard/stats");
    document.getElementById("kpi-rev").textContent = formatInr(data.gross_revenue);
    document.getElementById("kpi-members-count").textContent = data.total_members;
    document.getElementById("kpi-subs-count").textContent = data.active_subscriptions;
    document.getElementById("kpi-trainers-count").textContent = data.available_trainers;

    const tbody = document.getElementById("tbody-active-subs");
    const contracts = data.recent_contracts || [];
    if (contracts.length === 0) {
        tbody.innerHTML = `<tr><td colspan="7" style="text-align:center;color:var(--text-muted);">No contracts recorded.</td></tr>`;
    } else {
        tbody.innerHTML = contracts
            .map(
                (r) => `
            <tr>
                <td>#${r.subscription_id}</td>
                <td><strong>${escapeHtml(r.member_name)}</strong></td>
                <td>${escapeHtml(r.plan_name)}</td>
                <td>${escapeHtml(r.validity)}</td>
                <td>${formatInr(r.total_amount)}</td>
                <td><span class="badge badge-info">${escapeHtml(r.payment_mode)}</span></td>
                <td>${statusBadge(r.status)}</td>
            </tr>`
            )
            .join("");
    }

    renderDashboardCharts(data.charts);
}

// ============================================================================
// 2. Members & Editable Health Profile
// ============================================================================
async function loadMembers() {
    state.members = await api.get("/api/members");
    renderMembersTable(state.members);
    syncGlobalMemberDropdown();
}

function syncGlobalMemberDropdown() {
    const select = document.getElementById("global-member-select");
    if (!select) return;
    select.innerHTML = state.members
        .map((m) => `<option value="${m.member_id}">${escapeHtml(m.full_name)} (#${m.member_id})</option>`)
        .join("");

    if (state.members.some((m) => m.member_id === state.activeMemberId)) {
        select.value = String(state.activeMemberId);
    } else if (state.members.length > 0) {
        state.activeMemberId = state.members[0].member_id;
        select.value = String(state.activeMemberId);
    }
}

function renderMembersTable(list) {
    const tbody = document.getElementById("tbody-members");
    const q = (document.getElementById("search-members")?.value || "").trim().toLowerCase();
    const filtered = q
        ? list.filter(
              (m) =>
                  m.full_name.toLowerCase().includes(q) ||
                  m.email.toLowerCase().includes(q) ||
                  m.branch_name.toLowerCase().includes(q)
          )
        : list;

    tbody.innerHTML = filtered
        .map(
            (m) => `
        <tr>
            <td>#${m.member_id}</td>
            <td><strong>${escapeHtml(m.full_name)}</strong></td>
            <td>${escapeHtml(m.email)}</td>
            <td>${escapeHtml(m.phone)}</td>
            <td>${escapeHtml(m.branch_name)}</td>
            <td><strong>${m.calculated_bmi ? `${m.calculated_bmi} (${escapeHtml(m.bmi_category)})` : "N/A"}</strong></td>
            <td>${statusBadge(m.role)}</td>
            <td>
                <button class="btn btn-outline btn-sm" data-action="view-profile" data-id="${m.member_id}">
                    Profile & BMI
                </button>
            </td>
        </tr>`
        )
        .join("");
}

function openMemberProfileModal(memberId) {
    const m = state.members.find((x) => x.member_id === memberId);
    if (!m) return;
    state.activeProfileMember = m;

    const notes = m.medical_notes || {};
    document.getElementById("profile-summary-block").innerHTML = `
        <div style="margin-bottom:0.45rem;"><strong>Name:</strong> ${escapeHtml(m.full_name)} (#${m.member_id})</div>
        <div style="margin-bottom:0.45rem;"><strong>Contact:</strong> ${escapeHtml(m.email)} | ${escapeHtml(m.phone)}</div>
        <div style="margin-bottom:0.45rem;"><strong>Home Branch:</strong> ${escapeHtml(m.branch_name)}</div>
        <div style="margin-bottom:0.45rem;"><strong>Calculated BMI:</strong>
            <span style="color:#34D399; font-weight:700;">${m.calculated_bmi || "N/A"} (${escapeHtml(m.bmi_category)})</span>
        </div>
        <div style="margin-top:0.75rem;">
            <strong style="font-size:0.78rem; color:var(--text-muted);">Semi-Structured Medical Notes JSON:</strong>
            <pre class="pre-code" style="margin-top:0.35rem;">${escapeHtml(JSON.stringify(notes, null, 2))}</pre>
        </div>
    `;

    document.getElementById("edit-prof-height").value = m.height_cm || 172;
    document.getElementById("edit-prof-weight").value = m.weight_kg || 70;
    document.getElementById("edit-prof-emergency").value = m.emergency_contact || m.phone;
    document.getElementById("edit-prof-goal").value = notes.fitness_goal || "general_fitness";
    openModal("profile-modal");
}

async function handleMemberRegistration(e) {
    e.preventDefault();
    try {
        const payload = {
            full_name: document.getElementById("member-name").value.trim(),
            email: document.getElementById("member-email").value.trim(),
            phone: document.getElementById("member-phone").value.trim(),
            branch_id: parseInt(document.getElementById("member-branch").value, 10),
            role: document.getElementById("member-role").value,
            height_cm: parseFloat(document.getElementById("member-height").value) || 172,
            weight_kg: parseFloat(document.getElementById("member-weight").value) || 70,
            fitness_goal: document.getElementById("member-goal").value.trim() || "general_fitness",
        };
        const res = await api.post("/api/members", payload);
        showToast("success", "Member Enrolled", res.message);
        e.target.reset();
        state.activeMemberId = res.member_id;
        await Promise.all([loadMembers(), loadDashboard()]);
    } catch (err) {
        showToast("error", "Enrollment Rejected", err.message);
    }
}

async function handleProfileUpdate(e) {
    e.preventDefault();
    if (!state.activeProfileMember) return;
    try {
        const payload = {
            height_cm: parseFloat(document.getElementById("edit-prof-height").value),
            weight_kg: parseFloat(document.getElementById("edit-prof-weight").value),
            emergency_contact: document.getElementById("edit-prof-emergency").value.trim(),
            fitness_goal: document.getElementById("edit-prof-goal").value.trim(),
        };
        const res = await api.put(`/api/members/${state.activeProfileMember.member_id}/profile`, payload);
        showToast("success", "Profile Updated", res.message);
        closeModal("profile-modal");
        await loadMembers();
    } catch (err) {
        showToast("error", "Update Failed", err.message);
    }
}

// ============================================================================
// 3. Plans, Shopping Cart & DB-Validated Checkout
// ============================================================================
async function loadPlans() {
    state.plans = await api.get("/api/plans");
    renderPlansGrid(state.plans);
}

function renderPlansGrid(plans) {
    const q = (document.getElementById("search-plans")?.value || "").trim().toLowerCase();
    const filtered = q
        ? plans.filter(
              (p) =>
                  p.plan_name.toLowerCase().includes(q) ||
                  p.category_name.toLowerCase().includes(q) ||
                  (p.description || "").toLowerCase().includes(q)
          )
        : plans;

    const container = document.getElementById("plans-container");
    container.innerHTML = filtered
        .map((p) => {
            const s = p.specifications || {};
            return `
            <div class="plan-card">
                <div>
                    <span class="plan-category-tag">${escapeHtml(p.category_name)}</span>
                    <div class="plan-name">${escapeHtml(p.plan_name)}</div>
                    <div class="plan-price-row">
                        <span class="currency">INR</span>
                        <span class="amount">${Number(p.base_price).toLocaleString("en-IN")}</span>
                        <span class="duration">/ ${p.duration_months} mo</span>
                    </div>
                    <p style="font-size:0.83rem; color:var(--text-muted); line-height:1.5;">${escapeHtml(p.description)}</p>
                    <ul class="spec-list">
                        <li class="spec-item"><span>Tier Level</span><strong>${escapeHtml(s.tier || "Standard")}</strong></li>
                        <li class="spec-item"><span>PT Sessions</span><strong>${s.pt_sessions_included ?? 0} Sessions</strong></li>
                        <li class="spec-item"><span>Guest Passes</span><strong>${s.guest_passes ?? 0} Vouchers</strong></li>
                        <li class="spec-item"><span>Spa & Recovery</span><strong>${s.spa_access ? "Included" : "Standard"}</strong></li>
                    </ul>
                </div>
                <div class="plan-actions">
                    <button class="btn btn-outline btn-sm" data-action="add-to-cart" data-id="${p.plan_id}">
                        Add to Cart
                    </button>
                    <button class="btn btn-sm" data-action="direct-checkout" data-id="${p.plan_id}">
                        Enroll Now
                    </button>
                </div>
            </div>`;
        })
        .join("");
}

async function loadCart() {
    state.cart = await api.get(`/api/cart/${state.activeMemberId}`);
    const container = document.getElementById("cart-items-list");
    const subtotalEl = document.getElementById("cart-subtotal");

    if (!state.cart.items || state.cart.items.length === 0) {
        container.innerHTML = `<div style="color:var(--text-muted); font-size:0.84rem; padding:1rem 0;">Cart is empty for member #${state.activeMemberId}.</div>`;
    } else {
        container.innerHTML = state.cart.items
            .map(
                (item) => `
            <div class="cart-item-row">
                <div>
                    <div style="font-weight:700; font-size:0.88rem; color:#FFF;">${escapeHtml(item.plan_name)}</div>
                    <div style="font-size:0.78rem; color:var(--text-muted);">Qty: ${item.quantity} | ${formatInr(item.line_total)}</div>
                </div>
                <button class="btn btn-danger-outline btn-sm" data-action="remove-cart-item" data-id="${item.cart_item_id}">
                    Remove
                </button>
            </div>`
            )
            .join("");
    }
    subtotalEl.textContent = formatInr(state.cart.subtotal || 0);
}

async function handleAddToCart(planId) {
    try {
        const res = await api.post("/api/cart/items", {
            member_id: state.activeMemberId,
            plan_id: planId,
            quantity: 1,
        });
        showToast("success", "Cart Updated", res.message);
        await loadCart();
    } catch (err) {
        showToast("error", "Cart Error", err.message);
    }
}

async function handleRemoveCartItem(cartItemId) {
    try {
        await api.del(`/api/cart/items/${cartItemId}`);
        showToast("success", "Removed", "Removed plan from shopping cart.");
        await loadCart();
    } catch (err) {
        showToast("error", "Error", err.message);
    }
}

async function handleCartCheckout() {
    if (!state.cart.items || state.cart.items.length === 0) {
        showToast("error", "Empty Cart", "Add at least one membership plan before checkout.");
        return;
    }
    try {
        const res = await api.post("/api/cart/checkout", {
            member_id: state.activeMemberId,
            branch_id: parseInt(document.getElementById("checkout-branch").value, 10) || 101,
            payment_mode: document.getElementById("cart-payment-mode").value,
            coupon_code: document.getElementById("cart-coupon-input").value.trim() || null,
        });
        showToast("success", "Cart Settled Atomically", `Invoice ${res.invoice_number} issued (${formatInr(res.amount_paid)}).`);
        document.getElementById("cart-coupon-input").value = "";
        await Promise.all([loadCart(), loadDashboard(), loadInvoices()]);
    } catch (err) {
        showToast("error", "Checkout Rolled Back", err.message);
    }
}

function openCheckoutModal(planId) {
    const plan = state.plans.find((x) => x.plan_id === planId);
    const member = state.members.find((x) => x.member_id === state.activeMemberId);
    if (!plan) return;

    state.activeCheckoutPlan = plan;
    document.getElementById("modal-member-name").textContent = member ? `${member.full_name} (#${member.member_id})` : `Member #${state.activeMemberId}`;
    document.getElementById("modal-plan-name").textContent = plan.plan_name;
    document.getElementById("coupon-input").value = "";

    updateModalPricingPreview(Number(plan.base_price), 0);
    openModal("checkout-modal");
}

function updateModalPricingPreview(base, discount) {
    const taxable = Math.max(0, base - discount);
    const tax = taxable * 0.18;
    const total = taxable + tax;
    document.getElementById("modal-base-price").textContent = formatInr(base);
    document.getElementById("modal-discount-amt").textContent = `- ${formatInr(discount)}`;
    document.getElementById("modal-tax-amt").textContent = formatInr(tax);
    document.getElementById("modal-final-total").textContent = formatInr(total);
}

async function handleModalCouponApply() {
    if (!state.activeCheckoutPlan) return;
    const code = document.getElementById("coupon-input").value.trim();
    if (!code) {
        updateModalPricingPreview(Number(state.activeCheckoutPlan.base_price), 0);
        return;
    }
    try {
        const res = await api.post("/api/coupons/validate", {
            coupon_code: code,
            base_amount: Number(state.activeCheckoutPlan.base_price),
        });
        updateModalPricingPreview(res.base_amount, res.discount_amount);
        showToast("success", "Coupon Validated", `${res.coupon_code} applied: ${res.discount_percentage}% off.`);
    } catch (err) {
        updateModalPricingPreview(Number(state.activeCheckoutPlan.base_price), 0);
        showToast("error", "Invalid Coupon", err.message);
    }
}

async function handleConfirmDirectCheckout() {
    if (!state.activeCheckoutPlan) return;
    try {
        const res = await api.post("/api/subscribe", {
            member_id: state.activeMemberId,
            plan_id: state.activeCheckoutPlan.plan_id,
            branch_id: parseInt(document.getElementById("modal-branch-select").value, 10) || 101,
            payment_mode: document.getElementById("modal-payment-mode").value,
            coupon_code: document.getElementById("coupon-input").value.trim() || null,
        });
        closeModal("checkout-modal");
        showToast("success", "Transaction Committed", res.message);
        await Promise.all([loadDashboard(), loadInvoices()]);
        switchTab("analytics");
    } catch (err) {
        showToast("error", "Transaction Rolled Back", err.message);
    }
}

// ============================================================================
// 4. Classes, Reservations & Attendance Check-In
// ============================================================================
async function loadClasses() {
    state.classes = await api.get("/api/classes");
    renderClassesTable(state.classes);
}

function renderClassesTable(list) {
    const q = (document.getElementById("search-classes")?.value || "").trim().toLowerCase();
    const filtered = q
        ? list.filter(
              (c) =>
                  c.class_name.toLowerCase().includes(q) ||
                  c.trainer_name.toLowerCase().includes(q) ||
                  c.branch_name.toLowerCase().includes(q)
          )
        : list;

    document.getElementById("tbody-classes").innerHTML = filtered
        .map((c) => {
            const disabled = c.status === "CANCELLED" || c.available_slots <= 0 ? "disabled" : "";
            const label = c.status === "CANCELLED" ? "Unavailable" : c.available_slots <= 0 ? "Full" : "Reserve Seat";
            return `
            <tr>
                <td>#${c.class_id}</td>
                <td><strong>${escapeHtml(c.class_name)}</strong></td>
                <td>${escapeHtml(c.trainer_name)}</td>
                <td>${escapeHtml(c.branch_name)}</td>
                <td>${escapeHtml(c.start_time)}</td>
                <td><strong style="color:${c.available_slots > 0 ? "#34D399" : "#F87171"}">${c.available_slots} / ${c.max_capacity}</strong></td>
                <td>${statusBadge(c.status)}</td>
                <td>
                    <button class="btn btn-sm" ${disabled} data-action="book-class" data-id="${c.class_id}">
                        ${label}
                    </button>
                </td>
            </tr>`;
        })
        .join("");
}

async function loadBookings() {
    state.bookings = await api.get("/api/bookings");
    document.getElementById("tbody-bookings").innerHTML = state.bookings
        .map(
            (b) => `
        <tr>
            <td>#${b.booking_id}</td>
            <td><strong>${escapeHtml(b.member_name)}</strong></td>
            <td>${escapeHtml(b.class_name)}</td>
            <td>${escapeHtml(b.branch_name)}</td>
            <td>${escapeHtml(b.trainer_name)}</td>
            <td>${escapeHtml(b.booking_date)}</td>
            <td>${statusBadge(b.booking_status)}</td>
            <td>
                ${
                    b.booking_status === "CONFIRMED"
                        ? `<button class="btn btn-danger-outline btn-sm" data-action="cancel-booking" data-id="${b.booking_id}">Cancel</button>`
                        : `<span style="color:var(--text-dim); font-size:0.78rem;">Closed</span>`
                }
            </td>
        </tr>`
        )
        .join("");
}

async function handleBookClass(classId) {
    try {
        const res = await api.post("/api/book", {
            member_id: state.activeMemberId,
            class_id: classId,
        });
        showToast("success", "Seat Reserved", res.message);
        await Promise.all([loadClasses(), loadBookings()]);
    } catch (err) {
        showToast("error", "Reservation Blocked", err.message);
    }
}

async function handleCancelBooking(bookingId) {
    try {
        const res = await api.post("/api/bookings/cancel", { booking_id: bookingId });
        showToast("success", "Booking Cancelled", res.message);
        await Promise.all([loadClasses(), loadBookings()]);
    } catch (err) {
        showToast("error", "Cancellation Error", err.message);
    }
}

async function loadAttendance() {
    state.attendance = await api.get("/api/attendance");
    document.getElementById("tbody-attendance").innerHTML = state.attendance
        .map(
            (a) => `
        <tr>
            <td>#${a.log_id}</td>
            <td><strong>${escapeHtml(a.member_name)}</strong></td>
            <td>${escapeHtml(a.branch_name)}</td>
            <td>${escapeHtml(a.check_in_time)}</td>
            <td>${a.check_out_time ? escapeHtml(a.check_out_time) : `<span class="badge badge-warning">IN GYM</span>`}</td>
            <td>
                ${
                    !a.check_out_time
                        ? `<button class="btn btn-outline btn-sm" data-action="checkout-visit" data-id="${a.log_id}">Check Out</button>`
                        : `<span style="color:var(--text-dim); font-size:0.78rem;">Completed</span>`
                }
            </td>
        </tr>`
        )
        .join("");
}

async function handleCheckIn() {
    try {
        const branchId = parseInt(document.getElementById("attendance-branch").value, 10) || 101;
        const res = await api.post("/api/attendance/checkin", {
            member_id: state.activeMemberId,
            branch_id: branchId,
        });
        showToast("success", "Turnstile Check-In", res.message);
        await loadAttendance();
    } catch (err) {
        showToast("error", "Check-In Blocked", err.message);
    }
}

async function handleCheckOut(logId) {
    try {
        const res = await api.post(`/api/attendance/${logId}/checkout`, {});
        showToast("success", "Checked Out", res.message);
        await loadAttendance();
    } catch (err) {
        showToast("error", "Check-Out Error", err.message);
    }
}

// ============================================================================
// 5. Trainers & Reviews
// ============================================================================
async function loadTrainers() {
    state.trainers = await api.get("/api/trainers");
    document.getElementById("tbody-trainers").innerHTML = state.trainers
        .map(
            (t) => `
        <tr>
            <td>#${t.trainer_id}</td>
            <td><strong>${escapeHtml(t.full_name)}</strong></td>
            <td>${escapeHtml(t.specialization)}</td>
            <td>${formatInr(t.hourly_rate)}/hr</td>
            <td>${escapeHtml(t.branch_name)}</td>
            <td><strong style="color:#FBBF24;">${t.avg_rating} / 5.0</strong> (${t.total_reviews})</td>
            <td>${statusBadge(t.availability_status)}</td>
            <td>
                <button class="btn btn-outline btn-sm" data-action="select-trainer-review" data-id="${t.trainer_id}">
                    Evaluate
                </button>
            </td>
        </tr>`
        )
        .join("");

    const select = document.getElementById("review-trainer-select");
    if (select) {
        select.innerHTML = state.trainers
            .map((t) => `<option value="${t.trainer_id}">${escapeHtml(t.full_name)} - ${escapeHtml(t.specialization)}</option>`)
            .join("");
    }
}

async function loadReviews() {
    state.reviews = await api.get("/api/reviews");
    document.getElementById("tbody-reviews").innerHTML = state.reviews
        .map(
            (r) => `
        <tr>
            <td>#${r.review_id}</td>
            <td><strong>${escapeHtml(r.member_name)}</strong></td>
            <td>${escapeHtml(r.trainer_name)}</td>
            <td><strong style="color:#FBBF24;">${r.rating} / 5</strong></td>
            <td>${escapeHtml(r.comments)}</td>
            <td>${escapeHtml(r.review_date)}</td>
        </tr>`
        )
        .join("");
}

async function handleReviewSubmission(e) {
    e.preventDefault();
    try {
        const res = await api.post("/api/reviews", {
            member_id: state.activeMemberId,
            trainer_id: parseInt(document.getElementById("review-trainer-select").value, 10),
            rating: parseInt(document.getElementById("review-rating").value, 10),
            comments: document.getElementById("review-comments").value.trim(),
        });
        showToast("success", "Evaluation Saved", res.message);
        document.getElementById("review-comments").value = "";
        await Promise.all([loadTrainers(), loadReviews()]);
    } catch (err) {
        showToast("error", "Submission Error", err.message);
    }
}

// ============================================================================
// 6. Branch Equipment Inventory
// ============================================================================
async function loadEquipment() {
    state.equipment = await api.get("/api/equipment");
    renderEquipmentTable(state.equipment);
}

function renderEquipmentTable(list) {
    const q = (document.getElementById("search-equipment")?.value || "").trim().toLowerCase();
    const filtered = q
        ? list.filter(
              (e) =>
                  e.equipment_name.toLowerCase().includes(q) ||
                  e.category.toLowerCase().includes(q) ||
                  e.branch_name.toLowerCase().includes(q)
          )
        : list;

    document.getElementById("tbody-equipment").innerHTML = filtered
        .map(
            (e) => `
        <tr>
            <td>#${e.equipment_id}</td>
            <td><strong>${escapeHtml(e.equipment_name)}</strong></td>
            <td>${escapeHtml(e.category)}</td>
            <td>${escapeHtml(e.branch_name)}</td>
            <td>${escapeHtml(e.vendor_name)}</td>
            <td><strong>${e.quantity} Units</strong></td>
            <td>${statusBadge(e.condition_status)}</td>
            <td>
                <select class="input-control" data-action="update-equipment-status" data-id="${e.equipment_id}" style="min-width:170px; padding:0.35rem 0.6rem; font-size:0.8rem;">
                    <option value="OPERATIONAL" ${e.condition_status === "OPERATIONAL" ? "selected" : ""}>OPERATIONAL</option>
                    <option value="UNDER_MAINTENANCE" ${e.condition_status === "UNDER_MAINTENANCE" ? "selected" : ""}>UNDER_MAINTENANCE</option>
                    <option value="RETIRED" ${e.condition_status === "RETIRED" ? "selected" : ""}>RETIRED</option>
                </select>
            </td>
        </tr>`
        )
        .join("");
}

async function handleEquipmentStatusChange(equipmentId, newStatus) {
    try {
        const res = await api.post("/api/equipment/status", {
            equipment_id: equipmentId,
            condition_status: newStatus,
        });
        showToast("success", "Condition Updated", res.message);
        await loadEquipment();
    } catch (err) {
        showToast("error", "Update Failed", err.message);
    }
}

// ============================================================================
// 7. Invoices & Refunds
// ============================================================================
async function loadInvoices() {
    state.invoices = await api.get("/api/invoices");
    document.getElementById("tbody-invoices").innerHTML = state.invoices
        .map(
            (inv) => `
        <tr>
            <td><strong>${escapeHtml(inv.invoice_number)}</strong></td>
            <td>${escapeHtml(inv.member_name)}</td>
            <td>${escapeHtml(inv.invoice_date)}</td>
            <td>${inv.tax_rate_percent}%</td>
            <td>${formatInr(inv.tax_amount)}</td>
            <td><strong style="color:#FFF;">${formatInr(inv.final_total)}</strong></td>
            <td><span class="badge badge-info">${escapeHtml(inv.payment_mode)}</span></td>
            <td>
                <button class="btn btn-danger-outline btn-sm" data-action="open-refund" data-payment-id="${inv.payment_id}" data-amount="${inv.final_total}">
                    Request Refund
                </button>
            </td>
        </tr>`
        )
        .join("");
}

async function loadRefunds() {
    state.refunds = await api.get("/api/refunds");
    document.getElementById("tbody-refunds").innerHTML = state.refunds
        .map(
            (r) => `
        <tr>
            <td>#${r.refund_id}</td>
            <td>Payment #${r.payment_id}</td>
            <td><strong>${escapeHtml(r.member_name)}</strong></td>
            <td>${formatInr(r.refund_amount)}</td>
            <td>${escapeHtml(r.refund_reason)}</td>
            <td>${statusBadge(r.refund_status)}</td>
            <td>${escapeHtml(r.refund_date)}</td>
        </tr>`
        )
        .join("");
}

async function handleRefundSubmit(e) {
    e.preventDefault();
    try {
        const res = await api.post("/api/refunds", {
            payment_id: parseInt(document.getElementById("refund-payment-id").value, 10),
            refund_amount: parseFloat(document.getElementById("refund-amount").value),
            refund_reason: document.getElementById("refund-reason").value.trim(),
        });
        showToast("success", "Refund Settled", res.message);
        closeModal("refund-modal");
        document.getElementById("refund-reason").value = "";
        await loadRefunds();
    } catch (err) {
        showToast("error", "Refund Denied", err.message);
    }
}

// ============================================================================
// 8. ADBMS Task Explorer, Task 10 (JSON), Task 11 (XML XPath) & Support File
// ============================================================================
let activeUnitFilter = "All";

function renderPresetPills() {
    const container = document.getElementById("task-pills-container");
    if (!container) return;
    container.innerHTML = state.presetTasks
        .map((t, idx) => {
            if (activeUnitFilter !== "All" && t.unit !== activeUnitFilter) return "";
            return `<button type="button" class="task-pill" data-action="select-preset-task" data-idx="${idx}">${escapeHtml(t.title)}</button>`;
        })
        .join("");
}

function renderVivaMapTable() {
    const tbody = document.getElementById("tbody-viva-map");
    if (!tbody) return;
    tbody.innerHTML = state.presetTasks
        .map(
            (t, idx) => `
        <tr>
            <td><strong>${escapeHtml(t.title)}</strong><br><small style="color:var(--text-muted);">${escapeHtml(t.course_ref || t.category)}</small></td>
            <td style="font-size:0.8rem;">${escapeHtml(t.where_used || "FitTrack ADBMS Platform")}</td>
            <td><span class="badge badge-info">${escapeHtml(t.code_dialect || "SQL")}</span></td>
            <td><button type="button" class="btn btn-sm" data-action="demo-viva-topic" data-idx="${idx}">Demo Now</button></td>
        </tr>`
        )
        .join("");
}

async function loadADBMSConsole() {
    if (state.presetTasks.length === 0) {
        state.presetTasks = await api.get("/api/adbms/tasks");
        const unitRow = document.getElementById("unit-filter-row");
        if (unitRow) {
            const units = ["All", ...new Set(state.presetTasks.map((t) => t.unit || "General"))];
            unitRow.innerHTML = units
                .map(
                    (u) =>
                        `<button type="button" class="unit-chip ${u === activeUnitFilter ? "active" : ""}" data-action="filter-adbms-unit" data-unit="${escapeHtml(u)}">${escapeHtml(u)}</button>`
                )
                .join("");
        }
        renderVivaMapTable();
        renderPresetPills();
        if (state.presetTasks.length > 0) {
            await selectPresetTask(0);
        }
    }
}

async function selectPresetTask(index) {
    document.querySelectorAll(".task-pill").forEach((pill) => {
        pill.classList.toggle("active", parseInt(pill.dataset.idx, 10) === index);
    });
    const task = state.presetTasks[index];
    if (!task) return;
    const courseBadge = task.course_ref ? `<span class="course-ref-tag">${escapeHtml(task.course_ref)}</span>` : "";
    const whereHtml = task.where_used ? `<div style="margin-top:0.35rem; color:#A7F3D0; font-size:0.79rem;"><strong>Where Used:</strong> ${escapeHtml(task.where_used)}</div>` : "";
    document.getElementById("task-meta-banner").innerHTML = `${courseBadge}<strong>${escapeHtml(task.title)}:</strong> ${escapeHtml(task.description)}${whereHtml}`;
    document.getElementById("sql-editor").value = task.sql;

    const dialectEl = document.getElementById("ref-code-dialect");
    const viewerEl = document.getElementById("ref-code-viewer");
    if (dialectEl) dialectEl.textContent = `Dialect / Artifact: ${task.code_dialect || "SQL"}  (${task.course_ref || task.category})`;
    if (viewerEl) viewerEl.textContent = task.reference_code || task.sql;

    await executeCurrentQuery();
}

async function loadSupportFilesDirect() {
    switchTab("adbms_console");
    if (state.presetTasks.length > 0) {
        activeUnitFilter = "All";
        document.querySelectorAll(".unit-chip").forEach((ch) => ch.classList.toggle("active", ch.dataset.unit === "All"));
        renderPresetPills();
        await selectPresetTask(0);
        return;
    }
    document.getElementById("sql-editor").value = `SELECT file_id, deliverable_no, deliverable_title, task_mapping, file_name, file_path, status\nFROM new_fittrack_adbms_support_file\nORDER BY deliverable_no ASC, file_id ASC;`;
    document.getElementById("task-meta-banner").innerHTML =
        "<strong>Course Deliverables Registry:</strong> Executing <code>SELECT * FROM new_fittrack_adbms_support_file</code>.";
    await executeCurrentQuery();
}

async function executeCurrentQuery() {
    const sql = document.getElementById("sql-editor").value.trim();
    if (!sql) {
        showToast("error", "Empty Query", "Enter an SQL statement first.");
        return;
    }

    const badge = document.getElementById("query-speed-badge");
    badge.textContent = "Executing query...";

    try {
        const res = await api.post("/api/adbms/run_query", { sql });
        if (res.status === "success") {
            badge.innerHTML = `<span style="color:#34D399;">Execution time: ${res.elapsed_ms} ms</span> | Returned ${res.row_count} rows`;
            state.latestQueryColumns = res.columns;
            state.latestQueryRows = res.rows;

            document.getElementById("tbl-query-head").innerHTML = `<tr>${res.columns.map((c) => `<th>${escapeHtml(c)}</th>`).join("")}</tr>`;
            const tbody = document.getElementById("tbl-query-body");
            if (res.rows.length === 0) {
                tbody.innerHTML = `<tr><td colspan="${res.columns.length}" style="text-align:center;color:var(--text-muted);">Query executed cleanly with 0 rows returned.</td></tr>`;
            } else {
                tbody.innerHTML = res.rows
                    .map((row) => `<tr>${row.map((cell) => `<td>${cell === null ? "NULL" : escapeHtml(cell)}</td>`).join("")}</tr>`)
                    .join("");
            }
        } else {
            badge.innerHTML = `<span style="color:#FF5A5F;">SQL Error (${res.elapsed_ms} ms): ${escapeHtml(res.message)}</span>`;
            showToast("error", "SQL Error", res.message);
        }
    } catch (err) {
        badge.textContent = `Execution Error: ${err.message}`;
        showToast("error", "Execution Error", err.message);
    }
}

function exportQueryToCSV() {
    if (state.latestQueryColumns.length === 0) {
        showToast("error", "Nothing to Export", "Run a query first.");
        return;
    }
    let csv = state.latestQueryColumns.join(",") + "\n";
    state.latestQueryRows.forEach((row) => {
        csv += row.map((v) => `"${String(v ?? "").replace(/"/g, '""')}"`).join(",") + "\n";
    });
    const blob = new Blob([csv], { type: "text/csv" });
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = `FitTrack_Query_Export_${Date.now()}.csv`;
    link.click();
    URL.revokeObjectURL(url);
    showToast("success", "Exported CSV", "Downloaded query results.");
}

// Task 10 Live JSON Lab
async function loadDietPlans() {
    state.dietPlans = await api.get("/api/diet-plans");
    const tbody = document.getElementById("tbody-diet-plans");
    if (!tbody) return;
    tbody.innerHTML = state.dietPlans
        .map(
            (d) => `
        <tr>
            <td>#${d.diet_id}</td>
            <td><strong>${escapeHtml(d.member_name)}</strong></td>
            <td>${escapeHtml(d.plan_name)}</td>
            <td><span class="badge badge-info">${escapeHtml(d.diet_type)}</span></td>
            <td>${d.protein_grams}g P / ${d.carbs_grams}g C / ${d.fats_grams}g F</td>
            <td>${d.hydration_liters} L</td>
            <td>
                <button class="btn btn-outline btn-sm" data-action="select-diet-edit" data-id="${d.diet_id}" data-protein="${d.protein_grams}" data-water="${d.hydration_liters}">
                    Patch JSON
                </button>
            </td>
        </tr>`
        )
        .join("");

    const sel = document.getElementById("diet-id-select");
    if (sel) {
        sel.innerHTML = state.dietPlans
            .map((d) => `<option value="${d.diet_id}">#${d.diet_id} - ${escapeHtml(d.plan_name)}</option>`)
            .join("");
    }
}

async function handleDietJsonPatch(e) {
    e.preventDefault();
    try {
        const res = await api.post("/api/diet-plans/update-json", {
            diet_id: parseInt(document.getElementById("diet-id-select").value, 10),
            protein_grams: parseInt(document.getElementById("diet-protein-input").value, 10),
            hydration_liters: parseFloat(document.getElementById("diet-water-input").value),
        });
        showToast("success", "Task 10 JSON Updated", res.message);
        await loadDietPlans();
    } catch (err) {
        showToast("error", "JSON Update Error", err.message);
    }
}

// Task 11 Live XML XPath Lab
async function loadXmlOrders() {
    state.xmlOrders = await api.get("/api/xml-orders");
    const sel = document.getElementById("xml-doc-select");
    const preview = document.getElementById("xml-raw-preview");
    if (!sel || state.xmlOrders.length === 0) return;

    sel.innerHTML = state.xmlOrders
        .map((x) => `<option value="${x.xml_doc_id}">${escapeHtml(x.order_ref)} - ${escapeHtml(x.member_name)} (${escapeHtml(x.schema_type)})</option>`)
        .join("");

    if (preview) preview.textContent = state.xmlOrders[0].xml_payload;
}

async function handleRunXPath() {
    try {
        const docId = parseInt(document.getElementById("xml-doc-select").value, 10) || 1;
        const xpath = document.getElementById("xml-xpath-input").value.trim();
        const res = await api.post("/api/xml-orders/xpath", { xml_doc_id: docId, xpath });
        document.getElementById("xml-xpath-output").textContent = JSON.stringify(res, null, 2);
        showToast("success", "XPath Evaluated", `Matched ${res.match_count} node(s) in ${res.order_ref}.`);
    } catch (err) {
        showToast("error", "XPath Failed", err.message);
    }
}

// ============================================================================
// Event Delegation & Bootstrapping
// ============================================================================
function wireEvents() {
    // Top navigation tabs
    document.querySelectorAll(".nav-link").forEach((btn) => {
        btn.addEventListener("click", () => {
            if (btn.dataset.tab) switchTab(btn.dataset.tab);
        });
    });

    // Global member switcher
    document.getElementById("global-member-select")?.addEventListener("change", async (e) => {
        state.activeMemberId = parseInt(e.target.value, 10) || 301;
        const m = state.members.find((x) => x.member_id === state.activeMemberId);
        if (m) showToast("success", "Active Member Switched", `${m.full_name} (#${m.member_id})`);
        if (state.activeTab === "plans") await loadCart();
    });

    // Header Quick Registry button
    document.getElementById("btn-deliverables-registry")?.addEventListener("click", loadSupportFilesDirect);
    document.getElementById("btn-run-support-direct")?.addEventListener("click", loadSupportFilesDirect);

    // Search filters
    document.getElementById("search-members")?.addEventListener("input", () => renderMembersTable(state.members));
    document.getElementById("search-plans")?.addEventListener("input", () => renderPlansGrid(state.plans));
    document.getElementById("search-classes")?.addEventListener("input", () => renderClassesTable(state.classes));
    document.getElementById("search-equipment")?.addEventListener("input", () => renderEquipmentTable(state.equipment));

    // Forms
    document.getElementById("form-enroll-member")?.addEventListener("submit", handleMemberRegistration);
    document.getElementById("form-edit-profile")?.addEventListener("submit", handleProfileUpdate);
    document.getElementById("form-review")?.addEventListener("submit", handleReviewSubmission);
    document.getElementById("form-refund")?.addEventListener("submit", handleRefundSubmit);
    document.getElementById("form-diet-json")?.addEventListener("submit", handleDietJsonPatch);

    // Specific Action Buttons
    document.getElementById("btn-refresh-dashboard")?.addEventListener("click", loadDashboard);
    document.getElementById("btn-refresh-bookings")?.addEventListener("click", loadBookings);
    document.getElementById("btn-refresh-invoices")?.addEventListener("click", loadInvoices);
    document.getElementById("btn-checkin-member")?.addEventListener("click", handleCheckIn);
    document.getElementById("btn-cart-checkout")?.addEventListener("click", handleCartCheckout);
    document.getElementById("btn-apply-coupon")?.addEventListener("click", handleModalCouponApply);
    document.getElementById("btn-confirm-checkout")?.addEventListener("click", handleConfirmDirectCheckout);
    document.getElementById("btn-exec-sql")?.addEventListener("click", executeCurrentQuery);
    document.getElementById("btn-clear-sql")?.addEventListener("click", () => {
        document.getElementById("sql-editor").value = "";
        document.getElementById("task-meta-banner").textContent = "Enter any SQL statement and click Execute Query.";
    });
    document.getElementById("btn-export-csv")?.addEventListener("click", exportQueryToCSV);
    document.getElementById("btn-run-xpath")?.addEventListener("click", handleRunXPath);
    document.getElementById("btn-copy-ref-code")?.addEventListener("click", async () => {
        const text = document.getElementById("ref-code-viewer")?.textContent || "";
        if (!text) return;
        try {
            await navigator.clipboard.writeText(text);
            showToast("success", "Code Copied", "Copied Course Plan reference implementation to clipboard.");
        } catch {
            showToast("error", "Clipboard Blocked", "Select the code inside the viewer and copy with Ctrl+C.");
        }
    });

    document.getElementById("xml-doc-select")?.addEventListener("change", (e) => {
        const id = parseInt(e.target.value, 10);
        const doc = state.xmlOrders.find((x) => x.xml_doc_id === id);
        if (doc) document.getElementById("xml-raw-preview").textContent = doc.xml_payload;
    });

    // Global delegated click & change handlers for dynamic rows/cards/modals
    document.addEventListener("click", (e) => {
        const closeBtn = e.target.closest("[data-close-modal]");
        if (closeBtn) {
            closeModal(closeBtn.dataset.closeModal);
            return;
        }

        const btn = e.target.closest("[data-action]");
        if (!btn) return;
        const action = btn.dataset.action;
        const id = btn.dataset.id ? parseInt(btn.dataset.id, 10) : null;

        if (action === "view-profile" && id) openMemberProfileModal(id);
        else if (action === "add-to-cart" && id) handleAddToCart(id);
        else if (action === "remove-cart-item" && id) handleRemoveCartItem(id);
        else if (action === "direct-checkout" && id) openCheckoutModal(id);
        else if (action === "book-class" && id) handleBookClass(id);
        else if (action === "cancel-booking" && id) handleCancelBooking(id);
        else if (action === "checkout-visit" && id) handleCheckOut(id);
        else if (action === "select-trainer-review" && id) {
            const sel = document.getElementById("review-trainer-select");
            if (sel) sel.value = String(id);
            document.getElementById("form-review")?.scrollIntoView({ behavior: "smooth", block: "center" });
        } else if (action === "open-refund") {
            document.getElementById("refund-payment-id").value = btn.dataset.paymentId;
            document.getElementById("refund-amount").value = btn.dataset.amount;
            openModal("refund-modal");
        } else if (action === "select-preset-task") {
            selectPresetTask(parseInt(btn.dataset.idx, 10));
        } else if (action === "demo-viva-topic") {
            const idx = parseInt(btn.dataset.idx, 10);
            activeUnitFilter = "All";
            document.querySelectorAll(".unit-chip").forEach((ch) => {
                ch.classList.toggle("active", ch.dataset.unit === "All");
            });
            renderPresetPills();
            selectPresetTask(idx);
            document.getElementById("task-meta-banner")?.scrollIntoView({ behavior: "smooth", block: "center" });
        } else if (action === "filter-adbms-unit") {
            activeUnitFilter = btn.dataset.unit || "All";
            document.querySelectorAll(".unit-chip").forEach((ch) => {
                ch.classList.toggle("active", ch.dataset.unit === activeUnitFilter);
            });
            renderPresetPills();
            const firstMatch = state.presetTasks.findIndex(
                (t) => activeUnitFilter === "All" || t.unit === activeUnitFilter
            );
            if (firstMatch >= 0) selectPresetTask(firstMatch);
        } else if (action === "select-diet-edit" && id) {
            document.getElementById("diet-id-select").value = String(id);
            document.getElementById("diet-protein-input").value = btn.dataset.protein;
            document.getElementById("diet-water-input").value = btn.dataset.water;
        }
    });

    document.addEventListener("change", (e) => {
        const sel = e.target.closest("[data-action='update-equipment-status']");
        if (sel) {
            handleEquipmentStatusChange(parseInt(sel.dataset.id, 10), sel.value);
        }
    });
}

async function initApplication() {
    wireEvents();
    const initialTab = new URLSearchParams(window.location.search).get("tab");
    if (initialTab && document.getElementById(`tab-${initialTab}`)) {
        switchTab(initialTab);
    }
    try {
        await Promise.all([loadBranches(), loadCoupons(), loadMembers(), loadDashboard()]);
        // Warm remaining tabs asynchronously without blocking first paint
        await Promise.allSettled([
            loadPlans(),
            loadCart(),
            loadClasses(),
            loadBookings(),
            loadAttendance(),
            loadTrainers(),
            loadReviews(),
            loadEquipment(),
            loadInvoices(),
            loadRefunds(),
            loadADBMSConsole(),
            loadDietPlans(),
            loadXmlOrders(),
        ]);
    } catch (err) {
        showToast("error", "Startup Error", err.message);
    }
}

document.addEventListener("DOMContentLoaded", initApplication);
