import {
  clearAccessToken,
  getAccessToken,
  setAccessToken,
} from "@/lib/auth/access-token";

export interface ApiValidationIssue {
  loc?: (string | number)[];
  msg?: string;
  type?: string;
}

interface ApiErrorPayload {
  error?: {
    code?: string;
    message?: string;
  };
  detail?: string | ApiValidationIssue[];
}

interface RefreshResponse {
  access_token: string;
  token_type: "Bearer";
  expires_in: number;
}

export class ApiError extends Error {
  constructor(
    public readonly status: number,
    public readonly code: string | undefined,
    message: string,
    public readonly details?: ApiValidationIssue[],
  ) {
    super(message);
    this.name = "ApiError";
  }
}

/**
 * Authentication endpoints that must not trigger
 * automatic access-token refresh.
 */
const AUTH_ENDPOINTS = new Set([
  "/auth/login",
  "/auth/register",
  "/auth/refresh",
  "/auth/logout",
  "/auth/email-verification/confirm",
  "/auth/email-verification/resend",
  "/auth/forgot-password",
  "/auth/reset-password",
]);

function isAuthEndpoint(path: string): boolean {
  const normalizedPath = path.split("?")[0].replace(/\/+$/, "");

  return AUTH_ENDPOINTS.has(normalizedPath);
}

/**
 * Prevent multiple simultaneous refresh requests.
 */
let refreshPromise: Promise<string | null> | null = null;

/**
 * Perform one refresh request using the HTTP-only cookie.
 *
 * This function deliberately uses fetch directly rather
 * than apiRequest to prevent recursive refresh attempts.
 */
async function performRefresh(): Promise<string | null> {
  const baseUrl = process.env.NEXT_PUBLIC_API_BASE_URL;

  if (!baseUrl) {
    throw new Error("API base URL is not configured.");
  }

  const url = `${baseUrl.replace(/\/+$/, "")}/auth/refresh`;

  let response: Response;

  try {
    response = await fetch(url, {
      method: "POST",
      headers: {
        Accept: "application/json",
      },
      credentials: "include",
      cache: "no-store",
    });
  } catch {
    throw new Error(
      "Unable to refresh your session. Please check your connection.",
    );
  }

  if (response.status === 401 || response.status === 403) {
    clearAccessToken();
    return null;
  }

  if (!response.ok) {
    throw new ApiError(
      response.status,
      "REFRESH_FAILED",
      "Unable to refresh your session. Please try again.",
    );
  }

  const result = await response
    .json()
    .catch(() => null) as RefreshResponse | null;

  if (
    !result ||
    typeof result.access_token !== "string" ||
    !result.access_token
  ) {
    clearAccessToken();
    return null;
  }

  setAccessToken(result.access_token);

  return result.access_token;
}

/**
 * Public refresh function.
 *
 * Can also be used later by the authentication provider
 * to restore a session after a browser refresh.
 */
export function refreshSession(): Promise<string | null> {
  if (!refreshPromise) {
    refreshPromise = performRefresh().finally(() => {
      refreshPromise = null;
    });
  }

  return refreshPromise;
}

/**
 * Redirect to login when the refresh session is invalid.
 */
function redirectToLogin(): void {
  if (typeof window === "undefined") return;

  const publicRoutes = [
    "/login",
    "/register",
    "/verify-email",
    "/forgot-password",
    "/reset-password",
  ];

  const isPublicRoute = publicRoutes.some(
    (route) =>
      window.location.pathname === route ||
      window.location.pathname.startsWith(`${route}/`),
  );

  if (!isPublicRoute) {
    window.location.assign("/login");
  }
}

/**
 * Create request headers and attach the access token
 * only to protected endpoints.
 */
function createHeaders(
  path: string,
  options: RequestInit,
  token: string | null,
): Headers {
  const headers = new Headers(options.headers);

  headers.set("Accept", "application/json");

  if (options.body && !headers.has("Content-Type")) {
    headers.set("Content-Type", "application/json");
  }

  if (
    token &&
    !isAuthEndpoint(path) &&
    !headers.has("Authorization")
  ) {
    headers.set("Authorization", `Bearer ${token}`);
  }

  return headers;
}

/**
 * Send the HTTP request.
 */
async function sendRequest(
  url: string,
  path: string,
  options: RequestInit,
  token: string | null,
): Promise<Response> {
  const headers = createHeaders(path, options, token);

  return fetch(url, {
    ...options,
    headers,
    credentials: options.credentials ?? "include",
    cache: "no-store",
  });
}

/**
 * Convert an unsuccessful API response into ApiError.
 */
async function createApiError(response: Response): Promise<ApiError> {
  const body = await response.json().catch(() => null);

  const errorBody = body as ApiErrorPayload | null;

  const details = Array.isArray(errorBody?.detail)
    ? errorBody.detail
    : undefined;

  const validationMessage = details
    ?.map((issue) => issue.msg)
    .filter(Boolean)
    .join(" ");

  const message =
    errorBody?.error?.message ??
    (typeof errorBody?.detail === "string"
      ? errorBody.detail
      : validationMessage) ??
    "Something went wrong. Please try again.";

  return new ApiError(
    response.status,
    errorBody?.error?.code,
    message,
    details,
  );
}

/**
 * Main API request function.
 */
export async function apiRequest<T>(
  path: string,
  options: RequestInit = {},
): Promise<T> {
  const baseUrl = process.env.NEXT_PUBLIC_API_BASE_URL;

  if (!baseUrl) {
    throw new Error("API base URL is not configured.");
  }

  const url = `${baseUrl.replace(/\/+$/, "")}/${path.replace(/^\/+/, "")}`;

  const isPublicAuthEndpoint = isAuthEndpoint(path);

  const hasCustomAuthorization = new Headers(options.headers).has(
    "Authorization",
  );

  const shouldManageAuthentication =
    !isPublicAuthEndpoint && !hasCustomAuthorization;

  const initialToken = shouldManageAuthentication
    ? getAccessToken()
    : null;

  let response: Response;

  try {
    response = await sendRequest(
      url,
      path,
      options,
      initialToken,
    );
  } catch {
    throw new Error(
      "Unable to connect to the server. Please try again.",
    );
  }

  // If an authenticated request returns 401,
  // attempt to refresh the access token.
  if (
    response.status === 401 &&
    shouldManageAuthentication &&
    initialToken
  ) {
    const latestToken = getAccessToken();

    // Another request may already have refreshed the token.
    const newToken =
      latestToken && latestToken !== initialToken
        ? latestToken
        : await refreshSession();

    if (!newToken) {
      clearAccessToken();
      redirectToLogin();

      throw new ApiError(
        401,
        "SESSION_EXPIRED",
        "Your session has expired. Please sign in again.",
      );
    }

    // Retry the original request exactly once.
    try {
      response = await sendRequest(
        url,
        path,
        options,
        newToken,
      );
    } catch {
      throw new Error(
        "Unable to connect to the server. Please try again.",
      );
    }

    // If the retry also returns 401,
    // the session is no longer valid.
    if (response.status === 401) {
      clearAccessToken();
      redirectToLogin();

      throw new ApiError(
        401,
        "SESSION_EXPIRED",
        "Your session has expired. Please sign in again.",
      );
    }
  }

  if (!response.ok) {
    throw await createApiError(response);
  }

  if (response.status === 204) {
    return undefined as T;
  }

  return (await response.json()) as T;
}
