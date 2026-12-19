"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";

import {
  useAuth,
} from "@/features/authentication/providers/AuthProvider";

import InvitationAcceptance from "./InvitationAcceptance";

import {
  captureInvitationToken,
} from "../services/invitation-token";

// =========================================================
// INVITATION ENTRY STATES
// =========================================================

type InvitationEntryState =
  | "loading"
  | "missing"
  | "ready"
  | "preview";

// =========================================================
// INVITATION ENTRY
// =========================================================

export default function InvitationEntry() {
  const router = useRouter();

  const {
    status,
    user,
    restoreSession,
  } = useAuth();

  const [state, setState] =
    useState<InvitationEntryState>("loading");

  // =======================================================
  // CAPTURE INVITATION TOKEN
  // =======================================================

  useEffect(() => {
    let isActive = true;

    const isPreview =
      process.env.NODE_ENV === "development" &&
      window.location.search === "?preview=1";

    const hasToken = captureInvitationToken();

    queueMicrotask(() => {
      if (!isActive) return;

      if (hasToken) {
        setState("ready");
        return;
      }

      if (isPreview) {
        setState("preview");
        return;
      }

      setState("missing");
    });

    return () => {
      isActive = false;
    };
  }, []);

  // =======================================================
  // REDIRECT UNAUTHENTICATED EMPLOYEES
  // =======================================================

  useEffect(() => {
    if (
      state === "ready" &&
      status === "unauthenticated"
    ) {
      router.replace("/login?from=invitation");
    }
  }, [state, status, router]);

  // =======================================================
  // DEVELOPMENT PREVIEW
  // =======================================================

  if (state === "preview") {
    return <InvitationAcceptance />;
  }

  // =======================================================
  // MAIN RENDER
  // =======================================================

  return (
    <main
      className="
        grid min-h-dvh
        place-items-center
        bg-[#FCF7F0]
        px-5
      "
    >
      <section
        className="
          w-full max-w-md
          rounded-2xl
          bg-white
          p-8 text-center
          shadow-sm
        "
      >
        <h1
          className="
            font-serif text-3xl
            font-bold text-[#003F27]
          "
        >
          Docket Invitation
        </h1>

        <div
          className="mt-3 break-words text-[#505050]"
          role="status"
        >
          {/* Reading invitation */}

          {state === "loading" && (
            <p>Reading invitation...</p>
          )}

          {/* Missing invitation */}

          {state === "missing" && (
            <p>
              This invitation link is missing or
              incomplete. Please reopen the original
              invitation email.
            </p>
          )}

          {/* Checking authentication */}

          {state === "ready" &&
            status === "loading" && (
              <p>Checking your session...</p>
            )}

          {/* Redirecting to login */}

          {state === "ready" &&
            status === "unauthenticated" && (
              <p>Redirecting you to sign in...</p>
            )}

          {/* Session restoration error */}

          {state === "ready" &&
            status === "error" && (
              <div>
                <p>
                  Unable to check your session.
                </p>

                <button
                  type="button"
                  onClick={() => void restoreSession()}
                  className="
                    mt-4 rounded-xl
                    bg-[#003F27]
                    px-6 py-3
                    text-white
                    hover:bg-[#075B39]
                  "
                >
                  Try Again
                </button>
              </div>
            )}

          {/* Authenticated employee */}

          {state === "ready" &&
            status === "authenticated" && (
              <div>
                <p>
                  Signed in as{" "}
                  <strong>{user?.email}</strong>
                </p>

                <p className="mt-3">
                  Invitation acceptance is pending.
                </p>
              </div>
            )}
        </div>
      </section>
    </main>
  );
}