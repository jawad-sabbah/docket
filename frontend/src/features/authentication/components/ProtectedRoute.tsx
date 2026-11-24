
"use client";

import { useEffect, type ReactNode } from "react";
import { useRouter } from "next/navigation";

import { useAuth } from "../providers/AuthProvider";

interface ProtectedRouteProps {
  children: ReactNode;
}

export default function ProtectedRoute({
  children,
}: ProtectedRouteProps) {
  const router = useRouter();

  const {
    status,
    error,
    restoreSession,
  } = useAuth();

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

  // Session restoration failed.
  if (status === "error") {
    return (
      <main className="flex min-h-screen items-center justify-center bg-[#fcf7f0] px-6">
        <div className="w-full max-w-[420px] text-center">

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

          <h1 className="mt-6 font-serif text-[28px] font-bold text-[#173e30]">
            Unable to restore your session
          </h1>

          <p className="mt-3 font-sans text-[14px] leading-relaxed text-[#827d73]">
            {error ||
              "We couldn't connect to Docket. Please try again."}
          </p>

          <button
            type="button"
            onClick={() => void restoreSession()}
            className="mt-7 flex h-[48px] w-full items-center justify-center rounded-[11px] bg-[#304633] px-6 font-sans text-[15px] font-semibold text-white transition-colors hover:bg-[#24392a]"
          >
            Try again
          </button>

          <button
            type="button"
            onClick={() => router.replace("/login")}
            className="mt-4 font-sans text-[14px] font-semibold text-[#304633] underline underline-offset-4 hover:text-[#c49a55]"
          >
            Back to sign in
          </button>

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
