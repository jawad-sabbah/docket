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
// INVITATION ENTRY
// =========================================================

export default function InvitationEntry() {
  const router = useRouter();

  const {
    status,
    user,
    restoreSession,
  } = useAuth();

  const [hasInvitation, setHasInvitation] =
    useState<boolean | null>(null);

  // =======================================================
  // CAPTURE INVITATION TOKEN
  // =======================================================

  useEffect(() => {
    let isActive = true;

    const hasToken = captureInvitationToken();

    queueMicrotask(() => {
      if (isActive) {
        setHasInvitation(hasToken);
      }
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
      hasInvitation &&
      status === "unauthenticated"
    ) {
      router.replace("/login?from=invitation");
    }
  }, [hasInvitation, status, router]);

  // =======================================================
  // AUTHENTICATED EMPLOYEE
  // =======================================================

  if (
    hasInvitation &&
    status === "authenticated" &&
    user
  ) {
    return (
      <InvitationAcceptance
        key={user.id}
        email={user.email}
      />
    );
  }

  // =======================================================
  // LOADING AND ERROR STATES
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
            mb-3 font-serif
            text-3xl font-bold
            text-[#003F27]
          "
        >
          Docket Invitation
        </h1>

        {hasInvitation === false ? (
          <p role="alert">
            Reopen the original invitation email
            to continue.
          </p>
        ) : status === "error" ? (
          <button
            type="button"
            onClick={() => void restoreSession()}
            className="underline"
          >
            Couldn’t check your session. Try again
          </button>
        ) : (
          <p role="status">
            Checking your session...
          </p>
        )}
      </section>
    </main>
  );
}