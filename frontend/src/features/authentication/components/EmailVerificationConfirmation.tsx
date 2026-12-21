
"use client";

import { useEffect, useRef, useState } from "react";
import Link from "next/link";

import DocketLogo from "./DocketLogo";

import {
  verifyEmail,
  resendVerificationEmail,
} from "../services/verification.service";

import { ApiError } from "@/lib/api/api-client";

interface EmailVerificationConfirmationProps {
  token: string;
  email?: string;
}

type VerificationStatus =
  | "verifying"
  | "success"
  | "invalid"
  | "error";

export default function EmailVerificationConfirmation({
  token,
  email,
}: EmailVerificationConfirmationProps) {
  const [status, setStatus] =
    useState<VerificationStatus>("verifying");

  const [errorMessage, setErrorMessage] = useState("");

  const [isResending, setIsResending] = useState(false);
  const [cooldown, setCooldown] = useState(0);
  const [resendMessage, setResendMessage] = useState("");
  const [resendError, setResendError] = useState("");

  // Derive invalid status when no token is provided.
  // This avoids synchronous setState calls inside useEffect.
  const currentStatus: VerificationStatus = !token
    ? "invalid"
    : status;

  // Prevent duplicate verification requests in development Strict Mode.
  const verificationStarted = useRef(false);

  // Verify email when the component receives a token.
  useEffect(() => {
    if (!token || verificationStarted.current) return;

    verificationStarted.current = true;

    async function confirmEmail() {
      try {
        await verifyEmail({ token });

        setStatus("success");
      } catch (error) {
        if (
          error instanceof ApiError &&
          (
            error.code === "INVALID_VERIFICATION_TOKEN" ||
            error.status === 400 ||
            error.status === 422
          )
        ) {
          setStatus("invalid");
        } else {
          setErrorMessage(
            error instanceof Error
              ? error.message
              : "Unable to verify your email. Please try again."
          );

          setStatus("error");
        }
      }
    }

    void confirmEmail();
  }, [token]);

  // Resend cooldown.
  useEffect(() => {
    if (cooldown <= 0) return;

    const timer = window.setTimeout(() => {
      setCooldown((previous) => previous - 1);
    }, 1000);

    return () => window.clearTimeout(timer);
  }, [cooldown]);

  // Resend verification email.
  async function handleResend() {
    if (!email || isResending || cooldown > 0) return;

    setIsResending(true);
    setResendMessage("");
    setResendError("");

    try {
      const result = await resendVerificationEmail({ email });

      setResendMessage(
        result.message ||
          "If an eligible account exists, a verification email will be sent."
      );

      setCooldown(60);
    } catch (error) {
      if (error instanceof ApiError && error.status === 429) {
        setResendError(
          "Too many requests. Please wait before requesting another email."
        );
      } else {
        setResendError(
          error instanceof Error
            ? error.message
            : "Unable to resend verification email."
        );
      }
    } finally {
      setIsResending(false);
    }
  }

  return (
    <div className="mx-auto flex w-full max-w-[540px] flex-col items-center text-center">

      {/* Docket logo */}
      <div className="mb-7">
        <DocketLogo variant="dark" size="lg" />
      </div>

      {/* Verifying */}
      {currentStatus === "verifying" && (
        <>
          <div className="flex h-[100px] w-[100px] items-center justify-center rounded-full bg-[#f5eee3]">
            <div className="h-11 w-11 animate-spin rounded-full border-[4px] border-[#e5d6bd] border-t-[#304633]" />
          </div>

          <h1 className="mt-7 font-sans text-[28px] font-bold leading-[1.2] tracking-[-0.035em] text-[#173e30] sm:text-[32px]">
            Verifying your{" "}
            email
          </h1>

          <p className="mt-3 max-w-[420px] font-sans text-[16px] font-normal leading-[26px] text-[#69645e]">
            Please wait while we verify your email address and
            activate your Docket account.
          </p>
        </>
      )}

      {/* Verification successful */}
      {currentStatus === "success" && (
        <>
          <div className="flex h-[100px] w-[100px] items-center justify-center rounded-full bg-[#e8f1e9]">
            <svg
              width="54"
              height="54"
              viewBox="0 0 24 24"
              fill="none"
              stroke="#304633"
              strokeWidth="1.8"
              strokeLinecap="round"
              strokeLinejoin="round"
              aria-hidden="true"
            >
              <path d="M20 6L9 17l-5-5" />
            </svg>
          </div>

          <h1 className="mt-7 font-sans text-[28px] font-bold leading-[1.2] tracking-[-0.035em] text-[#173e30] sm:text-[32px]">
            Email verified!
          </h1>

          <p className="mt-3 max-w-[440px] font-sans text-[16px] font-normal leading-[26px] text-[#69645e]">
            Your email address has been successfully verified.
            Your Docket account is now ready.
          </p>

          {email && (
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
                <rect x="2" y="4" width="20" height="16" rx="2" />
                <path d="m22 7-10 7L2 7" />
              </svg>

              <span className="break-all font-sans text-[16px] font-normal text-[#263e31]">
                {email}
              </span>
            </div>
          )}

          <Link
            href="/login"
            className="mt-7 flex h-[52px] w-full max-w-[405px] items-center justify-center gap-2 rounded-[12px] bg-[#304633] px-6 font-sans text-[15px] font-medium text-white transition-colors hover:bg-[#24392a]"
          >
            Continue to sign in

            <svg
              width="18"
              height="18"
              viewBox="0 0 24 24"
              fill="none"
              stroke="currentColor"
              strokeWidth="2"
              strokeLinecap="round"
              strokeLinejoin="round"
              aria-hidden="true"
            >
              <path d="M5 12h14" />
              <path d="m13 5 7 7-7 7" />
            </svg>
          </Link>
        </>
      )}

      {/* Invalid or expired token */}
      {currentStatus === "invalid" && (
        <>
          <div className="flex h-[100px] w-[100px] items-center justify-center rounded-full bg-[#f8eee2]">
            <svg
              width="48"
              height="48"
              viewBox="0 0 24 24"
              fill="none"
              stroke="#C49A55"
              strokeWidth="1.8"
              strokeLinecap="round"
              strokeLinejoin="round"
              aria-hidden="true"
            >
              <circle cx="12" cy="12" r="10" />
              <path d="M12 7v6" />
              <path d="M12 16h.01" />
            </svg>
          </div>

          <h1 className="mt-7 font-sans text-[28px] font-bold leading-[1.2] tracking-[-0.035em] text-[#173e30] sm:text-[32px]">
            Verification link{" "}
            expired
          </h1>

          <p className="mt-3 max-w-[440px] font-sans text-[16px] font-normal leading-[26px] text-[#69645e]">
            This verification link is invalid, expired, or has
            already been used. You can request a new verification
            email to continue.
          </p>

          {email ? (
            <button
              type="button"
              onClick={handleResend}
              disabled={isResending || cooldown > 0}
              className="mt-7 flex h-[52px] w-full max-w-[405px] items-center justify-center rounded-[12px] bg-[#304633] px-6 font-sans text-[15px] font-medium tabular-nums text-white transition-colors hover:bg-[#24392a] disabled:cursor-not-allowed disabled:opacity-60"
            >
              {isResending
                ? "Sending..."
                : cooldown > 0
                  ? `Resend available in ${cooldown}s`
                  : "Resend verification email"}
            </button>
          ) : (
            <Link
              href="/register"
              className="mt-7 flex h-[52px] w-full max-w-[405px] items-center justify-center rounded-[12px] bg-[#304633] px-6 font-sans text-[15px] font-medium text-white hover:bg-[#24392a]"
            >
              Return to registration
            </Link>
          )}

          {resendMessage && (
            <p
              role="status"
              aria-live="polite"
              className="mt-4 font-sans text-[13px] font-normal leading-5 text-[#304633]"
            >
              {resendMessage}
            </p>
          )}

          {resendError && (
            <p
              role="alert"
              className="mt-4 font-sans text-[13px] font-normal leading-5 text-red-600"
            >
              {resendError}
            </p>
          )}
        </>
      )}

      {/* Unexpected server/network error */}
      {currentStatus === "error" && (
        <>
          <div className="flex h-[100px] w-[100px] items-center justify-center rounded-full bg-[#fcebea]">
            <svg
              width="48"
              height="48"
              viewBox="0 0 24 24"
              fill="none"
              stroke="#B84A43"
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

          <h1 className="mt-7 font-sans text-[28px] font-bold leading-[1.2] tracking-[-0.035em] text-[#173e30] sm:text-[32px]">
            Something went{" "}
            wrong
          </h1>

          <p className="mt-3 max-w-[440px] font-sans text-[16px] font-normal leading-[26px] text-[#69645e]">
            {errorMessage}
          </p>

          <p className="mt-5 font-sans text-[13px] font-normal leading-5 text-[#5f6b66]">
            Please try opening your verification link again later.
          </p>

          <Link
            href="/register"
            className="mt-7 flex h-[52px] w-full max-w-[405px] items-center justify-center rounded-[12px] bg-[#304633] px-6 font-sans text-[15px] font-medium text-white hover:bg-[#24392a]"
          >
            Return to registration
          </Link>
        </>
      )}
    </div>
  );
}
