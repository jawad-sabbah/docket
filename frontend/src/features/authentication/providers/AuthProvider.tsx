
"use client";

import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useRef,
  useState,
  type ReactNode,
} from "react";

import { useRouter } from "next/navigation";

import {
  clearAccessToken,
  setAccessToken,
} from "@/lib/auth/access-token";

import {
  refreshSession,
  apiRequest,
  ApiError,
} from "@/lib/api/api-client";

export interface AuthUser {
  id: string;
  full_name: string;
  email: string;
}

export type AuthStatus =
  | "loading"
  | "authenticated"
  | "unauthenticated"
  | "error";

interface AuthContextValue {
  user: AuthUser | null;
  status: AuthStatus;
  error: string | null;
  errorCode: string | null;
  retryAfterSeconds: number;
  isAuthenticated: boolean;

  establishSession: (
    token: string,
    user: AuthUser,
  ) => void;

  restoreSession: () => Promise<void>;

  logout: () => Promise<void>;
}

interface RefreshRateLimitedDetail {
  retryAfterSeconds: number;
  message: string;
}

const AuthContext = createContext<AuthContextValue | undefined>(
  undefined,
);

interface AuthProviderProps {
  children: ReactNode;
}

const DEFAULT_RETRY_SECONDS = 60;

export function AuthProvider({ children }: AuthProviderProps) {
  const router = useRouter();

  const [user, setUser] = useState<AuthUser | null>(null);

  const [status, setStatus] = useState<AuthStatus>("loading");

  const [error, setError] = useState<string | null>(null);

  const [errorCode, setErrorCode] = useState<string | null>(null);

  const [retryAfterSeconds, setRetryAfterSeconds] = useState(0);

  const restorationStarted = useRef(false);

  /**
   * Countdown for rate-limited refresh requests.
   */
  useEffect(() => {
    if (retryAfterSeconds <= 0) return;

    const timer = window.setTimeout(() => {
      setRetryAfterSeconds((previous) =>
        Math.max(previous - 1, 0),
      );
    }, 1000);

    return () => window.clearTimeout(timer);
  }, [retryAfterSeconds]);

  /**
   * Restore the session using the HTTP-only refresh cookie.
   */
  const restoreSession = useCallback(async () => {
    // Never retry before the server's cooldown expires.
    if (retryAfterSeconds > 0) return;

    setStatus("loading");
    setError(null);
    setErrorCode(null);

    try {
      const token = await refreshSession();

      if (!token) {
        clearAccessToken();
        setUser(null);
        setRetryAfterSeconds(0);
        setStatus("unauthenticated");
        return;
      }

      const currentUser = await apiRequest<AuthUser>(
        "/auth/me",
        {
          method: "GET",
        },
      );

      setUser(currentUser);
      setError(null);
      setErrorCode(null);
      setRetryAfterSeconds(0);
      setStatus("authenticated");

    } catch (err) {
      // Handle rate limiting separately.
      if (err instanceof ApiError && err.status === 429) {
        clearAccessToken();

        setErrorCode("REFRESH_RATE_LIMITED");

        setError(
          "We've received too many session renewal requests. For your security, please wait before trying again.",
        );

        setRetryAfterSeconds(
          Math.max(
            1,
            err.retryAfterSeconds ?? DEFAULT_RETRY_SECONDS,
          ),
        );

        setStatus("error");
        return;
      }

      // Invalid or expired session.
      if (
        err instanceof ApiError &&
        (err.status === 401 || err.status === 403)
      ) {
        clearAccessToken();
        setUser(null);
        setError(null);
        setErrorCode(null);
        setRetryAfterSeconds(0);
        setStatus("unauthenticated");
        return;
      }

      // Network/server errors are not treated as logout.
      setErrorCode(
        err instanceof ApiError
          ? err.code ?? null
          : "NETWORK_ERROR",
      );

      setError(
        err instanceof Error
          ? err.message
          : "Unable to restore your session.",
      );

      setStatus("error");
    }
  }, [retryAfterSeconds]);

  /**
   * Initialize authentication when the application starts.
   */
  useEffect(() => {
    if (restorationStarted.current) return;

    restorationStarted.current = true;

    void restoreSession();
  }, [restoreSession]);

  /**
   * Listen for refresh rate-limit events from the API client.
   */
  useEffect(() => {
    function handleRefreshRateLimited(event: Event) {
      const customEvent =
        event as CustomEvent<RefreshRateLimitedDetail>;

      const seconds = Math.max(
        1,
        customEvent.detail?.retryAfterSeconds ??
          DEFAULT_RETRY_SECONDS,
      );

      clearAccessToken();

      setErrorCode("REFRESH_RATE_LIMITED");

      setError(
        customEvent.detail?.message ??
          "Too many session renewal requests. Please wait before trying again.",
      );

      setRetryAfterSeconds(seconds);
      setStatus("error");
    }

    window.addEventListener(
      "docket:refresh-rate-limited",
      handleRefreshRateLimited,
    );

    return () => {
      window.removeEventListener(
        "docket:refresh-rate-limited",
        handleRefreshRateLimited,
      );
    };
  }, []);

  /**
   * Listen for invalid or expired sessions.
   */
  useEffect(() => {
    function handleSessionExpired() {
      clearAccessToken();
      setUser(null);
      setError(null);
      setErrorCode(null);
      setRetryAfterSeconds(0);
      setStatus("unauthenticated");
    }

    window.addEventListener(
      "docket:session-expired",
      handleSessionExpired,
    );

    return () => {
      window.removeEventListener(
        "docket:session-expired",
        handleSessionExpired,
      );
    };
  }, []);

  /**
   * Establish a session after successful login.
   */
  const establishSession = useCallback(
    (token: string, authenticatedUser: AuthUser) => {
      setAccessToken(token);

      setUser(authenticatedUser);
      setError(null);
      setErrorCode(null);
      setRetryAfterSeconds(0);
      setStatus("authenticated");
    },
    [],
  );

  /**
   * Logout and revoke the server-side session.
   */
  
const logout = useCallback(async () => {
  try {
    // 1. Ask the backend to revoke the session
    // and delete the HTTP-only refresh cookie.
    await apiRequest<void>("/auth/logout", {
      method: "POST",
    });

    // 2. Clear local authentication only after
    // the backend confirms successful logout.
    clearAccessToken();
    setUser(null);
    setError(null);
    setErrorCode(null);
    setRetryAfterSeconds(0);
    setStatus("unauthenticated");

    // 3. Redirect to login.
    router.replace("/login");

  } catch (err) {
    // If the backend is unavailable, don't pretend
    // that the server-side session was revoked.
    throw new Error(
      err instanceof Error
        ? err.message
        : "Unable to sign out. Please try again."
    );
  }
}, [router]);


  const value = useMemo<AuthContextValue>(
    () => ({
      user,
      status,
      error,
      errorCode,
      retryAfterSeconds,
      isAuthenticated: status === "authenticated",
      establishSession,
      restoreSession,
      logout,
    }),
    [
      user,
      status,
      error,
      errorCode,
      retryAfterSeconds,
      establishSession,
      restoreSession,
      logout,
    ],
  );

  return (
    <AuthContext.Provider value={value}>
      {children}
    </AuthContext.Provider>
  );
}

/**
 * Access authentication state and actions
 * from any client component.
 */
export function useAuth(): AuthContextValue {
  const context = useContext(AuthContext);

  if (!context) {
    throw new Error(
      "useAuth must be used inside an AuthProvider.",
    );
  }

  return context;
}
