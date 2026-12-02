// The only file that talks to Django.
const BASE = import.meta.env.VITE_API_URL || "http://localhost:8000/api";

// sessionStorage is cleared when the tab closes. Any script on the page can read it,
// so never inject raw HTML into this app.
export const tokens = {
  get access() { return sessionStorage.getItem("access"); },
  get refresh() { return sessionStorage.getItem("refresh"); },
  save({ access, refresh }) {
    if (access) sessionStorage.setItem("access", access);
    if (refresh) sessionStorage.setItem("refresh", refresh);
  },
  clear() { sessionStorage.clear(); },
};

async function send(path, { method = "GET", body, auth = true } = {}) {
  const isFile = body instanceof FormData; // the browser sets the header for uploads
  const headers = isFile ? {} : { "Content-Type": "application/json" };
  if (auth && tokens.access) headers.Authorization = `Bearer ${tokens.access}`;
  try {
    return await fetch(BASE + path, { method, headers, body: isFile ? body : body && JSON.stringify(body) });
  } catch {
    throw new Error("Cannot reach the server. Is Django running?");
  }
}

// Turns Django's error JSON into one readable sentence.
function readError(data, status) {
  if (data?.detail) return data.detail;
  const lines = Object.entries(data || {}).map(([field, msg]) => `${field}: ${[].concat(msg).join(" ")}`);
  return lines.join(" | ") || `Request failed (${status})`;
}

async function request(path, options) {
  let response = await send(path, options);

  // Access token expired: get a new one with the refresh token, then retry once.
  if (response.status === 401 && options.auth !== false && tokens.refresh) {
    const renewed = await send("/auth/refresh/", { method: "POST", auth: false, body: { refresh: tokens.refresh } });
    if (renewed.ok) {
      tokens.save(await renewed.json());
      response = await send(path, options);
    } else {
      tokens.clear();
    }
  }

  return response;
}

export async function api(path, options = {}) {
  const response = await request(path, options);
  const data = response.status === 204 ? null : await response.json().catch(() => null);
  if (!response.ok) {
    const error = new Error(readError(data, response.status));
    error.status = response.status;
    throw error;
  }
  return data;
}

// A plain link cannot send the login token, so fetch the file and then save it.
export async function download(path, filename) {
  const response = await request(path, {});
  if (!response.ok) throw new Error("Could not download the file.");
  const url = URL.createObjectURL(await response.blob());
  const link = document.createElement("a");
  link.href = url;
  link.download = filename;
  link.click();
  URL.revokeObjectURL(url);
}
