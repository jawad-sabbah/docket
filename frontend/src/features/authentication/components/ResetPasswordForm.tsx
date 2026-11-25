"use client";

import { useEffect, useState, type FormEvent } from "react";
import Link from "next/link";

import DocketLogo from "./DocketLogo";

import {
  resetPassword,
  validateResetPasswordToken,
} from "../services/password-recovery.service";

import { ApiError } from "@/lib/api/api-client";

interface ResetPasswordFormProps {
  token: string;
}

type ResetView =
  | "loading"
  | "form"
  | "success"
  | "invalid"
  | "error";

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

function EyeIcon({ visible }: { visible: boolean }) {
  return visible ? (
    <svg
      width="21"
      height="21"
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="1.8"
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden="true"
    >
      <path d="M2 12s3.6-7 10-7 10 7 10 7-3.6 7-10 7S2 12 2 12Z" />
      <circle cx="12" cy="12" r="3" />
    </svg>
  ) : (
    <svg
      width="21"
      height="21"
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="1.8"
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden="true"
    >
      <path d="m3 3 18 18" />
      <path d="M10.6 10.6a2 2 0 0 0 2.8 2.8" />
      <path d="M9.9 5.2A10.8 10.8 0 0 1 12 5c6.4 0 10 7 10 7a16 16 0 0 1-4 4.8" />
      <path d="M6.2 6.2C3.5 8.1 2 12 2 12s3.6 7 10 7c1.1 0 2.1-.2 3-.5" />
    </svg>
  );
}

function ArrowLeftIcon() {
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
      <path d="M19 12H5" />
      <path d="m12 19-7-7 7-7" />
    </svg>
  );
}

function SuccessIcon() {
  return (
    <div className="mx-auto flex h-16 w-16 items-center justify-center rounded-full bg-[#eaf2eb]">
      <svg
        width="34"
        height="34"
        viewBox="0 0 24 24"
        fill="none"
        stroke="#304633"
        strokeWidth="2"
        strokeLinecap="round"
        strokeLinejoin="round"
        aria-hidden="true"
      >
        <path d="M20 6 9 17l-5-5" />
      </svg>
    </div>
  );
}

export default function ResetPasswordForm({
  token,
}: ResetPasswordFormProps) {
  const [password, setPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");

  const [showPassword, setShowPassword] = useState(false);
  const [showConfirmPassword, setShowConfirmPassword] = useState(false);

  const [passwordError, setPasswordError] = useState("");
  const [confirmPasswordError, setConfirmPasswordError] = useState("");
  const [formError, setFormError] = useState("");

  const [isSubmitting, setIsSubmitting] = useState(false);

  // Initialize the view without setting state inside an effect.
  const [view, setView] = useState<ResetView>(
    token ? "loading" : "invalid"
  );

  const [validationAttempt, setValidationAttempt] = useState(0);

  // =========================================================
  // REMOVE TOKEN FROM VISIBLE URL
  // =========================================================

  // The token remains in component memory.
  // Remove it from the visible browser URL.

  useEffect(() => {
    const currentUrl = new URL(window.location.href);

    if (currentUrl.searchParams.has("token")) {
      currentUrl.searchParams.delete("token");

      window.history.replaceState(
        window.history.state,
        "",
        `${currentUrl.pathname}${currentUrl.search}${currentUrl.hash}`
      );
    }
  }, []);

  // =========================================================
  // VALIDATE RESET PASSWORD TOKEN
  // =========================================================

  useEffect(() => {
    // A missing token is already handled by the initial state.
    // Do not call setState synchronously inside this effect.
    if (!token) return;

    let isActive = true;

    async function validateToken() {
      try {
        const response = await validateResetPasswordToken({
          token,
        });

        if (!isActive) return;

        setView(response.valid ? "form" : "invalid");

      } catch (err) {
        if (!isActive) return;

        if (
          err instanceof ApiError &&
          err.code === "INVALID_PASSWORD_RESET_TOKEN"
        ) {
          setView("invalid");
        } else {
          setView("error");
        }
      }
    }

    void validateToken();

    return () => {
      isActive = false;
    };
  }, [token, validationAttempt]);

  // =========================================================
  // HANDLE PASSWORD RESET SUBMISSION
  // =========================================================

  async function handleSubmit(
    event: FormEvent<HTMLFormElement>
  ) {
    event.preventDefault();

    if (isSubmitting) return;

    setPasswordError("");
    setConfirmPasswordError("");
    setFormError("");

    if (!token) {
      setView("invalid");
      return;
    }

    // Backend password policy: 15–128 characters.

    if (password.length < 15 || password.length > 128) {
      setPasswordError(
        "Password must contain between 15 and 128 characters."
      );
      return;
    }

    if (password !== confirmPassword) {
      setConfirmPasswordError("Passwords do not match.");
      return;
    }

    setIsSubmitting(true);

    try {
      await resetPassword({
        token,
        new_password: password,
      });

      setPassword("");
      setConfirmPassword("");

      setView("success");

    } catch (err) {
      if (
        err instanceof ApiError &&
        err.code === "INVALID_PASSWORD_RESET_TOKEN"
      ) {
        setPassword("");
        setConfirmPassword("");
        setView("invalid");

      } else if (
        err instanceof ApiError &&
        err.status === 429
      ) {
        setFormError(
          `Too many requests. Please wait ${
            err.retryAfterSeconds ?? 60
          } seconds before trying again.`
        );

      } else {
        setFormError(
          err instanceof Error
            ? err.message
            : "Unable to reset your password. Please try again."
        );
      }

    } finally {
      setIsSubmitting(false);
    }
  }

  // =========================================================
  // LOADING SCREEN
  // =========================================================

  if (view === "loading") {
    return (
      <div className="flex w-full flex-col items-start">

        <div className="mb-8">
          <DocketLogo variant="dark" size="md" />
        </div>

        <div
          className="w-full text-center"
          role="status"
          aria-live="polite"
        >
          <div className="mx-auto flex h-16 w-16 items-center justify-center rounded-full bg-[#eaf2eb]">
            <span className="h-7 w-7 animate-spin rounded-full border-2 border-[#304633]/20 border-t-[#304633]" />
          </div>

          <h1 className="mt-6 font-serif text-[30px] font-bold text-[#173e30]">
            Verifying your{" "}
            <span className="text-[#c49a55]">
              reset link
            </span>
          </h1>

          <p className="mt-3 font-sans text-[15px] leading-relaxed text-[#69645e]">
            Please wait while we verify that your password
            reset link is valid.
          </p>
        </div>

      </div>
    );
  }

  // =========================================================
  // SUCCESS SCREEN
  // =========================================================

  if (view === "success") {
    return (
      <div className="flex w-full flex-col items-start">

        <div className="mb-8">
          <DocketLogo variant="dark" size="md" />
        </div>

        <div className="w-full text-center">

          <SuccessIcon />

          <h1 className="mt-6 font-serif text-[32px] font-bold leading-tight tracking-[-0.035em] text-[#173e30] sm:text-[36px]">
            Password{" "}
            <span className="text-[#c49a55]">reset!</span>
          </h1>

          <p className="mt-3 font-sans text-[15px] leading-relaxed text-[#69645e] sm:text-[16px]">
            Your password has been successfully updated.
            You can now sign in using your new password.
          </p>

          <Link
            href="/login"
            className="mt-8 flex h-[52px] w-full items-center justify-center gap-3 rounded-[11px] bg-[#075037] px-6 font-sans text-[16px] font-semibold text-white transition-colors hover:bg-[#06422f]"
          >
            Back to sign in
            <ArrowRightIcon />
          </Link>

        </div>
      </div>
    );
  }

  // =========================================================
  // INVALID / EXPIRED / USED / REVOKED TOKEN SCREEN
  // =========================================================

  if (view === "invalid") {
    return (
      <div className="flex w-full flex-col items-start">

        <div className="mb-8">
          <DocketLogo variant="dark" size="md" />
        </div>

        <div className="w-full text-center">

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

          <h1 className="mt-6 font-serif text-[30px] font-bold leading-tight text-[#173e30]">
            Reset link{" "}
            <span className="text-[#c49a55]">
              unavailable
            </span>
          </h1>

          <p className="mt-3 font-sans text-[15px] leading-relaxed text-[#69645e]">
            This password reset link is invalid, expired,
            or has already been used. Please request a new link.
          </p>

          <Link
            href="/forgot-password"
            className="mt-8 flex h-[52px] w-full items-center justify-center gap-3 rounded-[11px] bg-[#075037] px-6 font-sans text-[16px] font-semibold text-white transition-colors hover:bg-[#06422f]"
          >
            Request a new link
            <ArrowRightIcon />
          </Link>

          <Link
            href="/login"
            className="mt-6 inline-flex items-center gap-2 font-sans text-[14px] font-semibold text-[#173e30] underline underline-offset-4 hover:text-[#c49a55]"
          >
            <ArrowLeftIcon />
            Back to sign in
          </Link>

        </div>
      </div>
    );
  }

  // =========================================================
  // TEMPORARY VALIDATION ERROR SCREEN
  // =========================================================

  if (view === "error") {
    return (
      <div className="flex w-full flex-col items-start">

        <div className="mb-8">
          <DocketLogo variant="dark" size="md" />
        </div>

        <div className="w-full text-center">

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

          <h1 className="mt-6 font-serif text-[30px] font-bold leading-tight text-[#173e30]">
            Unable to verify your{" "}
            <span className="text-[#c49a55]">
              reset link
            </span>
          </h1>

          <p className="mt-3 font-sans text-[15px] leading-relaxed text-[#69645e]">
            We couldn&apos;t verify your link because of a temporary
            problem. Please try again.
          </p>

          <button
            type="button"
            onClick={() => {
              setView("loading");
              setValidationAttempt((previous) => previous + 1);
            }}
            className="mt-8 flex h-[52px] w-full items-center justify-center gap-3 rounded-[11px] bg-[#075037] px-6 font-sans text-[16px] font-semibold text-white transition-colors hover:bg-[#06422f]"
          >
            Try again
            <ArrowRightIcon />
          </button>

          <Link
            href="/forgot-password"
            className="mt-6 inline-flex items-center gap-2 font-sans text-[14px] font-semibold text-[#173e30] underline underline-offset-4 hover:text-[#c49a55]"
          >
            Request a new link
          </Link>

          <Link
            href="/login"
            className="mt-6 flex items-center justify-center gap-2 font-sans text-[14px] font-semibold text-[#173e30] underline underline-offset-4 hover:text-[#c49a55]"
          >
            <ArrowLeftIcon />
            Back to sign in
          </Link>

        </div>
      </div>
    );
  }

  // =========================================================
  // RESET PASSWORD FORM
  // =========================================================

  return (
    <div className="flex w-full flex-col items-start">

      {/* Logo */}

      <div className="mb-8">
        <DocketLogo variant="dark" size="md" />
      </div>

      {/* Heading */}

      <header className="w-full">

        <h1 className="font-serif text-[32px] font-bold leading-tight tracking-[-0.035em] text-[#173e30] sm:text-[36px]">
          Reset your{" "}
          <span className="text-[#c49a55]">password</span>
        </h1>

        <p className="mt-2 font-sans text-[15px] text-[#69645e]">
          Enter a new password for your{" "}
          <span className="font-semibold text-[#173e30]">
            Docket
          </span>{" "}
          account.
        </p>

        <div className="mt-5 h-[2px] w-12 rounded-full bg-[#c49a55]" />

      </header>

      {/* Password Form */}

      <form
        onSubmit={handleSubmit}
        className="mt-7 flex w-full flex-col gap-5"
      >

        {formError && (
          <p
            role="alert"
            className="rounded-lg border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700"
          >
            {formError}
          </p>
        )}

        {/* New Password */}

        <div className="space-y-2">

          <label
            htmlFor="reset-password"
            className="block font-sans text-[14px] font-semibold text-[#173e30]"
          >
            New password
          </label>

          <div className="relative">

            <input
              id="reset-password"
              type={showPassword ? "text" : "password"}
              value={password}
              onChange={(event) => {
                setPassword(event.target.value);
                setPasswordError("");
              }}
              placeholder="Enter new password"
              autoComplete="new-password"
              minLength={15}
              maxLength={128}
              required
              aria-invalid={Boolean(passwordError)}
              className={`h-[48px] w-full rounded-[11px] border bg-white px-4 pr-12 font-sans text-[14px] text-[#292929] outline-none transition-all placeholder:text-[#99938c] focus:border-[#304633] focus:ring-2 focus:ring-[#304633]/10 ${
                passwordError
                  ? "border-red-500"
                  : "border-[#e1ddd6]"
              }`}
            />

            <button
              type="button"
              onClick={() =>
                setShowPassword((previous) => !previous)
              }
              aria-label={
                showPassword ? "Hide password" : "Show password"
              }
              aria-pressed={showPassword}
              className="absolute right-4 top-1/2 -translate-y-1/2 text-[#929292] hover:text-[#304633]"
            >
              <EyeIcon visible={showPassword} />
            </button>

          </div>

          {passwordError && (
            <p role="alert" className="text-xs text-red-600">
              {passwordError}
            </p>
          )}

          <p className="text-[12px] text-[#827d73]">
            Use between 15 and 128 characters.
          </p>

        </div>

        {/* Confirm Password */}

        <div className="space-y-2">

          <label
            htmlFor="confirm-reset-password"
            className="block font-sans text-[14px] font-semibold text-[#173e30]"
          >
            Confirm password
          </label>

          <div className="relative">

            <input
              id="confirm-reset-password"
              type={showConfirmPassword ? "text" : "password"}
              value={confirmPassword}
              onChange={(event) => {
                setConfirmPassword(event.target.value);
                setConfirmPasswordError("");
              }}
              placeholder="Confirm new password"
              autoComplete="new-password"
              maxLength={128}
              required
              aria-invalid={Boolean(confirmPasswordError)}
              className={`h-[48px] w-full rounded-[11px] border bg-white px-4 pr-12 font-sans text-[14px] text-[#292929] outline-none transition-all placeholder:text-[#99938c] focus:border-[#304633] focus:ring-2 focus:ring-[#304633]/10 ${
                confirmPasswordError
                  ? "border-red-500"
                  : "border-[#e1ddd6]"
              }`}
            />

            <button
              type="button"
              onClick={() =>
                setShowConfirmPassword((previous) => !previous)
              }
              aria-label={
                showConfirmPassword
                  ? "Hide confirmation password"
                  : "Show confirmation password"
              }
              aria-pressed={showConfirmPassword}
              className="absolute right-4 top-1/2 -translate-y-1/2 text-[#929292] hover:text-[#304633]"
            >
              <EyeIcon visible={showConfirmPassword} />
            </button>

          </div>

          {confirmPasswordError && (
            <p role="alert" className="text-xs text-red-600">
              {confirmPasswordError}
            </p>
          )}

        </div>

        {/* Submit */}

        <button
          type="submit"
          disabled={isSubmitting}
          className="mt-1 flex h-[50px] w-full items-center justify-center gap-3 rounded-[11px] bg-[#075037] px-6 font-sans text-[15px] font-semibold text-white transition-colors hover:bg-[#06422f] disabled:cursor-not-allowed disabled:opacity-70"
        >
          {isSubmitting ? (
            <>
              <span className="h-4 w-4 animate-spin rounded-full border-2 border-white/40 border-t-white" />
              Resetting password...
            </>
          ) : (
            <>
              Reset password
              <ArrowRightIcon />
            </>
          )}
        </button>

      </form>

      {/* Back to Login */}

      <Link
        href="/login"
        className="mt-6 inline-flex items-center gap-2 font-sans text-[14px] font-semibold text-[#173e30] underline underline-offset-4 hover:text-[#c49a55]"
      >
        <ArrowLeftIcon />
        Back to sign in
      </Link>

    </div>
  );
}
