import { getInitData } from "./tg.js";

const ERROR_MESSAGES = {
  401: "Откройте приложение из Telegram, чтобы авторизоваться.",
  403: "Недостаточно прав для этого действия.",
  404: "Заявка не найдена.",
  422: "Проверьте заполнение формы и попробуйте снова.",
  500: "Сервер временно недоступен. Попробуйте позже.",
};

export class ApiError extends Error {
  constructor(status, message) {
    super(message);
    this.status = status;
  }
}

function messageForStatus(status, detail) {
  if (typeof detail === "string" && detail.trim()) {
    if (status === 422) {
      return detail;
    }
  }
  return ERROR_MESSAGES[status] || "Не удалось выполнить запрос. Попробуйте снова.";
}

export async function apiRequest(path, options = {}) {
  const headers = {
    Accept: "application/json",
    ...(options.body ? { "Content-Type": "application/json" } : {}),
    "X-Telegram-Init-Data": getInitData(),
    ...(options.headers || {}),
  };

  let response;
  try {
    response = await fetch(path, { ...options, headers });
  } catch (_error) {
    throw new ApiError(0, "Нет соединения. Проверьте интернет и попробуйте снова.");
  }

  if (response.status === 204) {
    return null;
  }

  let payload = null;
  const text = await response.text();
  if (text) {
    try {
      payload = JSON.parse(text);
    } catch (_error) {
      payload = null;
    }
  }

  if (!response.ok) {
    const detail = payload && payload.detail;
    throw new ApiError(response.status, messageForStatus(response.status, detail));
  }
  return payload;
}

export function getCalculatorConfig() {
  return apiRequest("/api/calculator/config");
}

export function getMe() {
  return apiRequest("/api/me");
}

export function createRequest(body) {
  return apiRequest("/api/requests", {
    method: "POST",
    body: JSON.stringify(body),
  });
}

export function getMyRequests() {
  return apiRequest("/api/requests/my");
}

export function getMyRequest(id) {
  return apiRequest(`/api/requests/${id}`);
}

export function getAdminRequests(status) {
  const query = status ? `?status=${encodeURIComponent(status)}` : "";
  return apiRequest(`/api/admin/requests${query}`);
}

export function getAdminRequest(id) {
  return apiRequest(`/api/admin/requests/${id}`);
}

export function updateAdminStatus(id, body) {
  return apiRequest(`/api/admin/requests/${id}/status`, {
    method: "PATCH",
    body: JSON.stringify(body),
  });
}
