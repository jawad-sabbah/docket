"use client";

import { useEffect, useState } from "react";
import { useSearchParams } from "next/navigation";
import Link from "next/link";

import DocketLogo from "./DocketLogo";
import { resendVerificationEmail } from "../services/verification.service";
import { ApiError } from "@/lib/api/api-client";

// =========================================================
// COMPONENT PROPS
// =========================================================

interface VerificationEmailSentProps {
  email: string;
  emailSent: boolean;
  isExistingAccount?: boolean;
}

// =========================================================
// ENVELOPE ILLUSTRATION
// =========================================================

function EnvelopeIllustration() {
  return (
    <svg
      viewBox="0 0 240 190"
      width="220"
      height="175"
      fill="none"
      role="img"
      aria-label="Verification email illustration"
    >
      <defs>
        <linearGradient
          id="envelope-back"
          x1="40"
          y1="30"
          x2="200"
          y2="160"
        >
          <stop stopColor="#F5E8D0" />
          <stop offset="1" stopColor="#D8C19C" />
        </linearGradient>

        <linearGradient
          id="envelope-front"
          x1="40"
          y1="100"
          x2="200"
          y2="170"
        >
          <stop stopColor="#F7EBD8" />
          <stop offset="1" stopColor="#DDC7A5" />
        </linearGradient>
      </defs>

      {/* Envelope back */}

      <path
        d="M35 76L120 22L205 76V145C205 153 198 160 190 160H50C42 160 35 153 35 145V76Z"
        fill="url(#envelope-back)"
      />

      {/* Letter */}

      <rect
        x="74"
        y="35"
        width="92"
        height="105"
        rx="10"
        fill="#FFFCF7"
        stroke="#E9DDCB"
      />

      {/* Docket mark */}

      <path
        d="M110 55H120C130 55 135 61 135 70S130 85 120 85H110V55Z"
        stroke="#C49A55"
        strokeWidth="3"
      />

      <path
        d="M115 60H120C126 60 130 64 130 70S126 80 120 80H115V60Z"
        stroke="#C49A55"
        strokeWidth="2"
      />

      {/* Letter lines */}

      <rect
        x="91"
        y="99"
        width="58"
        height="5"
        rx="2.5"
        fill="#E3D4BD"
      />

      <rect
        x="91"
        y="111"
        width="42"
        height="5"
        rx="2.5"
        fill="#E3D4BD"
      />

      {/* Envelope front */}

      <path
        d="M35 78L120 135L205 78V145C205 153 198 160 190 160H50C42 160 35 153 35 145V78Z"
        fill="url(#envelope-front)"
      />

      <path
        d="M35 78L100 130L120 145L140 130L205 78"
        stroke="#D6C09D"
        strokeWidth="1.5"
      />

      {/* Decorative lines */}

      <path
        d="M185 22L189 9M200 30L210 20M203 45L217 41"
        stroke="#C49A55"
        strokeWidth="3"
        strokeLinecap="round"
      />
    </svg>
  );
}

// =========================================================
// VERIFICATION EMAIL SENT
// =========================================================

export default function VerificationEmailSent({
  email,
  emailSent,
  isExistingAccount = false,
}: VerificationEmailSentProps) {

  // =======================================================
  // INVITATION CONTEXT — DOC-31
  // =======================================================

  const searchParams = useSearchParams();

  const fromInvitation =
    searchParams.get("from") === "invitation";

  // Preserve invitation navigation during authentication.

  const loginHref = fromInvitation
    ? "/login?from=invitation"
    : "/login";

  const registerHref = fromInvitation
    ? "/register?from=invitation"
    : "/register";

  // =======================================================
  // COMPONENT STATES
  // =======================================================

  const [isResending, setIsResending] =
    useState(false);

  const [cooldown, setCooldown] = useState(0);

  const [message, setMessage] = useState("");

  const [error, setError] = useState("");

  // =======================================================
  // RESEND COOLDOWN TIMER
  // =======================================================

  useEffect(() => {
    if (cooldown <= 0) return;

    const timer = window.setTimeout(() => {
      setCooldown((previous) => previous - 1);
    }, 1000);

    return () => window.clearTimeout(timer);
  }, [cooldown]);

  // =======================================================
  // RESEND VERIFICATION EMAIL
  // =======================================================

  async function handleResend() {
    if (isResending || cooldown > 0) return;

    setIsResending(true);
    setMessage("");
    setError("");

    try {
      const result = await resendVerificationEmail({
        email,
      });

      setMessage(
        result.message ||
          "If an eligible account exists, a verification email will be sent."
      );

      setCooldown(60);

    } catch (err) {
      if (err instanceof ApiError && err.status === 429) {
        setError(
          "Too many requests. Please wait before requesting another email."
        );
      } else {
        setError(
          err instanceof Error
            ? err.message
            : "Unable to resend verification email."
        );
      }
    } finally {
      setIsResending(false);
    }
  }

  // =======================================================
  // MAIN RENDER
  // =======================================================

  return (
    <div className="mx-auto flex w-full max-w-[540px] flex-col items-center text-center">

      {/* Docket logo */}

      <div className="mb-7">
        <DocketLogo variant="dark" size="lg" />
      </div>

      {/* Envelope illustration */}

      <div className="mb-3">
        <EnvelopeIllustration />
      </div>

      {/* Heading */}

      <h1 className="font-serif text-[34px] font-bold tracking-[-0.035em] text-[#173e30] sm:text-[42px]">
        {isExistingAccount ? (
          <>
            Verify your{" "}
            <span className="text-[#c49a55]">
              email
            </span>
          </>
        ) : emailSent ? (
          <>
            Check your{" "}
            <span className="text-[#c49a55]">
              inbox
            </span>
          </>
        ) : (
          <>
            Account{" "}
            <span className="text-[#c49a55]">
              created
            </span>
          </>
        )}
      </h1>

      {/* Description */}

      <p className="mt-3 max-w-[470px] font-sans text-[15px] leading-relaxed text-[#69645e] sm:text-[17px]">
        {isExistingAccount
          ? "An account already exists with this email address. If you haven't verified it yet, request a new verification link below. If you've already verified it, you can sign in."
          : emailSent
            ? "We sent a verification link to your email address. Open your inbox and click the link to verify your account."
            : "Your account was created, but we couldn't send your verification email. You can request another one below."}
      </p>

      {/* Email address */}

      <div className="mt-7 flex min-h-[56px] w-full max-w-[320px] items-center justify-center gap-3 rounded-[13px] border border-[#e5d6bd] bg-[#f5eee3] px-4">
        <svg
          width="22"
          height="22"
          viewBox="0 0 24 24"
          fill="none"
          stroke="#9C9A49"
          strokeWidth="1.8"
          strokeLinecap="round"
          strokeLinejoin="round"
          aria-hidden="true"
        >
          <rect
            x="2"
            y="4"
            width="20"
            height="16"
            rx="2"
          />

          <path d="m22 7-10 7L2 7" />
        </svg>

        <span className="break-all font-sans text-[15px] font-semibold text-[#263e31]">
          {email}
        </span>
      </div>

      {/* Open Gmail */}

      <a
        href="https://mail.google.com/"
        target="_blank"
        rel="noopener noreferrer"
        className="mt-7 flex h-[52px] w-full max-w-[405px] items-center justify-center gap-3 rounded-[12px] bg-[#304633] px-6 font-sans text-[16px] font-semibold text-white transition-colors hover:bg-[#24392a]"
      >
        Open Gmail

        <svg
          width="19"
          height="19"
          viewBox="0 0 24 24"
          fill="none"
          stroke="currentColor"
          strokeWidth="1.8"
          strokeLinecap="round"
          strokeLinejoin="round"
          aria-hidden="true"
        >
          <path d="M14 3h7v7" />
          <path d="M10 14L21 3" />
          <path d="M21 13v6a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h6" />
        </svg>
      </a>

      {/* Resend verification email */}

      <div className="mt-7 flex flex-wrap items-center justify-center gap-2 font-sans text-[14px]">
        <span className="text-[#827d73]">
          {isExistingAccount
            ? "Need a new verification link?"
            : "Didn't receive it?"}
        </span>

        <button
          type="button"
          onClick={handleResend}
          disabled={isResending || cooldown > 0}
          aria-busy={isResending}
          className="font-semibold text-[#173e30] underline underline-offset-4 transition-colors hover:text-[#c49a55] disabled:cursor-not-allowed disabled:opacity-50"
        >
          {isResending
            ? "Sending..."
            : cooldown > 0
              ? `Resend in ${cooldown}s`
              : "Resend email"}
        </button>
      </div>

      {/* Resend success */}

      {message && (
        <p
          role="status"
          aria-live="polite"
          className="mt-3 text-sm leading-relaxed text-[#304633]"
        >
          {message}
        </p>
      )}

      {/* Resend error */}

      {error && (
        <p
          role="alert"
          className="mt-3 text-sm text-red-600"
        >
          {error}
        </p>
      )}

      {/* Sign in after verification — DOC-31 */}

      {(isExistingAccount || fromInvitation) && (
        <p className="mt-5 max-w-[405px] font-sans text-[14px] text-[#69645e]">
          {fromInvitation
            ? "After verifying your email, return to this tab to continue with your invitation."
            : "Already verified?"}{" "}

          <Link
            href={loginHref}
            className="font-semibold text-[#173e30] underline underline-offset-4 hover:text-[#c49a55]"
          >
            Sign in
          </Link>
        </p>
      )}

      {/* Use another email — preserve invitation context */}

      <Link
        href={registerHref}
        className="mt-5 font-sans text-[14px] font-semibold text-[#173e30] underline underline-offset-4 hover:text-[#c49a55]"
      >
        Use another email
      </Link>

    </div>
  );
}