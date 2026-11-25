"use client";

import { useRef, useState, type FormEvent } from "react";

import { ApiError } from "@/lib/api/api-client";

import { createOrganization } from "../services/organization.service";

import type {
  CreateOrganizationResponse,
} from "../types/organization.types";

interface CreateOrganizationFormProps {
  onSuccess: (organization: CreateOrganizationResponse) => void;
}

export default function CreateOrganizationForm({
  onSuccess,
}: CreateOrganizationFormProps) {
  const [name, setName] = useState("");
  const [error, setError] = useState("");
  const [isSubmitting, setIsSubmitting] = useState(false);

  // Prevent duplicate requests, including rapid submissions.
  const submissionLock = useRef(false);

  const trimmedName = name.trim();

  // Array.from counts Unicode code points, matching
  // Python's string length behavior for this validation.
  const characterCount = Array.from(trimmedName).length;

  function handleNameChange(value: string) {
    setName(value);

    if (error) {
      setError("");
    }
  }

  async function handleSubmit(
    event: FormEvent<HTMLFormElement>,
  ) {
    event.preventDefault();

    if (submissionLock.current) return;

    setError("");

    // =====================================================
    // VALIDATION
    // =====================================================

    const organizationName = name.trim();
    const length = Array.from(organizationName).length;

    if (length === 0) {
      setError("Organization name is required.");
      return;
    }

    if (length > 150) {
      setError(
        "Organization name cannot exceed 150 characters.",
      );
      return;
    }

    // =====================================================
    // SUBMISSION
    // =====================================================

    submissionLock.current = true;
    setIsSubmitting(true);

    try {
      const organization = await createOrganization({
        name: organizationName,
      });

      // Pass the backend-generated organization information
      // to the parent onboarding component.
      onSuccess(organization);

    } catch (err) {
      if (err instanceof ApiError) {
        switch (err.status) {
          case 401:
            setError(
              "Your session has expired. Please sign in again.",
            );
            break;

          case 403:
            setError(
              "Your account is not permitted to create an organization. Please verify your email or contact support.",
            );
            break;

          case 409:
            if (
              err.code === "ORGANIZATION_SLUG_UNAVAILABLE"
            ) {
              setError(
                "We couldn't generate a unique workspace identifier. Please try a different organization name.",
              );
            } else {
              setError(
                err.message ||
                  "An organization conflict occurred. Please try again.",
              );
            }
            break;

          case 422:
            setError(
              err.message ||
                "Please check your organization name and try again.",
            );
            break;

          default:
            setError(
              err.message ||
                "Unable to create your organization. Please try again.",
            );
        }
      } else {
        setError(
          err instanceof Error
            ? err.message
            : "Unable to connect to the server. Please try again.",
        );
      }
    } finally {
      submissionLock.current = false;
      setIsSubmitting(false);
    }
  }

  return (
    <div className="w-full rounded-[28px] border border-[#eee9e2] bg-white/75 p-6 shadow-[0_12px_45px_rgba(42,54,43,0.07)] sm:p-10 lg:p-12">

      {/* Heading */}

      <div className="text-center">

        <h1 className="font-serif text-[30px] font-bold leading-tight tracking-[-0.035em] text-[#075037] sm:text-[38px] lg:text-[44px]">
          Create your{" "}
          <span className="text-[#dca343]">
            organization
          </span>
        </h1>

        <p className="mx-auto mt-3 max-w-[590px] font-sans text-[15px] leading-relaxed text-[#707780] sm:text-[17px]">
          Set up your workspace to start organizing and extracting
          value from your business documents.
        </p>

      </div>

      {/* Organization Form */}

      <form
        onSubmit={handleSubmit}
        className="mx-auto mt-10 flex w-full max-w-[650px] flex-col gap-5"
        noValidate
      >

        {/* Organization Name */}

        <div className="space-y-2">

          <label
            htmlFor="organization-name"
            className="block font-sans text-[15px] font-bold text-[#075037]"
          >
            Organization name{" "}
            <span className="text-red-500">*</span>
          </label>

          <div className="relative">

            {/* Building Icon */}

            <svg
              className="absolute left-5 top-1/2 -translate-y-1/2 text-[#315b4c]"
              width="23"
              height="23"
              viewBox="0 0 24 24"
              fill="none"
              stroke="currentColor"
              strokeWidth="1.8"
              strokeLinecap="round"
              strokeLinejoin="round"
              aria-hidden="true"
            >
              <rect x="3" y="3" width="18" height="18" rx="1" />
              <path d="M9 21V9h6v12" />
              <path d="M7 7h.01" />
              <path d="M17 7h.01" />
              <path d="M7 11h.01" />
              <path d="M17 11h.01" />
              <path d="M7 15h.01" />
              <path d="M17 15h.01" />
            </svg>

            <input
              id="organization-name"
              name="organizationName"
              type="text"
              value={name}
              onChange={(event) =>
                handleNameChange(event.target.value)
              }
              placeholder="Enter your organization name"
              autoComplete="organization"
              required
              disabled={isSubmitting}
              aria-invalid={Boolean(error)}
              aria-describedby="organization-name-hint organization-name-error"
              className={`h-[64px] w-full rounded-[13px] border bg-white pl-14 pr-5 font-sans text-[16px] text-[#292929] outline-none transition-all placeholder:text-[#929292] focus:border-[#075037] focus:ring-2 focus:ring-[#075037]/10 disabled:cursor-not-allowed disabled:opacity-70 ${
                error
                  ? "border-red-400"
                  : "border-[#e1ddd6]"
              }`}
            />

          </div>

          {/* Helper Text */}

          <div
            id="organization-name-hint"
            className="flex flex-wrap items-center gap-x-2 gap-y-1 text-[13px] text-[#747b82]"
          >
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
              <circle cx="12" cy="12" r="10" />
              <path d="M12 16v-4" />
              <path d="M12 8h.01" />
            </svg>

            <span>Required</span>
            <span>•</span>
            <span>1–150 characters</span>
            <span>•</span>
            <span>Supports any language</span>
          </div>

          {/* Character Counter */}

          <p
            className={`text-right text-xs ${
              characterCount > 150
                ? "text-red-600"
                : "text-[#99938c]"
            }`}
            aria-live="polite"
          >
            {characterCount}/150
          </p>

          {/* Validation / API Error */}

          {error && (
            <p
              id="organization-name-error"
              role="alert"
              className="rounded-lg border border-red-200 bg-red-50 px-4 py-3 text-sm leading-relaxed text-red-700"
            >
              {error}
            </p>
          )}

        </div>

        {/* Create Organization Button */}

        <button
          type="submit"
          disabled={isSubmitting}
          className="mt-2 flex h-[64px] w-full items-center justify-center gap-4 rounded-[13px] bg-[#075037] px-6 font-sans text-[16px] font-semibold text-white shadow-sm transition-all hover:bg-[#06422f] hover:shadow-md active:scale-[0.99] disabled:cursor-not-allowed disabled:opacity-70"
        >

          {isSubmitting ? (
            <>
              <span className="h-5 w-5 animate-spin rounded-full border-2 border-white/40 border-t-white" />

              Creating organization...
            </>
          ) : (
            <>
              Create organization

              <svg
                width="23"
                height="23"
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
            </>
          )}

        </button>

      </form>

    </div>
  );
}
