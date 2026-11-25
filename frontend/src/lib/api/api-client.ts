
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

interface RefreshRateLimitedDetail {
  retryAfterSeconds: number;
  message: string;
}

export class ApiError extends Error {
  constructor(
    public readonly status: number,
    public readonly code: string | undefined,
    message: string,
    public readonly details?: ApiValidationIssue[],
    public readonly retryAfterSeconds?: number,
  ) {
    super(message);
    this.name = "ApiError";
  }
}

/**
 * Parse the Retry-After response header.
 * Supports both seconds and HTTP-date formats.
 */
function parseRetryAfter(
  value: string | null,
): number | undefined {
  if (!value) return undefined;

  const seconds = Number(value);

  if (Number.isFinite(seconds) && seconds >= 0) {
    return Math.ceil(seconds);
  }

  const date = Date.parse(value);

  if (!Number.isNaN(date)) {
    return Math.max(
      0,
      Math.ceil((date - Date.now()) / 1000),
    );
  }

  return undefined;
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
 * Prevent simultaneous refresh requests.
 */
let refreshPromise: Promise<string | null> | null = null;

/**
 * Prevent additional refresh requests while rate limited.
 */
let refreshBlockedUntil = 0;

const REFRESH_RATE_LIMIT_MESSAGE =
  "We've received too many session renewal requests. For your security, please wait before trying again.";

function notifyRefreshRateLimited(
  retryAfterSeconds: number,
): void {
  if (typeof window === "undefined") return;

  const detail: RefreshRateLimitedDetail = {
    retryAfterSeconds,
    message: REFRESH_RATE_LIMIT_MESSAGE,
  };

  window.dispatchEvent(
    new CustomEvent<RefreshRateLimitedDetail>(
      "docket:refresh-rate-limited",
      { detail },
    ),
  );
}

/**
 * Notify AuthProvider when the session is invalid.
 */
function notifySessionExpired(): void {
  if (typeof window === "undefined") return;

  window.dispatchEvent(
    new Event("docket:session-expired"),
  );
}

/**
 * Convert an unsuccessful API response into ApiError.
 */
async function createApiError(
  response: Response,
): Promise<ApiError> {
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

  const retryAfterSeconds = parseRetryAfter(
    response.headers.get("Retry-After"),
  );

  return new ApiError(
    response.status,
    errorBody?.error?.code,
    message,
    details,
    retryAfterSeconds,
  );
}

/**
 * Perform one refresh request using the HTTP-only cookie.
 *
 * Uses fetch directly to prevent recursive refresh attempts.
 */
async function performRefresh(): Promise<string | null> {
  // Do not send another request while the cooldown is active.
  const remainingCooldown = Math.ceil(
    (refreshBlockedUntil - Date.now()) / 1000,
  );

  if (remainingCooldown > 0) {
    const error = new ApiError(
      429,
      "REFRESH_RATE_LIMITED",
      REFRESH_RATE_LIMIT_MESSAGE,
      undefined,
      remainingCooldown,
    );

    notifyRefreshRateLimited(remainingCooldown);

    throw error;
  }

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

  // Invalid or expired refresh session.
  if (response.status === 401 || response.status === 403) {
    refreshBlockedUntil = 0;
    clearAccessToken();
    return null;
  }

  if (!response.ok) {
    const apiError = await createApiError(response);

    if (response.status === 429) {
      const retryAfterSeconds = Math.max(
        1,
        apiError.retryAfterSeconds ?? 60,
      );

      // Remember the cooldown to avoid repeated requests.
      refreshBlockedUntil =
        Date.now() + retryAfterSeconds * 1000;

      const rateLimitError = new ApiError(
        429,
        "REFRESH_RATE_LIMITED",
        REFRESH_RATE_LIMIT_MESSAGE,
        apiError.details,
        retryAfterSeconds,
      );

      notifyRefreshRateLimited(retryAfterSeconds);

      throw rateLimitError;
    }

    throw apiError;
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

  refreshBlockedUntil = 0;

  setAccessToken(result.access_token);

  return result.access_token;
}

/**
 * Public refresh function.
 *
 * Multiple simultaneous requests share one refresh operation.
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

  // Attempt refresh when a protected request returns 401.
  if (
    response.status === 401 &&
    shouldManageAuthentication &&
    initialToken
  ) {
    const latestToken = getAccessToken();

    const newToken =
      latestToken && latestToken !== initialToken
        ? latestToken
        : await refreshSession();

    if (!newToken) {
      clearAccessToken();
      notifySessionExpired();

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

    if (response.status === 401) {
      clearAccessToken();
      notifySessionExpired();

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
