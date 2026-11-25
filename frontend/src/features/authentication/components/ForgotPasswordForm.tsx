
"use client";

import { useEffect, useState, type FormEvent } from "react";
import Link from "next/link";

import DocketLogo from "./DocketLogo";

import { forgotPassword } from "../services/password-recovery.service";

import { ApiError } from "@/lib/api/api-client";

type FormView = "form" | "sent";

function ArrowRightIcon() {
  return (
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
  );
}

function ArrowLeftIcon() {
  return (
    <svg
      width="19"
      height="19"
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="2"
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden="true"
    >
      <path d="M19 12H5" />
      <path d="m12 19-7-7 7-7" />
    </svg>
  );
}

function EnvelopeIllustration() {
  return (
    <svg
      width="150"
      height="125"
      viewBox="0 0 160 135"
      fill="none"
      role="img"
      aria-label="Password reset email illustration"
    >
      {/* Envelope back */}
      <path
        d="M24 52L80 12L136 52V111C136 116 132 120 127 120H33C28 120 24 116 24 111V52Z"
        fill="#EADBC1"
      />

      {/* Letter */}
      <rect
        x="43"
        y="31"
        width="74"
        height="68"
        rx="7"
        fill="#FFFCF7"
        stroke="#E5D6BD"
      />

      {/* Docket symbol */}
      <path
        d="M73 43H81C89 43 94 48 94 56S89 69 81 69H73V43Z"
        stroke="#C49A55"
        strokeWidth="2.5"
      />

      <path
        d="M78 48H81C86 48 89 51 89 56S86 64 81 64H78V48Z"
        stroke="#C49A55"
        strokeWidth="1.7"
      />

      {/* Envelope front */}
      <path
        d="M24 52L80 93L136 52V111C136 116 132 120 127 120H33C28 120 24 116 24 111V52Z"
        fill="#E8D8BA"
      />

      <path
        d="M24 52L80 93L136 52"
        stroke="#D2B88F"
        strokeWidth="1.5"
      />

      {/* Decorative rays */}
      <path
        d="M126 25L130 14M139 34L149 26M140 47L153 45"
        stroke="#C49A55"
        strokeWidth="3"
        strokeLinecap="round"
      />
    </svg>
  );
}

export default function ForgotPasswordForm() {
  const [email, setEmail] = useState("");

  const [view, setView] = useState<FormView>("form");

  const [submittedEmail, setSubmittedEmail] = useState("");

  const [isSubmitting, setIsSubmitting] = useState(false);

  const [error, setError] = useState("");

  const [cooldown, setCooldown] = useState(0);

  // Resend countdown.
  useEffect(() => {
    if (cooldown <= 0) return;

    const timer = window.setTimeout(() => {
      setCooldown((previous) => Math.max(previous - 1, 0));
    }, 1000);

    return () => window.clearTimeout(timer);
  }, [cooldown]);

  async function requestResetLink(targetEmail: string) {
    if (isSubmitting || cooldown > 0) return;

    setIsSubmitting(true);
    setError("");

    try {
      await forgotPassword({
        email: targetEmail,
      });

      // Always display a generic confirmation.
      // Never reveal whether the account exists.
      setSubmittedEmail(targetEmail);
      setView("sent");
      setCooldown(60);

    } catch (err) {
      if (err instanceof ApiError && err.status === 429) {
        const retryAfter = Math.max(
          1,
          err.retryAfterSeconds ?? 60,
        );

        setCooldown(retryAfter);

        setError(
          `Too many requests. Please wait ${retryAfter} seconds before trying again.`,
        );
      } else {
        setError(
          err instanceof Error
            ? err.message
            : "Unable to process your request. Please try again.",
        );
      }
    } finally {
      setIsSubmitting(false);
    }
  }

  async function handleSubmit(
    event: FormEvent<HTMLFormElement>,
  ) {
    event.preventDefault();

    if (isSubmitting) return;

    const normalizedEmail = email.trim();

    if (!normalizedEmail) {
      setError("Please enter your email address.");
      return;
    }

    await requestResetLink(normalizedEmail);
  }

  async function handleResend() {
    if (cooldown > 0 || isSubmitting) return;

    await requestResetLink(submittedEmail);
  }

  // =========================================================
  // CHECK YOUR EMAIL SCREEN
  // =========================================================

  if (view === "sent") {
    return (
      <div className="flex w-full flex-col items-start">

        <div className="mb-7">
          <DocketLogo variant="dark" size="md" />
        </div>

        <h1 className="font-serif text-[32px] font-bold leading-tight tracking-[-0.035em] text-[#173e30] sm:text-[36px]">
          Check your{" "}
          <span className="text-[#c49a55]">email</span>
        </h1>

        <p className="mt-3 max-w-[420px] font-sans text-[15px] leading-relaxed text-[#69645e] sm:text-[16px]">
          If an account exists for{" "}
          <span className="font-semibold text-[#173e30]">
            {submittedEmail}
          </span>
          , we&apos;ll send a password reset link.
        </p>

        <div className="mt-3 h-[2px] w-12 rounded-full bg-[#c49a55]" />

        <div className="mt-6 flex w-full justify-center">
          <EnvelopeIllustration />
        </div>

        {error && (
          <p
            role="alert"
            className="w-full text-center text-sm text-red-600"
          >
            {error}
          </p>
        )}

        <div className="mt-3 flex w-full flex-wrap items-center justify-center gap-1 font-sans text-[14px] text-[#69645e]">
          <span>Didn&apos;t receive the email?</span>

          <button
            type="button"
            onClick={handleResend}
            disabled={isSubmitting || cooldown > 0}
            className="font-semibold text-[#173e30] underline underline-offset-4 hover:text-[#c49a55] disabled:cursor-not-allowed disabled:opacity-50"
          >
            {isSubmitting
              ? "Sending..."
              : cooldown > 0
                ? `Resend in ${cooldown}s`
                : "Resend link"}
          </button>
        </div>

        <Link
          href="/login"
          className="mt-6 inline-flex items-center gap-2 font-sans text-[14px] font-semibold text-[#173e30] underline underline-offset-4 transition-colors hover:text-[#c49a55]"
        >
          <ArrowLeftIcon />
          Back to sign in
        </Link>

      </div>
    );
  }

  // =========================================================
  // FORGOT PASSWORD FORM
  // =========================================================

  return (
    <div className="flex w-full flex-col items-start">

      {/* Docket logo */}
      <div className="mb-9">
        <DocketLogo variant="dark" size="md" />
      </div>

      {/* Heading */}
      <header className="w-full">
        <h1 className="font-serif text-[32px] font-bold leading-tight tracking-[-0.035em] text-[#173e30] sm:text-[36px]">
          Forgot your{" "}
          <span className="text-[#c49a55]">password?</span>
        </h1>

        <p className="mt-3 max-w-[430px] font-sans text-[16px] leading-relaxed text-[#69645e] sm:text-[18px]">
          No worries. Enter your email and we&apos;ll send you a link
          to reset your password.
        </p>

        <div className="mt-6 h-[2px] w-12 rounded-full bg-[#c49a55]" />
      </header>

      {/* Form */}
      <form
        onSubmit={handleSubmit}
        className="mt-8 flex w-full flex-col gap-6"
      >

        {error && (
          <p
            role="alert"
            className="rounded-lg border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700"
          >
            {error}
          </p>
        )}

        {/* Email */}
        <div className="space-y-2">
          <label
            htmlFor="forgot-email"
            className="block font-sans text-[14px] font-semibold text-[#173e30] sm:text-[15px]"
          >
            Email
          </label>

          <input
            id="forgot-email"
            type="email"
            value={email}
            onChange={(event) => {
              setEmail(event.target.value);
              setError("");
            }}
            placeholder="Enter your email"
            autoComplete="email"
            maxLength={255}
            required
            className="h-[54px] w-full rounded-[12px] border border-[#e1ddd6] bg-white px-4 font-sans text-[16px] text-[#292929] outline-none transition-all placeholder:text-[#99938c] focus:border-[#304633] focus:ring-2 focus:ring-[#304633]/10"
          />
        </div>

        {/* Submit */}
        <button
          type="submit"
          disabled={isSubmitting}
          className="flex h-[52px] w-full items-center justify-center gap-3 rounded-[11px] bg-[#075037] px-6 font-sans text-[16px] font-semibold text-white transition-all duration-200 hover:bg-[#06422f] active:scale-[0.99] disabled:cursor-not-allowed disabled:opacity-70"
        >
          {isSubmitting ? (
            <>
              <span className="h-4 w-4 animate-spin rounded-full border-2 border-white/40 border-t-white" />
              Sending...
            </>
          ) : (
            <>
              Send reset link
              <ArrowRightIcon />
            </>
          )}
        </button>

      </form>

      {/* Back to login */}
      <Link
        href="/login"
        className="mt-8 inline-flex items-center gap-2 font-sans text-[16px] font-semibold text-[#075037] underline underline-offset-4 transition-colors hover:text-[#c49a55]"
      >
        <ArrowLeftIcon />
        Back to sign in
      </Link>

    </div>
  );
}
