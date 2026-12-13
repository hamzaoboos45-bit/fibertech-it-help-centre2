const USE_LOCAL_API =
    process.env.NEXT_PUBLIC_USE_LOCAL_API === "true";

const API_BASE_URL = USE_LOCAL_API
    ? ""
    : (
        process.env.NEXT_PUBLIC_API_URL ||
        "https://hamzaaloudat45.pythonanywhere.com"
    ).replace(/\/$/, "");

const SUBCATEGORY_ROUTE_ALIASES = {
    "hardware/computer": "computer-and-desktop",
    "hardware/computer-&-desktop": "computer-and-desktop",
    "hardware/monitor": "monitor-and-display",
    "hardware/monitor-&-display": "monitor-and-display",
    "hardware/keyboard-mouse": "keyboard-and-mouse",
    "hardware/keyboard-&-mouse": "keyboard-and-mouse",
    "hardware/other": "other-hardware",

    "network/wifi": "wi-fi-issues",
    "network/internet": "internet-connection",
    "network/vpn": "vpn-access",
    "network/access": "network-access",
    "network/equipment": "network-equipment",

    "security/password": "password-issues",
    "security/account-access": "account-access",
    "security/permissions": "access-permissions",
    "security/mfa": "mfa-and-authentication",
    "security/account-security": "account-security",

    "software/errors": "software-errors",
    "software/installation": "installation-updates",
    "software/installation-&-updates": "installation-updates",
};
const BACKEND_TO_FRONTEND_SUBCATEGORY_ROUTES = {
    // Hardware
    "hardware/computer-desktop": "computer",
    "hardware/monitor-display": "monitor",
    "hardware/keyboard-mouse": "keyboard-mouse",
    "hardware/other-hardware": "other",

    // Network
    "network/wi-fi-issues": "wifi",
    "network/internet-connection": "internet",
    "network/vpn-access": "vpn",
    "network/network-access": "access",
    "network/network-equipment": "equipment",

    // Security
    "security/password-issues": "password",
    "security/account-access": "account-access",
    "security/access-permissions": "permissions",
    "security/mfa-and-authentication": "mfa",
    "security/account-security": "account-security",

    // Software
    "software/software-errors": "errors",
    "software/installation-updates": "installation",
};

export function getFrontendSubcategoryRoute(
    categorySlug,
    backendSubcategorySlug
) {
    return (
        BACKEND_TO_FRONTEND_SUBCATEGORY_ROUTES[
            `${categorySlug}/${backendSubcategorySlug}`
        ] || backendSubcategorySlug
    );
}

function resolveSubcategorySlug(categorySlug, routeSubcategorySlug) {
    return (
        SUBCATEGORY_ROUTE_ALIASES[
            `${categorySlug}/${routeSubcategorySlug}`
        ] || routeSubcategorySlug
    );
}

async function apiFetch(path, options = {}) {
    const response = await fetch(`${API_BASE_URL}${path}`, {
        ...options,
        headers: { Accept: "application/json", ...(options.headers || {}) },
        cache: "no-store",
    });
    let data = null;
    try { data = await response.json(); } catch { data = null; }
    if (!response.ok) throw new Error(data?.error || `Request failed: ${response.status}`);
    return data;
}

export function requestCustomerCode(email) {
    return apiFetch("/api/auth/request-code", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ email }) });
}
export function verifyCustomerCode(email, code) {
    return apiFetch("/api/auth/verify-code", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ email, code }) });
}
export function getMyTickets(token) {
    return apiFetch("/api/my-tickets", { headers: { Authorization: `Bearer ${token}` } });
}
export function adminLogin(email, password) {
    return apiFetch("/api/admin/login", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ email, password }) });
}
export function getAdminTickets(token) {
    return apiFetch("/api/admin/tickets", { headers: { Authorization: `Bearer ${token}` } });
}
export function updateTicketAdmin(token, ticketNumericId, payload) {
    return apiFetch(`/api/help-requests/${ticketNumericId}`, { method: "PATCH", headers: { "Content-Type": "application/json", Authorization: `Bearer ${token}` }, body: JSON.stringify(payload) });
}

export function getCategories() {
    return apiFetch("/api/categories");
}

export function getSubcategories(categorySlug) {
    return apiFetch(
        `/api/categories/${encodeURIComponent(categorySlug)}/subcategories`
    );
}

export function getSubcategory(categorySlug, subcategorySlug) {
    const backendSubcategorySlug = resolveSubcategorySlug(
        categorySlug,
        subcategorySlug
    );

    return apiFetch(
        `/api/categories/${encodeURIComponent(categorySlug)}/subcategories/${encodeURIComponent(backendSubcategorySlug)}`
    );
}

export function getIssues(categorySlug, subcategorySlug) {
    const backendSubcategorySlug = resolveSubcategorySlug(
        categorySlug,
        subcategorySlug
    );

    return apiFetch(
        `/api/categories/${encodeURIComponent(categorySlug)}/subcategories/${encodeURIComponent(backendSubcategorySlug)}/issues`
    );
}

export function getIssue(categorySlug, subcategorySlug, issueSlug) {
    const backendSubcategorySlug = resolveSubcategorySlug(
        categorySlug,
        subcategorySlug
    );

    return apiFetch(
        `/api/categories/${encodeURIComponent(categorySlug)}/subcategories/${encodeURIComponent(backendSubcategorySlug)}/issues/${encodeURIComponent(issueSlug)}`
    );
}

export function getArticle(slug) {
    return apiFetch(`/api/articles/${encodeURIComponent(slug)}`);
}

export function createHelpRequest(payload) {
    return apiFetch("/api/help-requests", {
        method: "POST",
        headers: {
            "Content-Type": "application/json",
        },
        body: JSON.stringify(payload),
    });
}

// Ticket-ID lookup is now protected and must include a verified customer token.
export function getTicketStatus(ticketId, token) {
    return apiFetch(`/api/help-requests/ticket/${encodeURIComponent(ticketId)}`, {
        headers: { Authorization: `Bearer ${token}` },
    });
}


export function getAdminDashboard(token) {
    return apiFetch("/api/admin/dashboard", {
        headers: { Authorization: `Bearer ${token}` },
    });
}

export function getAdminUsers(token) {
    return apiFetch("/api/admin/users", {
        headers: { Authorization: `Bearer ${token}` },
    });
}

export function createAdminUser(token, payload) {
    return apiFetch("/api/admin/users", {
        method: "POST",
        headers: {
            "Content-Type": "application/json",
            Authorization: `Bearer ${token}`,
        },
        body: JSON.stringify(payload),
    });
}

export function updateAdminUser(token, userId, payload) {
    return apiFetch(`/api/admin/users/${userId}`, {
        method: "PATCH",
        headers: {
            "Content-Type": "application/json",
            Authorization: `Bearer ${token}`,
        },
        body: JSON.stringify(payload),
    });
}

export function deleteAdminUser(token, userId) {
    return apiFetch(`/api/admin/users/${userId}`, {
        method: "DELETE",
        headers: { Authorization: `Bearer ${token}` },
    });
}

export function deleteAdminTicket(token, ticketId) {
    return apiFetch(`/api/admin/tickets/${ticketId}`, {
        method: "DELETE",
        headers: { Authorization: `Bearer ${token}` },
    });
}

// ==========================================
// Node.js Vulnerable Microservice API
// ==========================================
const NODE_API_BASE_URL = "http://localhost:5001";

export async function nodeAdminLogin(email, password) {
    const response = await fetch(`${NODE_API_BASE_URL}/api/node-admin/login`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ email, password }),
    });
    if (!response.ok) throw new Error("Node.js service failed");
    return response.json();
}

export async function getNodeAdminStats() {
    const response = await fetch(`${NODE_API_BASE_URL}/api/node-admin/stats`);
    return response.json();
}