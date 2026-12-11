const BASE = "/api";
const TOKEN_KEY = "kaziflex_token";

export const getToken = () => localStorage.getItem(TOKEN_KEY);
export const setToken = (token) => (token ? localStorage.setItem(TOKEN_KEY, token) : localStorage.removeItem(TOKEN_KEY));

export class ApiError extends Error {
  constructor(status, data) {
    super(data && typeof data.detail === "string" ? data.detail : "Something went wrong. Please try again.");
    this.status = status;
    this.data = data;
  }
}

export async function api(path, { method = "GET", body, params } = {}) {
  const headers = {};
  const token = getToken();
  if (token) headers.Authorization = `Token ${token}`;

  let payload;
  if (body instanceof FormData) {
    payload = body;
  } else if (body !== undefined) {
    headers["Content-Type"] = "application/json";
    payload = JSON.stringify(body);
  }

  let url = BASE + path;
  if (params) {
    const query = new URLSearchParams();
    Object.entries(params).forEach(([key, value]) => {
      if (value !== "" && value !== null && value !== undefined) query.append(key, value);
    });
    if ([...query].length) url += "?" + query.toString();
  }

  let response;
  try {
    response = await fetch(url, { method, headers, body: payload });
  } catch {
    throw new ApiError(0, { detail: "Cannot reach the server. Is the Django backend running?" });
  }
  const data = response.status === 204 ? null : await response.json().catch(() => null);

  if (response.status === 401 && token) {
    setToken(null);
    window.dispatchEvent(new Event("kaziflex-logout"));
  }
  if (!response.ok) throw new ApiError(response.status, data);
  return data;
}

export function errorText(error) {
  const data = error && error.data;
  if (data && typeof data === "object") {
    if (typeof data.detail === "string") return data.detail;
    const first = Object.values(data)[0];
    if (first) return [].concat(first).join(" ");
  }
  return (error && error.message) || "Something went wrong.";
}

export function fieldErrors(error) {
  const data = error && error.status === 400 && error.data;
  return data && typeof data === "object" && !data.detail ? data : {};
}

export async function apiBlobUrl(path) {
  const token = getToken();
  const response = await fetch(BASE + path, { headers: token ? { Authorization: `Token ${token}` } : {} });
  if (!response.ok) throw new ApiError(response.status, null);
  return URL.createObjectURL(await response.blob());
}
