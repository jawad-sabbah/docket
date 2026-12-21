"use client";

import { useRouter, useSearchParams } from "next/navigation";
import { useRef, useState, type FormEvent } from "react";
import Link from "next/link";

import DocketLogo from "./DocketLogo";
import PasswordInput from "./PasswordInput";

import { registerUser } from "../services/registration.service";
import type { RegisterUserResponse } from "../types/registration.types";
import { ApiError } from "@/lib/api/api-client";

// =========================================================
// FORM TYPES
// =========================================================

type FormValues = {
  firstName: string;
  lastName: string;
  email: string;
  password: string;
  confirmPassword: string;
};

type FormErrors = Partial<Record<keyof FormValues, string>>;

interface TextFieldProps {
  id: string;
  label: string;
  placeholder: string;
  type: "text" | "email";
  value: string;
  onChange: (value: string) => void;
  autoComplete: string;
  error?: string;
}

// =========================================================
// TEXT FIELD
// =========================================================

function TextField({
  id,
  label,
  placeholder,
  type,
  value,
  onChange,
  autoComplete,
  error,
}: TextFieldProps) {
  return (
    <div className="min-w-0 space-y-2">
      <label
        htmlFor={id}
        className="block font-sans text-[14px] font-medium text-[#263e31]"
      >
        {label}
      </label>

      <input
        id={id}
        type={type}
        value={value}
        onChange={(event) => onChange(event.target.value)}
        placeholder={placeholder}
        autoComplete={autoComplete}
        maxLength={type === "email" ? 255 : undefined}
        required
        aria-invalid={Boolean(error)}
        aria-describedby={error ? `${id}-error` : undefined}
        className={`h-[48px] w-full rounded-[12px] border bg-white px-4 font-sans text-[16px] font-normal text-[#292929] outline-none transition-all placeholder:text-[#99938c] focus:border-[#304633] focus:ring-2 focus:ring-[#304633]/10 ${
          error ? "border-red-500" : "border-[#e1ddd6]"
        }`}
      />

      {error && (
        <p
          id={`${id}-error`}
          role="alert"
          className="text-[13px] font-normal leading-5 text-red-600"
        >
          {error}
        </p>
      )}
    </div>
  );
}

// =========================================================
// ARROW ICON
// =========================================================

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

// =========================================================
// INITIAL FORM VALUES
// =========================================================

const initialValues: FormValues = {
  firstName: "",
  lastName: "",
  email: "",
  password: "",
  confirmPassword: "",
};

// =========================================================
// REGISTER FORM
// =========================================================

export default function RegisterForm() {
  const router = useRouter();

  // =======================================================
  // INVITATION CONTEXT — DOC-31
  // =======================================================

  const searchParams = useSearchParams();

  const fromInvitation =
    searchParams.get("from") === "invitation";

  // =======================================================
  // FORM STATES
  // =======================================================

  const [values, setValues] =
    useState<FormValues>(initialValues);

  const [errors, setErrors] =
    useState<FormErrors>({});

  const [formError, setFormError] = useState("");

  const [isSubmitting, setIsSubmitting] =
    useState(false);

  const [
    isRedirectingToVerification,
    setIsRedirectingToVerification,
  ] = useState(false);

  // Prevent duplicate submissions before React re-renders.

  const submissionLock = useRef(false);

  // =======================================================
  // UPDATE FORM FIELD
  // =======================================================

  function updateField(
    field: keyof FormValues,
    value: string,
  ) {
    setValues((previous) => ({
      ...previous,
      [field]: value,
    }));

    setErrors((previous) => ({
      ...previous,
      [field]: undefined,
    }));

    setFormError("");
  }

  // =======================================================
  // FORM VALIDATION
  // =======================================================

  function validate(): FormErrors {
    const nextErrors: FormErrors = {};

    const firstName = values.firstName.trim();
    const lastName = values.lastName.trim();
    const email = values.email.trim();

    const fullName = `${firstName} ${lastName}`.trim();

    if (!firstName) {
      nextErrors.firstName = "First name is required.";
    }

    if (!lastName) {
      nextErrors.lastName = "Last name is required.";
    }

    if (fullName.length > 150) {
      nextErrors.lastName =
        "Your full name must not exceed 150 characters.";
    }

    if (!email) {
      nextErrors.email = "Email address is required.";
    } else if (email.length > 255) {
      nextErrors.email =
        "Email must not exceed 255 characters.";
    } else if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)) {
      nextErrors.email =
        "Please enter a valid email address.";
    }

    if (
      values.password.length < 15 ||
      values.password.length > 128
    ) {
      nextErrors.password =
        "Password must contain between 15 and 128 characters.";
    }

    if (!values.confirmPassword) {
      nextErrors.confirmPassword =
        "Please confirm your password.";
    } else if (values.password !== values.confirmPassword) {
      nextErrors.confirmPassword =
        "Passwords do not match.";
    }

    return nextErrors;
  }

  // =======================================================
  // API ERROR HANDLING
  // =======================================================

  function handleApiError(error: unknown) {
    if (error instanceof ApiError) {
      // Registration rate limit.

      if (error.status === 429) {
        setFormError(
          "You've reached the registration limit. Please wait 15 minutes before trying again."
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
        // Existing account with verified email.

        case "EMAIL_ALREADY_REGISTERED":
          setErrors((previous) => ({
            ...previous,
            email:
              "An account with this email already exists. Please sign in.",
          }));

          return;

        case "INVALID_EMAIL":
          setErrors((previous) => ({
            ...previous,
            email: error.message,
          }));

          return;

        case "INVALID_PASSWORD":
          setErrors((previous) => ({
            ...previous,
            password: error.message,
          }));

          return;

        case "INVALID_FULL_NAME":
          setFormError(error.message);

          return;
      }

      // Standard FastAPI validation errors.

      const firstIssue = error.details?.[0];

      const field =
        firstIssue?.loc?.[firstIssue.loc.length - 1];

      if (field === "email") {
        setErrors((previous) => ({
          ...previous,
          email: error.message,
        }));

        return;
      }

      if (field === "password") {
        setErrors((previous) => ({
          ...previous,
          password: error.message,
        }));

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

  // =======================================================
  // HANDLE REGISTRATION SUBMISSION
  // =======================================================

  async function handleSubmit(
    event: FormEvent<HTMLFormElement>,
  ) {
    event.preventDefault();

    // Prevent duplicate submissions.

    if (submissionLock.current) {
      return;
    }

    // Validate form.

    const validationErrors = validate();

    setErrors(validationErrors);
    setFormError("");

    if (Object.keys(validationErrors).length > 0) {
      return;
    }

    submissionLock.current = true;

    const startTime = Date.now();

    setIsSubmitting(true);
    setIsRedirectingToVerification(false);

    let verificationParams: URLSearchParams | null = null;

    try {
      const fullName =
        `${values.firstName.trim()} ${values.lastName.trim()}`.trim();

      // Call the existing registration API.

      const result: RegisterUserResponse =
        await registerUser({
          full_name: fullName,
          email: values.email.trim(),
          password: values.password,
        });

      // Successful new registration.

      verificationParams = new URLSearchParams({
        email: result.email,
        sent: result.verification_email_sent ? "1" : "0",
      });

    } catch (error) {
      // Existing account with an unverified email.

      if (
        error instanceof ApiError &&
        error.code === "EMAIL_VERIFICATION_REQUIRED"
      ) {
        verificationParams = new URLSearchParams({
          email: values.email.trim(),
          reason: "existing",
        });

        setIsRedirectingToVerification(true);

      } else {
        // Verified duplicate account and other errors.

        handleApiError(error);
      }

    } finally {
      // Keep loader visible for at least 1.5 seconds.

      const elapsed = Date.now() - startTime;
      const remaining = Math.max(0, 1500 - elapsed);

      if (remaining > 0) {
        await new Promise<void>((resolve) =>
          window.setTimeout(resolve, remaining)
        );
      }

      setIsSubmitting(false);
      submissionLock.current = false;

      // ===================================================
      // PRESERVE INVITATION NAVIGATION — DOC-31
      // ===================================================

      if (verificationParams) {
        if (fromInvitation) {
          verificationParams.set("from", "invitation");
        }

        router.push(
          `/verify-email?${verificationParams.toString()}`,
        );
      }
    }
  }

  // =======================================================
  // MAIN RENDER
  // =======================================================

  return (
    <div className="mx-auto w-full max-w-none lg:max-w-[440px]">

      {/* Mobile logo */}

      <div className="mb-7 flex justify-center lg:hidden">
        <DocketLogo variant="dark" size="lg" />
      </div>

      {/* Heading */}

      <header className="mb-7 text-center lg:text-left">
        <h1 className="font-sans text-[28px] font-bold leading-[1.2] tracking-[-0.035em] text-[#263e31] sm:text-[32px]">
          Create your{" "}
          <span>
            account
          </span>
        </h1>

        <p className="mt-2 font-sans text-[16px] font-normal leading-[26px] text-[#827d73]">
          Start your{" "}
          <span className="font-medium text-[#304633]">
            Docket
          </span>{" "}
          journey.
        </p>

        <div className="mx-auto mt-4 h-[2px] w-12 rounded-full bg-[#c49a55] lg:mx-0" />
      </header>

      {/* Invitation message — DOC-31 */}

      {fromInvitation && (
        <p
          className="
            mb-5 rounded-xl
            border border-[#E6DDD1]
            bg-[#F7F0E6]
            px-4 py-3
            text-[16px] font-normal leading-[26px]
            text-[#304633]
          "
        >
          Use the email address that received your
          organization invitation.
        </p>
      )}

      {/* Registration form */}

      <form
        onSubmit={handleSubmit}
        noValidate
        className="flex flex-col gap-[19px]"
      >

        {/* General error */}

        {formError && (
          <div
            role="alert"
            className="rounded-lg border border-red-200 bg-red-50 px-4 py-3 text-[13px] font-normal leading-5 text-red-700"
          >
            {formError}
          </div>
        )}

        {/* First and last name */}

        <div className="grid grid-cols-1 gap-[19px] sm:grid-cols-2">
          <TextField
            id="firstName"
            label="First name"
            placeholder="Enter your first name"
            type="text"
            value={values.firstName}
            onChange={(value) =>
              updateField("firstName", value)
            }
            autoComplete="given-name"
            error={errors.firstName}
          />

          <TextField
            id="lastName"
            label="Last name"
            placeholder="Enter your last name"
            type="text"
            value={values.lastName}
            onChange={(value) =>
              updateField("lastName", value)
            }
            autoComplete="family-name"
            error={errors.lastName}
          />
        </div>

        {/* Email */}

        <TextField
          id="email"
          label="Email"
          placeholder="Enter your email"
          type="email"
          value={values.email}
          onChange={(value) =>
            updateField("email", value)
          }
          autoComplete="email"
          error={errors.email}
        />

        {/* Password */}

        <PasswordInput
          id="password"
          label="Password"
          placeholder="Create a password"
          value={values.password}
          onChange={(value) =>
            updateField("password", value)
          }
          error={errors.password}
        />

        {/* Confirm password */}

        <PasswordInput
          id="confirmPassword"
          label="Confirm password"
          placeholder="Confirm your password"
          value={values.confirmPassword}
          onChange={(value) =>
            updateField("confirmPassword", value)
          }
          error={errors.confirmPassword}
        />

        {/* Submit */}

        <button
          type="submit"
          disabled={isSubmitting}
          aria-busy={isSubmitting}
          className="mt-1 flex h-[48px] w-full items-center justify-center gap-2 rounded-[11px] bg-[#304633] px-6 font-sans text-[15px] font-medium text-white transition-all duration-200 hover:bg-[#24392a] active:scale-[0.99] focus-visible:outline-2 focus-visible:outline-offset-4 focus-visible:outline-[#304633] disabled:cursor-not-allowed disabled:opacity-90 sm:w-fit"
        >
          {isSubmitting ? (
            isRedirectingToVerification
              ? "Opening verification..."
              : "Creating account..."
          ) : (
            <>
              Create account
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
            <p className="flex items-center justify-center gap-1 font-sans text-[13px] font-normal leading-5 text-[#5f6b66]">
              {isRedirectingToVerification
                ? "Preparing your verification options..."
                : "Creating your Docket account"}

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

            <p className="text-center font-sans text-[13px] font-normal leading-5 text-[#5f6b66]">
              Please wait while we process your request.
            </p>
          </div>
        )}
      </form>

      {/* Sign in — preserve invitation navigation */}

      <p className="mt-7 text-center font-sans text-[16px] font-normal leading-[26px] text-[#827d73]">
        Already have an account?{" "}

        <Link
          href={
            fromInvitation
              ? "/login?from=invitation"
              : "/login"
          }
          className="text-[15px] font-medium text-[#304633] hover:text-[#c49a55]"
        >
          Sign in
        </Link>
      </p>
    </div>
  );
}