const STORAGE_KEY = "stan_csrf_token";

export function setCsrfToken(token) {
  if (token) sessionStorage.setItem(STORAGE_KEY, token);
  else sessionStorage.removeItem(STORAGE_KEY);
}

export function getCsrfToken() {
  return sessionStorage.getItem(STORAGE_KEY) || "";
}
