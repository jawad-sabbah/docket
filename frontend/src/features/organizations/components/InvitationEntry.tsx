"use client";

import { useEffect, useState } from "react";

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
  const [state, setState] =
    useState<InvitationEntryState>("loading");

  // =======================================================
  // CAPTURE INVITATION TOKEN
  // =======================================================

  useEffect(() => {
    let isActive = true;

    // Temporary development preview.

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
  // DEVELOPMENT UI PREVIEW
  // =======================================================

  if (state === "preview") {
    return <InvitationAcceptance />;
  }

  // =======================================================
  // INVITATION ENTRY INTERFACE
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

        <p
          className="mt-3 text-[#505050]"
          role={state === "missing" ? "alert" : "status"}
        >
          {state === "loading" &&
            "Reading invitation..."}

          {state === "missing" &&
            "This invitation link is missing or incomplete. Please reopen the invitation email."}

          {state === "ready" &&
            "Invitation link received. Acceptance is not yet enabled."}
        </p>
      </section>
    </main>
  );
}