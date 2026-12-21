"use client";

import { useState } from "react";

import type {
  CreateOrganizationResponse,
} from "../types/organization.types";

interface OrganizationSuccessProps {
  organization: CreateOrganizationResponse;
  onContinue: () => void;
}

type CopyStatus = "idle" | "copied" | "error";

function SuccessIcon() {
  return (
    <div className="relative mx-auto flex h-20 w-20 items-center justify-center rounded-full bg-[#dff2e5]">
      <svg
        width="42"
        height="42"
        viewBox="0 0 24 24"
        fill="none"
        stroke="#087b45"
        strokeWidth="2.5"
        strokeLinecap="round"
        strokeLinejoin="round"
        aria-hidden="true"
      >
        <path d="m5 12 5 5L20 7" />
      </svg>

      <span className="absolute -right-3 -top-2 rotate-12 text-[26px] font-bold text-[#dca343]">
        &#10022;
      </span>
    </div>
  );
}

function BuildingIcon() {
  return (
    <svg
      width="24"
      height="24"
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
  );
}

function LinkIcon() {
  return (
    <svg
      width="24"
      height="24"
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="1.8"
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden="true"
    >
      <path d="M10 13a5 5 0 0 0 7.07 0l3-3A5 5 0 0 0 13 2.93l-1.72 1.72" />
      <path d="M14 11a5 5 0 0 0-7.07 0l-3 3A5 5 0 0 0 11 21.07l1.72-1.72" />
    </svg>
  );
}

function CopyIcon({ copied }: { copied: boolean }) {
  return copied ? (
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
      <path d="m5 12 4 4L19 6" />
    </svg>
  ) : (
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
      <rect x="8" y="8" width="13" height="13" rx="2" />
      <path d="M16 8V5a2 2 0 0 0-2-2H5a2 2 0 0 0-2 2v9a2 2 0 0 0 2 2h3" />
    </svg>
  );
}

function ArrowRightIcon() {
  return (
    <svg
      width="22"
      height="22"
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

export default function OrganizationSuccess({
  organization,
  onContinue,
}: OrganizationSuccessProps) {
  const [copyStatus, setCopyStatus] = useState<CopyStatus>("idle");

  async function handleCopy() {
    try {
      if (!navigator.clipboard?.writeText) {
        throw new Error("Clipboard access is unavailable.");
      }

      await navigator.clipboard.writeText(organization.slug);

      setCopyStatus("copied");
    } catch {
      setCopyStatus("error");
    }
  }

  return (
    <div className="w-full rounded-[28px] border border-[#eee9e2] bg-white/75 p-6 shadow-[0_12px_45px_rgba(42,54,43,0.07)] sm:p-10 lg:p-12">

      {/* Success Heading */}

      <div className="text-center">

        <SuccessIcon />

        <h1 className="mt-5 font-sans text-[28px] font-bold leading-[1.2] tracking-[-0.035em] text-[#075037] sm:text-[32px]">
          You&apos;re all{" "}
          <span className="text-inherit">
            set!
          </span>
        </h1>

        <p className="mt-3 font-sans text-[16px] font-normal leading-[26px] text-[#707780]">
          Your organization has been created successfully.
        </p>

      </div>

      {/* Organization Information */}

      <div className="mx-auto mt-8 flex w-full max-w-[650px] flex-col gap-6">

        {/* Organization Name */}

        <div className="flex items-center gap-4">

          <div className="flex h-[58px] w-[58px] shrink-0 items-center justify-center rounded-[13px] bg-[#fff1df] text-[#075037]">
            <BuildingIcon />
          </div>

          <div className="min-w-0 flex-1">

            <p className="font-sans text-[14px] font-medium leading-5 text-[#075037]">
              Organization name
            </p>

            <p
              className="mt-1 break-words font-sans text-[16px] font-normal leading-[26px] text-[#626a73]"
              dir="auto"
            >
              {organization.name}
            </p>

          </div>

        </div>

        {/* Workspace Identifier */}

        <div className="flex items-start gap-4">

          <div className="flex h-[58px] w-[58px] shrink-0 items-center justify-center rounded-[13px] bg-[#fff1df] text-[#075037]">
            <LinkIcon />
          </div>

          <div className="min-w-0 flex-1">

            <div className="flex flex-wrap items-center gap-2">

              <p className="font-sans text-[14px] font-medium leading-5 text-[#075037]">
                Workspace identifier (slug)
              </p>

              <span title="This unique identifier was generated by Docket.">
                <svg
                  width="17"
                  height="17"
                  viewBox="0 0 24 24"
                  fill="none"
                  stroke="#899098"
                  strokeWidth="2"
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  aria-label="Information"
                >
                  <circle cx="12" cy="12" r="10" />
                  <path d="M12 16v-4" />
                  <path d="M12 8h.01" />
                </svg>
              </span>

            </div>

            <div className="mt-2 flex min-h-[56px] items-center gap-2 rounded-[12px] bg-[#f2f0ed] p-2">

              <code className="min-w-0 flex-1 break-all px-2 font-mono text-[14px] font-normal text-[#292929]">
                {organization.slug}
              </code>

              <button
                type="button"
                onClick={handleCopy}
                className="flex shrink-0 items-center justify-center gap-2 rounded-[9px] border border-[#d8d4ce] bg-white px-3 py-2 font-sans text-[15px] font-medium text-[#075037] transition-colors hover:bg-[#eaf2eb] focus:outline-none focus:ring-2 focus:ring-[#075037]/20"
                aria-label="Copy workspace identifier"
              >
                <CopyIcon copied={copyStatus === "copied"} />

                {copyStatus === "copied"
                  ? "Copied!"
                  : "Copy"}
              </button>

            </div>

            {/* Copy Feedback */}

            <p
              role="status"
              aria-live="polite"
              className={`mt-2 font-sans text-[13px] font-normal leading-5 ${
                copyStatus === "error"
                  ? "text-red-600"
                  : "text-[#087b45]"
              }`}
            >
              {copyStatus === "copied" &&
                "Workspace identifier copied successfully."}

              {copyStatus === "error" &&
                "Unable to copy. Please check your browser permissions."}
            </p>

          </div>

        </div>

      </div>

      {/* Divider */}

      <div className="mx-auto my-7 h-px w-full max-w-[760px] bg-[#e9e4dc]" />

      {/* Continue Button */}

      <div className="mx-auto w-full max-w-[760px]">

        <button
          type="button"
          onClick={onContinue}
          className="flex h-[64px] w-full items-center justify-center gap-4 rounded-[13px] bg-[#075037] px-6 font-sans text-[15px] font-medium text-white shadow-sm transition-all hover:bg-[#06422f] hover:shadow-md active:scale-[0.99]"
        >
          Continue to Docket
          <ArrowRightIcon />
        </button>

      </div>

    </div>
  );
}
