"use client";

import Link from "next/link";

import {
  INVITATION_ROLE_LABELS,
  type InvitationDetails,
} from "../types/invitation.types";

interface InvitationSuccessProps {
  invitation: InvitationDetails;
}

export default function InvitationSuccess({
  invitation,
}: InvitationSuccessProps) {
  return (
    <section
        className="
          w-full max-w-[660px]
          rounded-[24px]
          bg-[#FFFAF5]
          px-6 py-7
          text-center
          shadow-[0_12px_45px_rgba(65,54,35,0.07)]
          sm:px-12 sm:py-8
          lg:px-16
        "
      >
      {/* Success illustration */}

      <svg
        viewBox="0 0 200 90"
        className="mx-auto h-[76px]"
        fill="none"
        aria-hidden="true"
      >
        <circle
          cx="100"
          cy="45"
          r="44"
          fill="#E4EDDF"
        />

        <path
          d="M80 44L95 58L121 32"
          stroke="#00432B"
          strokeWidth="10"
          strokeLinecap="square"
          strokeLinejoin="round"
        />

        <path
          d="M166 28L171 12
             M177 40L195 28
             M179 57L196 58"
          stroke="#DF9509"
          strokeWidth="7"
          strokeLinecap="round"
        />
      </svg>

      {/* Title */}

      <h1
        className="
          mt-5 font-serif
          text-[32px] font-bold
          leading-tight tracking-tight
          text-[#003F27]
          sm:text-[38px]
        "
      >
        Invitation{" "}
        <span className="text-[#E29A12]">
          Accepted!
        </span>
      </h1>

      {/* Description */}

      <p
        className="
          mt-3 break-words
          text-[17px] text-[#252525]
          sm:text-[18px]
        "
      >
        You’ve successfully joined{" "}
        {invitation.organizationName}.
      </p>

      {/* Organization information */}

      <div
        className="
          mt-5 space-y-5
          rounded-2xl bg-[#F7F0E6]
          p-6 text-left
          sm:p-8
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
              text-xl font-bold
              text-[#003F27]
              sm:text-2xl
            "
          >
            {invitation.organizationName}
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
              rounded-xl bg-[#B9DFE8]
              px-5 py-1.5
              text-base font-bold
              text-[#003F27]
              sm:text-lg
            "
          >
            {INVITATION_ROLE_LABELS[invitation.role]}
          </span>
        </div>
      </div>

      {/* Workspace navigation */}

      <Link
        href="/dashboard"
        className="
          mt-5 flex min-h-[52px]
          w-full items-center
          justify-center gap-4
          rounded-xl bg-[#003F27]
          px-5 py-4
          text-lg font-bold text-white
          transition-colors
          hover:bg-[#075B39]
          sm:text-xl
        "
      >
        Go to Workspace

        <svg
          width="24"
          height="24"
          viewBox="0 0 24 24"
          fill="none"
          stroke="currentColor"
          strokeWidth="2"
          strokeLinecap="round"
          strokeLinejoin="round"
          aria-hidden="true"
        >
          <path d="M5 12H19" />
          <path d="M12 5L19 12L12 19" />
        </svg>
      </Link>
    </section>
  );
}