"use client";

import { useEffect, type ReactNode } from "react";
import { useRouter } from "next/navigation";

import { useAuth } from "../providers/AuthProvider";

interface ProtectedRouteProps {
  children: ReactNode;
}

function formatCountdown(seconds: number): string {
  const minutes = Math.floor(seconds / 60);
  const remainingSeconds = seconds % 60;

  return `${String(minutes).padStart(2, "0")}:${String(
    remainingSeconds,
  ).padStart(2, "0")}`;
}

export default function ProtectedRoute({
  children,
}: ProtectedRouteProps) {
  const router = useRouter();

  const {
    status,
    error,
    errorCode,
    retryAfterSeconds,
    restoreSession,
  } = useAuth();

  const isRateLimited =
    errorCode === "REFRESH_RATE_LIMITED";

  // Redirect unauthenticated users.
  useEffect(() => {
    if (status === "unauthenticated") {
      router.replace("/login");
    }
  }, [status, router]);

  // Allow access only to authenticated users.
  if (status === "authenticated") {
    return <>{children}</>;
  }

  // Session restoration or network error.
  if (status === "error") {
    return (
      <main className="flex min-h-screen items-center justify-center bg-[#fcf7f0] px-6">
        <div className="w-full max-w-[420px] text-center">

          {/* Status illustration */}
          <div className="mx-auto flex h-16 w-16 items-center justify-center rounded-full bg-[#f8eee2]">
            <svg
              width="32"
              height="32"
              viewBox="0 0 24 24"
              fill="none"
              stroke="#c49a55"
              strokeWidth="1.8"
              strokeLinecap="round"
              strokeLinejoin="round"
              aria-hidden="true"
            >
              <circle cx="12" cy="12" r="10" />
              <path d="M12 8v4" />
              <path d="M12 16h.01" />
            </svg>
          </div>

          {/* Heading */}
          <h1 className="mt-6 font-serif text-[28px] font-bold text-[#173e30]">
            {isRateLimited
              ? "Please wait a moment"
              : "Unable to restore your session"}
          </h1>

          {/* Message */}
          <p className="mt-3 font-sans text-[14px] leading-relaxed text-[#827d73]">
            {error ||
              "We couldn't connect to Docket. Please try again."}
          </p>

          {/* Rate-limit countdown */}
          {isRateLimited && retryAfterSeconds > 0 && (
            <div className="mt-6 rounded-[13px] border border-[#e5d6bd] bg-[#f5eee3] px-5 py-4">
              <p className="font-sans text-[12px] font-medium text-[#827d73]">
                Time remaining
              </p>

              <p
                className="mt-2 font-sans text-[32px] font-bold tracking-wider text-[#304633]"
                aria-live="off"
              >
                {formatCountdown(retryAfterSeconds)}
              </p>

              <p className="mt-1 font-sans text-[12px] text-[#827d73]">
                You can retry when the countdown finishes.
              </p>
            </div>
          )}

          {/* Retry button */}
          <button
            type="button"
            onClick={() => void restoreSession()}
            disabled={retryAfterSeconds > 0}
            className="mt-7 flex h-[48px] w-full items-center justify-center rounded-[11px] bg-[#304633] px-6 font-sans text-[15px] font-semibold text-white transition-colors hover:bg-[#24392a] disabled:cursor-not-allowed disabled:opacity-50"
          >
            {retryAfterSeconds > 0
              ? `Try again in ${formatCountdown(retryAfterSeconds)}`
              : "Try again"}
          </button>

          {/* Back to login for non-rate-limit errors */}
          {!isRateLimited && (
            <button
              type="button"
              onClick={() => router.replace("/login")}
              className="mt-4 font-sans text-[14px] font-semibold text-[#304633] underline underline-offset-4 hover:text-[#c49a55]"
            >
              Back to sign in
            </button>
          )}

        </div>
      </main>
    );
  }

  // Loading or redirecting.
  return (
    <main
      className="flex min-h-screen items-center justify-center bg-[#fcf7f0]"
      role="status"
      aria-live="polite"
    >
      <div className="flex flex-col items-center gap-4">

        <div className="h-10 w-10 animate-spin rounded-full border-[3px] border-[#e5d6bd] border-t-[#304633]" />

        <p className="font-sans text-[14px] font-medium text-[#827d73]">
          {status === "unauthenticated"
            ? "Redirecting to sign in..."
            : "Restoring your Docket session..."}
        </p>

      </div>
    </main>
  );
}
