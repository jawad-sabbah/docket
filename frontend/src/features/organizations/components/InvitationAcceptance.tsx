"use client";

import { useRef, useState } from "react";
import Link from "next/link";

import DocketLogo from "@/features/authentication/components/DocketLogo";

import InvitationIllustration from "./InvitationIllustration";
import InvitationSuccess from "./InvitationSuccess";

import {
  INVITATION_ROLE_LABELS,
  type InvitationDetails,
} from "../types/invitation.types";

// =========================================================
// TEMPORARY DEVELOPMENT DATA
// =========================================================

const demoInvitation: InvitationDetails = {
  organizationName: "Docket Demo",
  role: "editor",
};

// =========================================================
// INVITATION ACCEPTANCE
// =========================================================

export default function InvitationAcceptance() {
  const [isAccepted, setIsAccepted] = useState(false);

  const [isAccepting, setIsAccepting] = useState(false);

  const [error, setError] = useState("");

  const submittingRef = useRef(false);

  // =======================================================
  // ACCEPT INVITATION — DEVELOPMENT PREVIEW
  // =======================================================

  async function handleAcceptInvitation() {
    if (submittingRef.current) return;

    if (process.env.NODE_ENV !== "development") return;

    submittingRef.current = true;

    setIsAccepting(true);
    setError("");

    try {
      // Temporary UI simulation.
      // Replace with DOC-27 API in the integration step.

      await new Promise<void>((resolve) =>
        setTimeout(resolve, 1000),
      );

      setIsAccepted(true);
    } catch {
      setError(
        "Unable to accept the invitation. Please try again.",
      );
    } finally {
      submittingRef.current = false;

      setIsAccepting(false);
    }
  }

  // Prevent demonstration data in production.

  if (process.env.NODE_ENV !== "development") {
    return (
      <main className="flex min-h-screen items-center justify-center">
        <p>Invitation acceptance is currently unavailable.</p>
      </main>
    );
  }

  // =======================================================
  // MAIN RENDER
  // =======================================================

  return (
    <main
      className="
        relative isolate flex
        min-h-dvh flex-col
        items-center overflow-x-hidden
        bg-[#FCF7F0]
        px-5 py-3
        sm:px-8 sm:py-5
      "
    >
      {/* Docket Logo */}

      <header className="relative z-10">
        <DocketLogo variant="dark" size="md" />
      </header>

      {/* Main content */}

      <div
          className="
            relative z-10 my-auto
            flex w-full max-w-[1000px]
            flex-col items-center
            justify-center gap-4
            py-4
            lg:flex-row lg:gap-6
          "
        >
        {isAccepted ? (
          <InvitationSuccess
            invitation={demoInvitation}
          />
        ) : (
          <>
            {/* Left illustration */}

            <div
              className="
                flex w-[120px]
                shrink-0 items-center
                justify-center
                sm:w-[160px]
                lg:w-[260px]
              "
            >
              <InvitationIllustration />
            </div>

            {/* Right invitation card */}

            <section
                className="
                  w-full max-w-[600px]
                  rounded-[20px]
                  bg-[#FFFAF5]
                  px-6 py-7
                  shadow-[0_12px_45px_rgba(65,54,35,0.07)]
                  sm:px-10 sm:py-8
                  lg:mr-[8%]
                "
              >
              {/* Title */}

              <h1
                className="
                  font-serif
                  text-[26px]
                  font-bold leading-tight
                  tracking-tight
                  text-[#003F27]
                  sm:text-[32px]
                "
              >
                You’re Invited to Join{" "}
                <span className="text-[#E29A12]">
                  Docket
                </span>
              </h1>

              {/* Description */}

              <p
                className="
                  mt-2 text-[15px]
                  text-[#252525]
                  sm:text-[16px]
                "
              >
                You’ve been invited to join an
                organization on Docket.
              </p>

              {/* Organization details */}

              <div
                className="
                  mt-5 space-y-4
                  rounded-2xl bg-[#F7F0E6]
                  p-4 sm:p-5
                "
              >
                {/* Organization name */}

                <div className="flex items-center gap-5">
                  <svg
                    width="30"
                    height="30"
                    viewBox="0 0 24 24"
                    fill="none"
                    stroke="#00432B"
                    strokeWidth="1.8"
                    className="shrink-0"
                    aria-hidden="true"
                  >
                    <path d="M3 21V3H14V21H3Z" />
                    <path d="M14 10H21V21H14" />
                    <path d="M6 7H8M10 7H12" />
                    <path d="M6 11H8M10 11H12" />
                    <path d="M6 15H8M10 15H12" />
                    <path d="M17 14H19M17 18H19" />
                  </svg>

                  <h2
                    className="
                      min-w-0 break-words
                      text-lg font-bold
                      text-[#003F27]
                      sm:text-xl
                    "
                  >
                    {demoInvitation.organizationName}
                  </h2>
                </div>

                {/* Assigned role */}

                <div className="flex items-center gap-5">
                  <svg
                    width="30"
                    height="30"
                    viewBox="0 0 24 24"
                    fill="none"
                    stroke="#00432B"
                    strokeWidth="2"
                    strokeLinecap="round"
                    aria-hidden="true"
                  >
                    <circle cx="9" cy="7" r="4" />

                    <path d="M2 21Q2 14 9 14T16 21" />
                    <path d="M16 4Q22 7 16 10" />
                    <path d="M18 14Q22 15 22 20" />
                  </svg>

                  <span
                    className="
                      rounded-xl
                      bg-[#B9DFE8]
                      px-4 py-1
                      text-base font-bold
                      text-[#003F27]
                      sm:text-lg
                    "
                  >
                    {
                      INVITATION_ROLE_LABELS[
                        demoInvitation.role
                      ]
                    }
                  </span>
                </div>
              </div>

              {/* Error message */}

              {error && (
                <div
                  role="alert"
                  className="
                    mt-5 rounded-xl
                    border border-red-200
                    bg-red-50 p-4
                    text-sm text-red-700
                  "
                >
                  {error}
                </div>
              )}

              {/* Accept invitation button */}

              <button
                type="button"
                onClick={handleAcceptInvitation}
                disabled={isAccepting}
                aria-busy={isAccepting}
                className="
                  mt-5 flex min-h-[52px]
                  w-full items-center
                  justify-center gap-3
                  rounded-xl
                  bg-[#003F27]
                  px-5 py-3
                  text-white
                  transition-colors
                  hover:bg-[#075B39]
                  disabled:cursor-not-allowed
                  disabled:opacity-60
                "
              >
                {isAccepting && (
                  <span
                    aria-hidden="true"
                    className="
                      h-5 w-5 animate-spin
                      rounded-full border-2
                      border-white
                      border-t-transparent
                    "
                  />
                )}

                <span className="text-lg font-bold sm:text-lg">
                  {isAccepting
                    ? "Accepting Invitation..."
                    : "Accept Invitation"}
                </span>
              </button>

              {/* Authentication links */}

              <div
                className="
                  mt-5 space-y-4
                  border-t border-[#E8E1D7]
                  pt-4 text-center
                "
              >
                <p className="text-base text-[#252525] sm:text-base">
                  Already have a Docket account?{" "}

                  <Link
                    href="/login"
                    className="
                      font-bold text-[#003F27]
                      hover:underline
                    "
                  >
                    Sign In
                  </Link>
                </p>

                <p className="text-base text-[#252525] sm:text-lg">
                  New to Docket?{" "}

                  <Link
                    href="/register"
                    className="
                      font-bold text-[#003F27]
                      hover:underline
                    "
                  >
                    Create an Account
                  </Link>
                </p>
              </div>
            </section>
          </>
        )}
      </div>

      {/* Bottom-right background decoration */}

      <svg
        aria-hidden="true"
        viewBox="0 0 460 170"
        className="
          pointer-events-none
          absolute bottom-0 right-0
          -z-10 w-[55%]
          max-w-[520px]
        "
      >
        <defs>
          <linearGradient
            id="invitationWave"
            x1="0"
            y1="0"
            x2="0"
            y2="1"
          >
            <stop offset="0%" stopColor="#17683D" />
            <stop offset="100%" stopColor="#003D26" />
          </linearGradient>
        </defs>

        <path
          d="M5 170
             C170 68 215 190 360 50
             Q416 7 460 4"
          fill="none"
          stroke="#DB9400"
          strokeWidth="2"
        />

        <path
          d="M44 170
             C175 96 233 201 365 70
             Q420 25 460 22
             V170Z"
          fill="url(#invitationWave)"
        />
      </svg>
    </main>
  );
}