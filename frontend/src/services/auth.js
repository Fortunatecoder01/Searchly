
const originalFetch = window.fetch.bind(window);

window.fetch = async (input, options = {}) => {
  const address =
    input instanceof Request ? input.url : String(input);

  const url = new URL(address, window.location.origin);

  if (url.origin !== window.location.origin) {
    return originalFetch(input, options);
  }

  const method = (
    options.method ||
    (input instanceof Request ? input.method : "GET")
  ).toUpperCase();

  const headers = new Headers(
    options.headers ||
      (input instanceof Request ? input.headers : undefined)
  );

  if (!["GET", "HEAD", "OPTIONS"].includes(method)) {
    headers.set("X-Searchly-Request", "1");
  }

  const response = await originalFetch(input, {
    ...options,
    headers,
    credentials: "same-origin",
  });

  if (
    response.status === 401 &&
    !url.pathname.startsWith("/api/auth/")
  ) {
    window.dispatchEvent(
      new Event("searchly:session-expired")
    );
  }

  return response;
};

export async function authRequest(path, method = "GET", body) {
  const response = await fetch(path, {
    method,
    credentials: "same-origin",
    headers:
      body === undefined
        ? {}
        : { "Content-Type": "application/json" },
    ...(body === undefined
      ? {}
      : { body: JSON.stringify(body) }),
  });

  const data = await response.json().catch(() => ({}));

  if (!response.ok) {
    const detail =
      typeof data.detail === "string"
        ? data.detail
        : Array.isArray(data.detail)
        ? data.detail.map((item) => item.msg).join(". ")
        : "Unable to connect to Searchly.";

    const error = new Error(detail);

    error.status = response.status;

    throw error;
  }

  return data;
}

export function registerAccount(name, email, password) {
  return authRequest("/api/auth/register", "POST", {
    name,
    email,
    password,
  });
}

export function loginAccount(email, password) {
  return authRequest("/api/auth/login", "POST", {
    email,
    password,
  });
}

export function getAccount() {
  return authRequest("/api/auth/me");
}

export function logoutAccount() {
  return authRequest("/api/auth/logout", "POST");
}

export function getPreferences() {
  return authRequest("/api/account/preferences");
}

export function savePreferences(settings) {
  return authRequest(
    "/api/account/preferences",
    "PUT",
    settings
  );
}
