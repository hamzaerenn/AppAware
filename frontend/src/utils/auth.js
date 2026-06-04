import config from "../config/config";

export function saveSession(token, user) {
  localStorage.setItem(config.TOKEN_KEY, token);
  localStorage.setItem(config.USER_KEY, JSON.stringify(user));
}

export function clearSession() {
  localStorage.removeItem(config.TOKEN_KEY);
  localStorage.removeItem(config.USER_KEY);
}

export function getToken() {
  return localStorage.getItem(config.TOKEN_KEY);
}

export function getUser() {
  const raw = localStorage.getItem(config.USER_KEY);
  if (!raw) return null;
  try {
    return JSON.parse(raw);
  } catch {
    return null;
  }
}

export function isAuthenticated() {
  return !!getToken();
}
