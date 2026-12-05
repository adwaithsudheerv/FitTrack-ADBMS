/**
 * FitTrack Centralized API Client & Formatting Utilities.
 */

export function escapeHtml(value) {
    if (value === null || value === undefined) return "";
    return String(value)
        .replace(/&/g, "&amp;")
        .replace(/</g, "&lt;")
        .replace(/>/g, "&gt;")
        .replace(/"/g, "&quot;")
        .replace(/'/g, "&#39;");
}

export function formatInr(amount) {
    return "INR " + Number(amount || 0).toLocaleString("en-IN", {
        minimumFractionDigits: 0,
        maximumFractionDigits: 2,
    });
}

export function showToast(type, title, message) {
    const deck = document.getElementById("toast-deck");
    if (!deck) return;

    const toast = document.createElement("div");
    toast.className = `toast toast-${type}`;

    const titleEl = document.createElement("div");
    titleEl.style.fontWeight = "700";
    titleEl.style.fontSize = "0.88rem";
    titleEl.style.color = type === "success" ? "#34D399" : "#FF5A5F";
    titleEl.textContent = title;

    const msgEl = document.createElement("div");
    msgEl.style.fontSize = "0.8rem";
    msgEl.style.color = "#94A3B8";
    msgEl.style.marginTop = "0.2rem";
    msgEl.textContent = message;

    toast.appendChild(titleEl);
    toast.appendChild(msgEl);
    deck.appendChild(toast);

    setTimeout(() => {
        toast.style.transition = "all 0.25s ease";
        toast.style.opacity = "0";
        toast.style.transform = "translateX(100%)";
        setTimeout(() => toast.remove(), 260);
    }, 4000);
}

async function request(url, options = {}) {
    const config = {
        headers: { "Content-Type": "application/json", ...(options.headers || {}) },
        ...options,
    };

    const res = await fetch(url, config);
    const data = await res.json().catch(() => ({}));

    if (!res.ok) {
        const errMsg = data.detail || data.message || `HTTP ${res.status} error`;
        throw new Error(errMsg);
    }
    return data;
}

export const api = {
    get: (url) => request(url, { method: "GET" }),
    post: (url, body) => request(url, { method: "POST", body: JSON.stringify(body) }),
    put: (url, body) => request(url, { method: "PUT", body: JSON.stringify(body) }),
    del: (url) => request(url, { method: "DELETE" }),
};
