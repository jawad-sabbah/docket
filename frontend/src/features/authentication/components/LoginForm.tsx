"use client";

import {
  useRouter,
  useSearchParams,
} from "next/navigation";
import { useRef, useState, type FormEvent } from "react";
import Link from "next/link";

import DocketLogo from "./DocketLogo";

import { loginUser } from "../services/login.service";
import type { LoginUserResponse } from "../types/login.types";
import { ApiError } from "@/lib/api/api-client";
import { useAuth } from "../providers/AuthProvider";

function EyeIcon({ visible }: { visible: boolean }) {
  return visible ? (
    <svg
      width="22"
      height="22"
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
      width="22"
      height="22"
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

function ArrowRightIcon() {
  return (
    <svg
      width="17"
      height="17"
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

export default function LoginForm() {
  const router = useRouter();
  const searchParams = useSearchParams();

  const fromInvitation =
    searchParams.get("from") === "invitation";

  const { establishSession } = useAuth();

  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);

  const [emailError, setEmailError] = useState("");
  const [passwordError, setPasswordError] = useState("");
  const [formError, setFormError] = useState("");

  const [isSubmitting, setIsSubmitting] = useState(false);

  const [
    isRedirectingToVerification,
    setIsRedirectingToVerification,
  ] = useState(false);

  const submissionLock = useRef(false);

  function handleApiError(error: unknown) {
    if (error instanceof ApiError) {
      // Login rate limit.
      if (error.status === 429) {
        setFormError(
          "Too many login attempts. Please wait 15 minutes before trying again."
        );
        return;
      }

      // Server errors.
      if (error.status >= 500) {
        setFormError(
          "Our server is temporarily unavailable. Please try again later."
        );
        return;
      }

      switch (error.code) {
        case "INVALID_CREDENTIALS":
          setFormError("Invalid email or password.");
          return;

        case "INACTIVE_USER":
          setFormError(
            "Your account is inactive. Please contact support."
          );
          return;

        case "INVALID_EMAIL":
          setEmailError(error.message);
          return;
      }

      // Standard FastAPI validation errors.
      const firstIssue = error.details?.[0];
      const field =
        firstIssue?.loc?.[firstIssue.loc.length - 1];

      if (field === "email") {
        setEmailError(error.message);
        return;
      }

      if (field === "password") {
        setPasswordError(error.message);
        return;
      }

      setFormError(error.message);
      return;
    }

    setFormError(
      error instanceof Error
        ? error.message
        : "Something went wrong. Please try again."
    );
  }

  async function handleSubmit(
    event: FormEvent<HTMLFormElement>
  ) {
    event.preventDefault();

    if (submissionLock.current) return;

    setEmailError("");
    setPasswordError("");
    setFormError("");

    const normalizedEmail = email.trim();

    if (!normalizedEmail) {
      setEmailError("Email address is required.");
      return;
    }

    if (normalizedEmail.length > 255) {
      setEmailError(
        "Email must not exceed 255 characters."
      );
      return;
    }

    if (!password) {
      setPasswordError("Password is required.");
      return;
    }

    if (password.length > 128) {
      setPasswordError(
        "Password must not exceed 128 characters."
      );
      return;
    }

    submissionLock.current = true;

    const startTime = Date.now();

    setIsSubmitting(true);
    setIsRedirectingToVerification(false);

    let nextPath: string | null = null;
    let pendingSession: LoginUserResponse | null = null;
    let pendingError: unknown;
    let hasPendingError = false;

    try {
      const result = await loginUser({
        email: normalizedEmail,
        password,
      });

      // Store the successful response temporarily.
      // Establish the session after the loading animation.
      pendingSession = result;

    } catch (error) {
      // Existing account that has not verified its email.
      if (
        error instanceof ApiError &&
        error.code === "EMAIL_NOT_VERIFIED"
      ) {
        const params = new URLSearchParams({
          email: normalizedEmail,
          reason: "existing",
        });

        if (fromInvitation) {
          params.set("from", "invitation");
        }

        nextPath = `/verify-email?${params.toString()}`;

        setIsRedirectingToVerification(true);

      } else {
        // Save the error without displaying it immediately.
        pendingError = error;
        hasPendingError = true;
      }

    } finally {
      // Keep the loading animation visible for at least 1.5 seconds.
      const elapsed = Date.now() - startTime;
      const remaining = Math.max(0, 1500 - elapsed);

      if (remaining > 0) {
        await new Promise<void>((resolve) =>
          window.setTimeout(resolve, remaining)
        );
      }

      // Finish loading first.
      setIsSubmitting(false);
      submissionLock.current = false;

      // Display errors only after loading finishes.
      if (hasPendingError) {
        handleApiError(pendingError);
      }

      // Establish the session only after loading finishes.
      if (pendingSession) {
        establishSession(
          pendingSession.access_token,
          pendingSession.user,
        );

        return;
      }

      // Redirect unverified accounts to verification.
      if (nextPath) {
        router.replace(nextPath);
      }
    }
  }

  return (
    <section className="flex min-h-screen w-full items-center justify-center bg-[#fcf7f0] px-6 py-10 sm:px-10 lg:px-16 xl:px-20">

      <div className="mx-auto w-full max-w-none lg:max-w-125">

        {/* Docket logo */}
        <div className="mb-7">
          <DocketLogo variant="dark" size="lg" />
        </div>

        {/* Heading */}
        <header className="mb-7">
          <h1 className="font-sans text-page-title tracking-[-0.035em] text-[#263e31]">
            Welcome{" "}
            <span>back</span>
          </h1>

          <p className="mt-2 font-sans text-body text-[#827d73]">
            Sign in to your{" "}
            <span className="font-medium text-[#304633]">
              Docket
            </span>{" "}
            account.
          </p>

          <div className="mt-4 h-[2px] w-12 rounded-full bg-[#c49a55]" />
        </header>

        {/* Invitation notice */}
        {fromInvitation && (
          <div
            className="
              mb-5 rounded-xl
              border border-[#E6DDD1]
              bg-[#F7F0E6]
              px-4 py-3
            "
          >
            <p className="text-body text-[#304633]">
              Use the email address that received
              your organization invitation.
            </p>
          </div>
        )}

        {/* Login form */}
        <form
          onSubmit={handleSubmit}
          noValidate
          className="flex flex-col gap-[19px]"
        >

          {/* General error */}
          {formError && (
            <div
              role="alert"
              className="rounded-lg border border-red-200 bg-red-50 px-4 py-3 text-[13px] font-normal text-red-700"
            >
              {formError}
            </div>
          )}

          {/* Email */}
          <div className="min-w-0 space-y-2">
            <label
              htmlFor="login-email"
              className="block font-sans text-label text-[#263e31]"
            >
              Email
            </label>

            <input
              id="login-email"
              type="email"
              value={email}
              onChange={(event) => {
                setEmail(event.target.value);
                setEmailError("");
                setFormError("");
              }}
              placeholder="Enter your email"
              autoComplete="username"
              maxLength={255}
              required
              aria-invalid={Boolean(emailError)}
              aria-describedby={
                emailError
                  ? "login-email-error"
                  : undefined
              }
              className={`h-[48px] w-full rounded-[12px] border bg-white px-4 font-sans text-input text-[#292929] outline-none transition-all placeholder:text-[#99938c] focus:border-[#304633] focus:ring-2 focus:ring-[#304633]/10 ${
                emailError
                  ? "border-red-500"
                  : "border-[#e1ddd6]"
              }`}
            />

            {emailError && (
              <p
                id="login-email-error"
                role="alert"
                className="text-[13px] font-normal leading-5 text-red-600"
              >
                {emailError}
              </p>
            )}
          </div>

          {/* Password */}
          <div className="min-w-0 space-y-2">
            <label
              htmlFor="login-password"
              className="block font-sans text-label text-[#263e31]"
            >
              Password
            </label>

            <div className="relative">
              <input
                id="login-password"
                type={showPassword ? "text" : "password"}
                value={password}
                onChange={(event) => {
                  setPassword(event.target.value);
                  setPasswordError("");
                  setFormError("");
                }}
                placeholder="Enter your password"
                autoComplete="current-password"
                maxLength={128}
                required
                aria-invalid={Boolean(passwordError)}
                aria-describedby={
                  passwordError
                    ? "login-password-error"
                    : undefined
                }
                className={`h-[48px] w-full rounded-[12px] border bg-white px-4 pr-12 font-sans text-input text-[#292929] outline-none transition-all placeholder:text-[#99938c] focus:border-[#304633] focus:ring-2 focus:ring-[#304633]/10 ${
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
                  showPassword
                    ? "Hide password"
                    : "Show password"
                }
                aria-pressed={showPassword}
                className="absolute right-4 top-1/2 -translate-y-1/2 text-[#929292] transition-colors hover:text-[#304633]"
              >
                <EyeIcon visible={showPassword} />
              </button>
            </div>

            {passwordError && (
              <p
                id="login-password-error"
                role="alert"
                className="text-[13px] font-normal leading-5 text-red-600"
              >
                {passwordError}
              </p>
            )}
          </div>

          {/* Forgot password */}
          <div className="-mt-1 flex justify-end">
            <Link
              href="/forgot-password"
              className="font-sans text-navigation text-[#304633] underline underline-offset-4 transition-colors hover:text-[#c49a55]"
            >
              Forgot password?
            </Link>
          </div>

          {/* Sign in button */}
          <button
            type="submit"
            disabled={isSubmitting}
            aria-busy={isSubmitting}
            className="mt-1 flex h-[48px] w-full items-center justify-center gap-2 rounded-[11px] bg-[#304633] px-6 font-sans text-button text-white transition-all duration-200 hover:bg-[#24392a] active:scale-[0.99] focus-visible:outline-2 focus-visible:outline-offset-4 focus-visible:outline-[#304633] disabled:cursor-not-allowed disabled:opacity-90"
          >
            {isSubmitting ? (
              isRedirectingToVerification
                ? "Opening verification..."
                : "Signing in..."
            ) : (
              <>
                Sign in
                <ArrowRightIcon />
              </>
            )}
          </button>

          {/* Loading animation */}
          {isSubmitting && (
            <div
              role="status"
              aria-live="polite"
              className="mt-3 space-y-3"
            >
              <p className="flex items-center justify-center gap-1 font-sans text-helper">
                {isRedirectingToVerification
                  ? "Preparing your verification options..."
                  : "Signing in to your Docket account"}

                <span
                  className="docket-loading-dots"
                  aria-hidden="true"
                >
                  <span>.</span>
                  <span>.</span>
                  <span>.</span>
                </span>
              </p>

              <div className="relative h-[5px] w-full overflow-hidden rounded-full bg-[#eee8df]">
                <div className="docket-loading-bar absolute left-0 top-0 h-full w-[35%] rounded-full bg-gradient-to-r from-[#c49a55] to-[#304633]" />
              </div>

              <p className="text-center font-sans text-helper">
                Please wait while we authenticate your account.
              </p>
            </div>
          )}
        </form>

        {/* Create account */}
        <p className="mt-7 text-center font-sans text-body text-[#827d73]">
          Don&apos;t have an account?{" "}
          <Link
            href={
              fromInvitation
                ? "/register?from=invitation"
                : "/register"
            }
            className="text-navigation text-[#304633] hover:text-[#c49a55]"
          >
            Create account
          </Link>
        </p>

      </div>
    </section>
  );
}