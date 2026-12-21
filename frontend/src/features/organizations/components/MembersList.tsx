
"use client";

import {
  MEMBERSHIP_ROLE_LABELS,
  type OrganizationMemberResponse,
} from "../types/membership.types";

import MembershipStatusBadge from "./MembershipStatusBadge";

// =========================================================
// COMPONENT PROPS
// =========================================================

interface MembersListProps {
  members: OrganizationMemberResponse[];
  currentUserId: string;

  page: number;
  pageSize: number;
  totalPages: number;
  totalItems: number;

  hasNextPage: boolean;
  hasPreviousPage: boolean;

  isLoading: boolean;
  isMutating: boolean;
  error: string | null;

  onSelectMember: (membershipId: string) => void;
  onNextPage: () => void;
  onPreviousPage: () => void;
  onRetry: () => void;
}

// =========================================================
// FORMAT MEMBERSHIP DATE
// =========================================================

function formatJoinedDate(value: string): string {
  const date = new Date(value);

  if (Number.isNaN(date.getTime())) {
    return "Unavailable";
  }

  return new Intl.DateTimeFormat("en-GB", {
    day: "numeric",
    month: "short",
    year: "numeric",
    timeZone: "UTC",
  }).format(date);
}

// =========================================================
// MEMBER DISPLAY NAME
// =========================================================

function getMemberName(
  member: OrganizationMemberResponse,
): string {
  return member.full_name?.trim() || member.email;
}

// =========================================================
// MEMBER INITIALS
// =========================================================

function getMemberInitials(
  member: OrganizationMemberResponse,
): string {
  const name = member.full_name?.trim();

  if (!name) {
    return member.email.slice(0, 2).toUpperCase();
  }

  return name
    .split(/\s+/)
    .slice(0, 2)
    .map((part) => part.charAt(0))
    .join("")
    .toUpperCase();
}

// =========================================================
// MEMBER ROLE BADGE
// =========================================================

function MemberRoleBadge({
  role,
}: {
  role: OrganizationMemberResponse["role"];
}) {
  const roleStyles = {
    owner: "bg-[#f5eee3] text-[#84652f] border-[#e8d9b9]",
    administrator: "bg-[#e8eee4] text-[#075037] border-[#d4dfd1]",
    editor: "bg-[#edf1f7] text-[#425d80] border-[#dbe3ef]",
    contributor: "bg-[#f4eee9] text-[#87634b] border-[#e9ddd2]",
    viewer: "bg-[#f3f3f0] text-[#77776c] border-[#e4e4dc]",
  };

  return (
    <span
      className={`
        inline-flex items-center
        whitespace-nowrap rounded-full
        border px-3 py-1.5
        font-sans text-[14px] font-medium tabular-nums
        ${roleStyles[role]}
      `}
    >
      {MEMBERSHIP_ROLE_LABELS[role] ?? "Unknown role"}
    </span>
  );
}

// =========================================================
// MEMBERS LIST
// =========================================================

export default function MembersList({
  members,
  currentUserId,
  page,
  pageSize,
  totalPages,
  totalItems,
  hasNextPage,
  hasPreviousPage,
  isLoading,
  isMutating,
  error,
  onSelectMember,
  onNextPage,
  onPreviousPage,
  onRetry,
}: MembersListProps) {

  // =======================================================
  // PAGINATION RANGE
  // =======================================================

  const firstItem =
    totalItems === 0
      ? 0
      : (page - 1) * pageSize + 1;

  const lastItem = Math.min(
    page * pageSize,
    totalItems,
  );

  // =======================================================
  // MAIN RENDER
  // =======================================================

  return (
    <section
      aria-labelledby="organization-members-heading"
      aria-busy={isLoading}
      className="
        overflow-hidden rounded-2xl
        border border-[#e8e1d6]
        bg-white shadow-sm
        transition-shadow duration-200
      "
    >

      {/* ================================================
          MEMBERS HEADER
      ================================================ */}

      <header
        className="
          flex flex-wrap items-center
          justify-between gap-4
          border-b border-[#eee8de]
          px-5 py-5 sm:px-7 sm:py-6
        "
      >

        <div className="flex min-w-0 items-center gap-3">

          <div
            className="
              flex h-12 w-12 shrink-0
              items-center justify-center
              rounded-xl bg-[#e8eee4]
              text-[#075037]
            "
          >
            <svg
              width="22"
              height="22"
              viewBox="0 0 24 24"
              fill="none"
              stroke="currentColor"
              strokeWidth="1.7"
              strokeLinecap="round"
              strokeLinejoin="round"
              aria-hidden="true"
            >
              <path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2" />
              <circle cx="9" cy="7" r="4" />
              <path d="M19 8v6" />
              <path d="M22 11h-6" />
            </svg>
          </div>

          <div className="min-w-0">

            <h2
              id="organization-members-heading"
              className="
                font-sans text-[22px] font-semibold leading-[1.3] tracking-tight text-[#173e30]
              "
            >
              Your team
            </h2>

            <p className="
              mt-1 font-sans text-[16px] font-normal leading-[26px] text-[#827d73]
            ">
              Manage the people who belong to your workspace.
            </p>

          </div>
        </div>

        {/* MEMBER COUNT */}

        <span
          className="
            inline-flex shrink-0
            items-center gap-2
            rounded-full bg-[#e8eee4]
            px-3 py-2
            font-sans text-[14px] font-medium tabular-nums
            text-[#075037]
          "
        >
          <span className="
            h-2 w-2 rounded-full bg-[#075037]
          " />

          {totalItems}{" "}
          {totalItems === 1 ? "member" : "members"}
        </span>

      </header>

      {/* ================================================
          LOADING STATE
      ================================================ */}

      {isLoading ? (

        <div
          role="status"
          className="
            flex min-h-56 flex-col
            items-center justify-center
            gap-4 p-6
          "
        >
          <span
            aria-hidden="true"
            className="
              h-9 w-9 animate-spin
              rounded-full border-[3px]
              border-[#e8eee4]
              border-t-[#075037]
              motion-reduce:animate-none
            "
          />

          <div className="text-center">
            <p className="
              font-sans text-[14px] font-medium text-[#173e30]
            ">
              Loading your team
            </p>

            <p className="
              mt-1 font-sans text-[13px] font-normal leading-5 text-[#5f6b66]
            ">
              Retrieving organization members...
            </p>
          </div>
        </div>

      ) : error ? (

        /* ==============================================
           ERROR STATE
        ============================================== */

        <div className="p-6 sm:p-8">

          <div
            role="alert"
            className="
              flex items-start gap-3
              rounded-xl border border-red-200
              bg-red-50 p-4
            "
          >
            <svg
              className="mt-0.5 shrink-0 text-red-700"
              width="20"
              height="20"
              viewBox="0 0 24 24"
              fill="none"
              stroke="currentColor"
              strokeWidth="1.8"
              strokeLinecap="round"
              strokeLinejoin="round"
              aria-hidden="true"
            >
              <circle cx="12" cy="12" r="10" />
              <path d="M12 8v4" />
              <path d="M12 16h.01" />
            </svg>

            <div className="min-w-0">
              <p className="
                font-sans text-[14px] font-medium text-red-800
              ">
                Unable to load organization members
              </p>

              <p className="
                mt-1 font-sans text-[13px] font-normal leading-5 text-red-700
              ">
                {error}
              </p>
            </div>
          </div>

          <button
            type="button"
            disabled={isMutating}
            onClick={onRetry}
            className="
              mt-4 inline-flex items-center
              justify-center gap-2
              rounded-xl bg-[#075037]
              px-5 py-2.5
              font-sans text-[15px] font-medium text-white
              transition-colors
              hover:bg-[#173e30]
              disabled:cursor-not-allowed
              disabled:opacity-50
            "
          >
            Try again
          </button>

        </div>

      ) : members.length === 0 ? (

        /* ==============================================
           EMPTY STATE
        ============================================== */

        <div className="
          flex min-h-64 flex-col
          items-center justify-center
          px-6 py-12 text-center
        ">

          <div className="
            flex h-16 w-16 items-center
            justify-center rounded-2xl
            bg-[#e8eee4] text-[#075037]
          ">
            <svg
              width="30"
              height="30"
              viewBox="0 0 24 24"
              fill="none"
              stroke="currentColor"
              strokeWidth="1.5"
              strokeLinecap="round"
              strokeLinejoin="round"
              aria-hidden="true"
            >
              <path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2" />
              <circle cx="9" cy="7" r="4" />
              <path d="M19 8v6" />
              <path d="M22 11h-6" />
            </svg>
          </div>

          <h3 className="
            mt-5 font-sans text-[22px] font-semibold leading-[1.3] text-[#173e30]
          ">
            Your team starts here
          </h3>

          <p className="
            mt-2 max-w-sm font-sans text-[16px] font-normal leading-[26px] text-[#827d73]
          ">
            There are currently no organization members
            to display.
          </p>

        </div>

      ) : (

        <>

          {/* ============================================
              DESKTOP COLUMN HEADINGS
          ============================================ */}

          <div
            aria-hidden="true"
            className="
              hidden items-center gap-4
              border-b border-[#eee8de]
              bg-[#faf8f3] px-6 py-3.5
              font-sans text-[14px] font-medium normal-case
              text-[#827d73]
              lg:grid
              lg:grid-cols-[minmax(0,2fr)_minmax(0,1.4fr)_minmax(0,0.8fr)_minmax(0,1fr)_auto]
            "
          >
            <span>Member</span>
            <span>Organization role</span>
            <span>Status</span>
            <span>Joined</span>
            <span className="text-right">Actions</span>
          </div>

          {/* ============================================
              MEMBERS
          ============================================ */}

          <ul className="divide-y divide-[#eee8de]">

            {members.map((member) => {

              const isCurrentUser =
                member.user_id === currentUserId;

              return (
                <li
                  key={member.membership_id}
                  className="
                    grid gap-4 p-5
                    transition-colors duration-200
                    hover:bg-[#faf9f5]
                    sm:grid-cols-2 sm:p-6
                    lg:grid-cols-[minmax(0,2fr)_minmax(0,1.4fr)_minmax(0,0.8fr)_minmax(0,1fr)_auto]
                    lg:items-center
                  "
                >

                  {/* ==================================
                      MEMBER IDENTITY
                  ================================== */}

                  <div
                    className="
                      flex min-w-0 items-center gap-4
                      sm:col-span-2 lg:col-span-1
                    "
                  >

                    {/* AVATAR */}

                    <div
                      aria-hidden="true"
                      className="
                        flex h-12 w-12 shrink-0
                        items-center justify-center
                        rounded-2xl bg-[#e8eee4]
                        text-sm font-bold
                        text-[#075037]
                        ring-2 ring-white
                        shadow-sm
                      "
                    >
                      {getMemberInitials(member)}
                    </div>

                    {/* MEMBER NAME AND EMAIL */}

                    <div className="min-w-0">

                      <div className="
                        flex flex-wrap
                        items-center gap-2
                      ">
                        <p className="
                          break-words font-sans text-[15px] font-normal text-[#173e30]
                        ">
                          {getMemberName(member)}
                        </p>

                        {isCurrentUser && (
                          <span className="
                            rounded-full
                            bg-[#f5eee3]
                            px-2.5 py-1
                            font-sans text-[14px] font-medium text-[#72552c]
                          ">
                            You
                          </span>
                        )}

                      </div>

                      <p className="
                        mt-1 break-all font-sans text-[15px] font-normal text-[#827d73]
                      ">
                        {member.email}
                      </p>

                    </div>
                  </div>

                  {/* ==================================
                      ORGANIZATION ROLE
                  ================================== */}

                  <div className="min-w-0">

                    <p className="
                      mb-2 font-sans text-[14px] font-medium text-[#5f6b66]
                      lg:sr-only
                    ">
                      Organization role
                    </p>

                    <MemberRoleBadge
                      role={member.role}
                    />

                  </div>

                  {/* ==================================
                      MEMBERSHIP STATUS
                  ================================== */}

                  <div>

                    <p className="
                      mb-2 font-sans text-[14px] font-medium text-[#5f6b66]
                      lg:sr-only
                    ">
                      Membership status
                    </p>

                    <MembershipStatusBadge
                      status={member.status}
                    />

                  </div>

                  {/* ==================================
                      JOINED DATE
                  ================================== */}

                  <div>

                    <p className="
                      mb-2 font-sans text-[14px] font-medium text-[#5f6b66]
                      lg:sr-only
                    ">
                      Joined
                    </p>

                    <p className="
                      font-sans text-[15px] font-normal tabular-nums text-[#52644b]
                    ">
                      {formatJoinedDate(member.joined_at)}
                    </p>

                  </div>

                  {/* ==================================
                      MEMBER ACTION
                  ================================== */}

                  <div className="
                    sm:col-span-2
                    lg:col-span-1
                  ">

                    <button
                      type="button"
                      disabled={isMutating}
                      aria-label={
                        `View profile for ${getMemberName(member)}`
                      }
                      onClick={() =>
                        onSelectMember(
                          member.membership_id,
                        )
                      }
                      className="
                        inline-flex w-full
                        items-center justify-center
                        gap-2 rounded-xl
                        border border-[#d9e2d5]
                        bg-white px-4 py-2.5
                        font-sans text-[15px] font-medium text-[#075037]
                        transition-all duration-200
                        hover:border-[#075037]
                        hover:bg-[#e8eee4]
                        focus-visible:outline-2
                        focus-visible:outline-offset-2
                        focus-visible:outline-[#075037]
                        disabled:cursor-not-allowed
                        disabled:opacity-50
                        sm:w-auto
                      "
                    >
                      View profile

                      <svg
                        width="15"
                        height="15"
                        viewBox="0 0 24 24"
                        fill="none"
                        stroke="currentColor"
                        strokeWidth="1.8"
                        strokeLinecap="round"
                        strokeLinejoin="round"
                        aria-hidden="true"
                      >
                        <path d="M7 17 17 7" />
                        <path d="M7 7h10v10" />
                      </svg>

                    </button>

                  </div>

                </li>
              );
            })}

          </ul>

          {/* ============================================
              PAGINATION
          ============================================ */}

          <footer
            className="
              flex flex-col gap-4
              border-t border-[#eee8de]
              bg-[#fffefd]
              px-5 py-4
              sm:flex-row sm:items-center
              sm:justify-between
              sm:px-7
            "
          >

            {/* RESULTS INFORMATION */}

            <p
              aria-live="polite"
              className="
                font-sans text-[13px] font-normal tabular-nums text-[#5f6b66]
              "
            >
              Showing{" "}
              <span className="text-[#173e30]">
                {firstItem}–{lastItem}
              </span>{" "}
              of{" "}
              <span className="text-[#173e30]">
                {totalItems}
              </span>{" "}
              {totalItems === 1 ? "member" : "members"}
            </p>

            {/* PAGINATION CONTROLS */}

            <nav
              aria-label="Organization members pagination"
              className="
                flex flex-wrap
                items-center gap-2
              "
            >

              <button
                type="button"
                disabled={
                  !hasPreviousPage || isMutating
                }
                onClick={onPreviousPage}
                className="
                  rounded-xl border
                  border-[#e5e0d5]
                  bg-white px-4 py-2.5
                  font-sans text-[15px] font-medium text-[#52644b]
                  transition-colors
                  hover:bg-[#f8f6f1]
                  disabled:cursor-not-allowed
                  disabled:opacity-40
                "
              >
                Previous
              </button>

              <span className="
                min-w-20 text-center
                font-sans text-[13px] font-normal tabular-nums text-[#5f6b66]
              ">
                Page {page} of {totalPages}
              </span>

              <button
                type="button"
                disabled={
                  !hasNextPage || isMutating
                }
                onClick={onNextPage}
                className="
                  rounded-xl border
                  border-[#e5e0d5]
                  bg-white px-4 py-2.5
                  font-sans text-[15px] font-medium text-[#52644b]
                  transition-colors
                  hover:bg-[#f8f6f1]
                  disabled:cursor-not-allowed
                  disabled:opacity-40
                "
              >
                Next
              </button>

            </nav>

          </footer>

        </>
      )}

    </section>
  );
}
