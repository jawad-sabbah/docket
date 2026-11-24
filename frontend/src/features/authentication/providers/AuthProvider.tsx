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
  isAuthenticated: boolean;

  establishSession: (
    token: string,
    user: AuthUser,
  ) => void;

  restoreSession: () => Promise<void>;

  logout: () => Promise<void>;
}

const AuthContext = createContext<AuthContextValue | undefined>(
  undefined,
);

interface AuthProviderProps {
  children: ReactNode;
}

export function AuthProvider({ children }: AuthProviderProps) {
  const router = useRouter();

  const [user, setUser] = useState<AuthUser | null>(null);

  const [status, setStatus] = useState<AuthStatus>("loading");

  const [error, setError] = useState<string | null>(null);

  // Prevent duplicate initialization in React Strict Mode.
  const restorationStarted = useRef(false);

  /**
   * Restore the existing session using the HTTP-only
   * refresh-token cookie.
   */
  const restoreSession = useCallback(async () => {
    setStatus("loading");
    setError(null);

    try {
      const token = await refreshSession();

      if (!token) {
        clearAccessToken();
        setUser(null);
        setStatus("unauthenticated");
        return;
      }

      // Retrieve authenticated user information.
      const currentUser = await apiRequest<AuthUser>(
        "/auth/me",
        {
          method: "GET",
        },
      );

      setUser(currentUser);
      setStatus("authenticated");

    } catch (err) {
      clearAccessToken();
      setUser(null);

      if (
        err instanceof ApiError &&
        (err.status === 401 || err.status === 403)
      ) {
        setStatus("unauthenticated");
        return;
      }

      setError(
        err instanceof Error
          ? err.message
          : "Unable to restore your session.",
      );

      setStatus("error");
    }
  }, []);

  /**
   * Initialize authentication when the application starts.
   */
  useEffect(() => {
    if (restorationStarted.current) return;

    restorationStarted.current = true;

    void restoreSession();
  }, [restoreSession]);

  /**
   * Listen for session expiration events
   * dispatched by the API client.
   */
  useEffect(() => {
    function handleSessionExpired() {
      clearAccessToken();
      setUser(null);
      setError(null);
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
      setStatus("authenticated");
    },
    [],
  );

  /**
   * Logout and revoke the server-side session.
   */
  const logout = useCallback(async () => {
    // Clear local authentication immediately.
    clearAccessToken();
    setUser(null);
    setError(null);
    setStatus("unauthenticated");

    try {
      await apiRequest<void>("/auth/logout", {
        method: "POST",
      });
    } catch {
      // Local logout still completes if the server is unavailable.
    } finally {
      clearAccessToken();

      router.replace("/login");
    }
  }, [router]);

  const value = useMemo<AuthContextValue>(
    () => ({
      user,
      status,
      error,
      isAuthenticated: status === "authenticated",
      establishSession,
      restoreSession,
      logout,
    }),
    [
      user,
      status,
      error,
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
