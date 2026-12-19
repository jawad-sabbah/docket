"use client";

import {
  Suspense,
  useEffect,
  type ReactNode,
} from "react";
import { useRouter } from "next/navigation";

import { useAuth } from "../providers/AuthProvider";

interface PublicOnlyRouteProps {
  children: ReactNode;
}

export default function PublicOnlyRoute({
  children,
}: PublicOnlyRouteProps) {
  const router = useRouter();

  const { status } = useAuth();

  // Redirect authenticated users .
  
useEffect(() => {
  if (status !== "authenticated") return;

  const searchParams = new URLSearchParams(
    window.location.search,
  );

  const fromInvitation =
    searchParams.get("from") === "invitation";

  router.replace(
    fromInvitation
      ? "/accept-invitation"
      : "/dashboard",
  );
}, [status, router]);

  // Wait until the authentication check finishes.
  if (status === "loading" || status === "authenticated") {
    return (
      <main
        className="flex min-h-screen items-center justify-center bg-[#fcf7f0]"
        role="status"
        aria-live="polite"
      >
        <div className="flex flex-col items-center gap-4">
          <div className="h-10 w-10 animate-spin rounded-full border-[3px] border-[#e5d6bd] border-t-[#304633]" />

          <p className="font-sans text-[14px] font-medium text-[#827d73]">
            {status === "authenticated"
              ? "Redirecting..."
              : "Checking your session..."}
          </p>
        </div>
      </main>
    );
  }

  // Unauthenticated users can access public pages.
  // If session restoration has a network error, allow
  // the login/register page to remain accessible.
  return (
  <Suspense
    fallback={
      <p role="status">
        Loading...
      </p>
    }
  >
    {children}
  </Suspense>
);
}
