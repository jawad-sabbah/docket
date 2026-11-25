
"use client";

import { useState } from "react";

import { useAuth } from "../providers/AuthProvider";

export default function LogoutButton() {
  const { logout } = useAuth();

  const [isLoggingOut, setIsLoggingOut] = useState(false);
  const [error, setError] = useState("");

  async function handleLogout() {
    if (isLoggingOut) return;

    setIsLoggingOut(true);
    setError("");

    try {
      await logout();
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Unable to sign out. Please try again."
      );
    } finally {
      setIsLoggingOut(false);
    }
  }

  return (
    <div className="flex flex-col items-start gap-2">

      <button
        type="button"
        onClick={handleLogout}
        disabled={isLoggingOut}
        className="flex h-[44px] items-center justify-center gap-2 rounded-[10px] border border-[#e1ddd6] bg-white px-5 font-sans text-[14px] font-semibold text-[#304633] transition-all hover:border-[#304633] hover:bg-[#f5eee3] disabled:cursor-not-allowed disabled:opacity-60"
      >
        {isLoggingOut ? (
          <>
            <span className="h-4 w-4 animate-spin rounded-full border-2 border-[#d8c9b1] border-t-[#304633]" />
            Signing out...
          </>
        ) : (
          <>
            <svg
              width="18"
              height="18"
              viewBox="0 0 24 24"
              fill="none"
              stroke="currentColor"
              strokeWidth="1.8"
              strokeLinecap="round"
              strokeLinejoin="round"
              aria-hidden="true"
            >
              <path d="M9 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h4" />
              <path d="M16 17l5-5-5-5" />
              <path d="M21 12H9" />
            </svg>

            Sign out
          </>
        )}
      </button>

      {error && (
        <p
          role="alert"
          className="max-w-[280px] text-xs text-red-600"
        >
          {error}
        </p>
      )}

    </div>
  );
}
