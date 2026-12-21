"use client";

import { useEffect, useRef, useState } from "react";
import Link from "next/link";

import DocketLogo from "@/features/authentication/components/DocketLogo";
import LogoutButton from "@/features/authentication/components/LogoutButton";

import { ApiError } from "@/lib/api/api-client";

import {
  useOrganization,
} from "../contexts/OrganizationProvider";

import {
  acceptInvitation,
} from "../services/invitation.service";

import {
  clearInvitationToken,
  getInvitationToken,
} from "../services/invitation-token";

import {
  INVITATION_ROLE_LABELS,
  type InvitationDetails,
} from "../types/invitation.types";

import InvitationIllustration from "./InvitationIllustration";
import InvitationSuccess from "./InvitationSuccess";

// =========================================================
// COMPONENT PROPS
// =========================================================

interface InvitationAcceptanceProps {
  email: string;
}

// =========================================================
// INVITATION ERROR MESSAGES
// =========================================================

const messages = {
  INVALID_INVITATION_TOKEN:
    "This link is invalid. Reopen the original invitation email.",

  INVITATION_EXPIRED:
    "This invitation expired. Ask your administrator for a new one.",

  INVITATION_NOT_PENDING:
    "This invitation may already have been accepted or revoked.",

  INVITATION_EMAIL_MISMATCH:
    "Sign out, then reopen the invitation and use the invited account.",

  EMAIL_NOT_VERIFIED:
    "Verify your email, then return here and try again.",

  INACTIVE_USER:
    "Your account is inactive. Contact your administrator.",

  ACTIVE_ORGANIZATION_MEMBERSHIP_EXISTS:
    "You already belong to this organization.",

  INVITATION_ORGANIZATION_UNAVAILABLE:
    "This workspace is unavailable. Contact your administrator.",

  INVALID_MEMBERSHIP_STATE:
    "Your membership cannot be reactivated. Contact your administrator.",

  FORBIDDEN:
    "You don’t have permission to accept this invitation.",

  AUTH:
    "Your session expired. Sign in again to continue.",

  RETRY:
    "We couldn’t confirm your membership. Check your connection and try again.",
} as const;

type InvitationFailure = keyof typeof messages;

// =========================================================
// MAP BACKEND ERRORS
// =========================================================

function failureFor(
  error: unknown,
): InvitationFailure {
  if (!(error instanceof ApiError)) {
    return "RETRY";
  }

  if (error.status === 401) {
    return "AUTH";
  }

  if (error.status === 422) {
    return "INVALID_INVITATION_TOKEN";
  }

  if (
    error.code &&
    Object.hasOwn(messages, error.code)
  ) {
    return error.code as InvitationFailure;
  }

  if (error.status === 403) {
    return "FORBIDDEN";
  }

  return "RETRY";
}

// =========================================================
// INVITATION ACCEPTANCE
// =========================================================

export default function InvitationAcceptance({
  email,
}: InvitationAcceptanceProps) {

  // =======================================================
  // ORGANIZATION CONTEXT
  // =======================================================

  const {
    organization,
    setOrganization,
    isOrganizationLoading,
  } = useOrganization();

  // =======================================================
  // COMPONENT STATES
  // =======================================================

  const [joined, setJoined] =
    useState<InvitationDetails | null>(null);

  const [failure, setFailure] =
    useState<InvitationFailure | null>(null);

  const [busy, setBusy] = useState(false);

  // Prevent duplicate acceptance requests.

  const submissionLock = useRef(false);

  // Prevent stale responses after leaving the component.

  const mounted = useRef(false);

  useEffect(() => {
    mounted.current = true;

    return () => {
      mounted.current = false;
    };
  }, []);

  // =======================================================
  // ACCEPT INVITATION — DOC-27
  // =======================================================

  async function handleAcceptInvitation() {
    // Prevent duplicate submissions.

    if (
      submissionLock.current ||
      joined ||
      isOrganizationLoading
    ) {
      return;
    }

    // Retrieve the invitation token from memory.

    const token = getInvitationToken();

    if (!token) {
      setFailure("INVALID_INVITATION_TOKEN");
      return;
    }

    submissionLock.current = true;

    setBusy(true);
    setFailure(null);

    try {
      // Call the existing DOC-27 API.

      const result = await acceptInvitation({
        token,
      });

      // Ignore responses belonging to an old component.

      if (!mounted.current) return;

      const currentToken = getInvitationToken();

      if (currentToken && currentToken !== token) {
        return;
      }

      // Confirm the backend returned an active membership.

      if (
        result?.status !== "active" ||
        !result.membership_id ||
        !result.organization_id ||
        !Object.hasOwn(
          INVITATION_ROLE_LABELS,
          result.role,
        )
      ) {
        setFailure("RETRY");
        return;
      }

      // ===================================================
      // RESOLVE AVAILABLE ORGANIZATION INFORMATION
      // ===================================================

      const knownOrganization =
        organization?.id === result.organization_id
          ? organization
          : null;

      // ===================================================
      // UPDATE ACTIVE ORGANIZATION
      // ===================================================

      setOrganization(
        knownOrganization
          ? {
              ...knownOrganization,
              role: result.role,
            }
          : {
              id: result.organization_id,
              role: result.role,
              name: null,
              slug: null,
              status: null,
            },
      );

      // ===================================================
      // CLEAR THE USED INVITATION TOKEN
      // ===================================================

      clearInvitationToken();

      // ===================================================
      // DISPLAY CONFIRMED MEMBERSHIP
      // ===================================================

      setJoined({
        organizationName:
          knownOrganization?.name ??
          `Workspace ${result.organization_id}`,

        role: result.role,
      });

    } catch (error) {
      if (
        !mounted.current ||
        getInvitationToken() !== token
      ) {
        return;
      }

      const code = failureFor(error);

      // Keep the token for recoverable errors.

      const recoverableErrors = [
        "AUTH",
        "RETRY",
        "EMAIL_NOT_VERIFIED",
        "INVITATION_EMAIL_MISMATCH",
      ];

      // Clear unusable invitation tokens.

      if (!recoverableErrors.includes(code)) {
        clearInvitationToken();
      }

      setFailure(code);

    } finally {
      submissionLock.current = false;

      if (mounted.current) {
        setBusy(false);
      }
    }
  }

  // =======================================================
  // DETERMINE AVAILABLE ACCEPTANCE ACTIONS
  // =======================================================

  const canSubmit =
    !failure ||
    failure === "RETRY" ||
    failure === "EMAIL_NOT_VERIFIED";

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
        px-5 py-5
      "
    >
      {/* Docket logo */}

      <header className="relative z-10">
        <DocketLogo variant="dark" size="md" />
      </header>

      {/* Main content */}

      <div
        className="
          relative z-10 my-auto
          flex w-full max-w-[1000px]
          flex-col items-center
          justify-center gap-5
          py-5 lg:flex-row
        "
      >
        {joined ? (
          <InvitationSuccess invitation={joined} />
        ) : (
          <>
            {/* Invitation illustration */}

            <div
              className="
                w-[125px] shrink-0
                lg:w-[260px]
              "
            >
              <InvitationIllustration />
            </div>

            {/* Invitation card */}

            <section
              className="
                w-full max-w-[600px]
                rounded-2xl
                bg-[#FFFAF5]
                px-6 py-8
                shadow-sm
                sm:px-10
              "
            >
              {/* Heading */}

              <h1
                className="
                  font-sans text-[28px] font-bold leading-[1.2] tracking-tight text-[#003F27] sm:text-[32px]
                "
              >
                You’re invited to join{" "}
                <span className="text-inherit">
                  Docket
                </span>
              </h1>

              {/* Description */}

              <p className="mt-3 font-sans text-[16px] font-normal leading-[26px] text-[#252525]">
                Use the account that received
                this invitation.
              </p>

              {/* Authenticated account */}

              <div
                className="
                  my-5 rounded-xl
                  bg-[#F7F0E6]
                  p-5
                "
              >
                <p className="font-sans text-[14px] font-medium text-[#655E55]">
                  Signed in as
                </p>

                <p
                  className="
                    mt-1 break-all font-sans text-[16px] font-normal leading-[26px] text-[#003F27]
                  "
                >
                  {email}
                </p>
              </div>

              {/* Backend error message */}

              {failure && (
                <p
                  role="alert"
                  className="
                    mb-4 rounded-xl
                    border border-red-200
                    bg-red-50
                    p-4 font-sans text-[13px] font-normal leading-5 text-red-700
                  "
                >
                  {messages[failure]}
                </p>
              )}

              {/* Email mismatch recovery */}

              {failure === "INVITATION_EMAIL_MISMATCH" && (
                <LogoutButton />
              )}

              {/* Email verification recovery */}

              {failure === "EMAIL_NOT_VERIFIED" && (
                <Link
                  href={
                    "/verify-email?reason=existing&from=invitation&email=" +
                    encodeURIComponent(email)
                  }
                  className="
                    mb-4 block
                    font-sans text-[15px] font-medium text-[#003F27] underline
                  "
                >
                  Request verification email
                </Link>
              )}

              {/* Authentication recovery */}

              {failure === "AUTH" && (
                <Link
                  href="/login?from=invitation"
                  className="
                    font-sans text-[15px] font-medium text-[#003F27] underline
                  "
                >
                  Sign in again
                </Link>
              )}

              {/* Accept invitation action */}

              {canSubmit ? (
                <button
                  type="button"
                  onClick={handleAcceptInvitation}
                  disabled={
                    busy || isOrganizationLoading
                  }
                  aria-busy={busy}
                  className="
                    flex min-h-[52px]
                    w-full items-center
                    justify-center gap-3
                    rounded-xl
                    bg-[#003F27]
                    px-5 py-3 font-sans text-[15px] font-medium text-white
                    transition-colors
                    hover:bg-[#075B39]
                    disabled:cursor-not-allowed
                    disabled:opacity-60
                  "
                >
                  {busy && (
                    <span
                      aria-hidden="true"
                      className="
                        h-5 w-5 animate-spin
                        rounded-full
                        border-2 border-white
                        border-t-transparent
                      "
                    />
                  )}

                  <strong className="font-medium">
                    {busy
                      ? "Accepting invitation..."
                      : failure
                        ? "Try again"
                        : "Accept invitation"}
                  </strong>
                </button>
              ) : (
                <Link
                  href="/dashboard"
                  className="
                    mt-4 block
                    text-center font-sans text-[15px] font-medium text-[#003F27] underline
                  "
                >
                  Go to dashboard
                </Link>
              )}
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
          -z-10 w-1/2 max-w-lg
        "
      >
        <path
          d="M5 170C170 68 215 190 360 50Q416 7 460 4"
          fill="none"
          stroke="#DB9400"
          strokeWidth="2"
        />

        <path
          d="M44 170C175 96 233 201 365 70Q420 25 460 22V170Z"
          fill="#00482C"
        />
      </svg>
    </main>
  );
}