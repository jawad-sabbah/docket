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
        border border-[#eee4d8]
        bg-white shadow-sm
      "
    >
      {/* ================================================
          MEMBERS HEADER
      ================================================ */}

      <header className="border-b border-[#eee4d8] p-6">
        <h2
          id="organization-members-heading"
          className="
            font-serif text-2xl
            font-bold text-[#173e30]
          "
        >
          Organization members
        </h2>

        <p className="mt-2 text-sm text-[#827d73]">
          View the employees and roles in your workspace.
        </p>
      </header>

      {/* ================================================
          LOADING STATE
      ================================================ */}

      {isLoading ? (
        <div
          role="status"
          className="
            flex min-h-48 flex-col
            items-center justify-center gap-3 p-6
          "
        >
          <span
            aria-hidden="true"
            className="
              h-8 w-8 animate-spin rounded-full
              border-[3px] border-[#eee4d8]
              border-t-[#075037]
              motion-reduce:animate-none
            "
          />

          <p className="text-sm text-[#827d73]">
            Loading organization members...
          </p>
        </div>

      ) : error ? (

        /* ==============================================
           ERROR STATE
        ============================================== */

        <div className="p-6">
          <div
            role="alert"
            className="
              rounded-xl border border-red-200
              bg-red-50 p-4
              text-sm text-red-700
            "
          >
            {error}
          </div>

          <button
            type="button"
            disabled={isMutating}
            onClick={onRetry}
            className="
              mt-4 rounded-lg bg-[#075037]
              px-4 py-2 text-sm font-medium
              text-white hover:bg-[#173e30]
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

        <div className="px-6 py-12 text-center">
          <h3 className="font-semibold text-[#173e30]">
            No organization members
          </h3>

          <p className="mt-2 text-sm text-[#827d73]">
            Organization members will appear here.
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
              border-b border-[#eee4d8]
              bg-[#fcf7f0] px-6 py-3
              text-xs font-semibold
              uppercase tracking-wide
              text-[#827d73]
              lg:grid
              lg:grid-cols-[minmax(0,2fr)_minmax(0,1.4fr)_minmax(0,0.8fr)_minmax(0,1fr)_auto]
            "
          >
            <span>Member</span>
            <span>Role</span>
            <span>Status</span>
            <span>Joined</span>
            <span>Actions</span>
          </div>

          {/* ============================================
              MEMBERS LIST
          ============================================ */}

          <ul className="divide-y divide-[#eee4d8]">
            {members.map((member) => {
              const isCurrentUser =
                member.user_id === currentUserId;

              return (
                <li
                  key={member.membership_id}
                  className="
                    grid gap-4 p-6
                    sm:grid-cols-2
                    lg:grid-cols-[minmax(0,2fr)_minmax(0,1.4fr)_minmax(0,0.8fr)_minmax(0,1fr)_auto]
                    lg:items-center
                    transition-colors hover:bg-[#fcf7f0]
                  "
                >
                  {/* ================================
                      MEMBER IDENTITY
                  ================================ */}

                  <div
                    className="
                      flex min-w-0 items-center gap-3
                      sm:col-span-2 lg:col-span-1
                    "
                  >
                    <div
                      aria-hidden="true"
                      className="
                        flex h-11 w-11 shrink-0
                        items-center justify-center
                        rounded-full bg-[#e8f3ec]
                        text-sm font-semibold
                        text-[#075037]
                      "
                    >
                      {getMemberInitials(member)}
                    </div>

                    <div className="min-w-0">
                      <div className="flex flex-wrap items-center gap-2">
                        <p
                          className="
                            break-words text-sm
                            font-semibold text-[#173e30]
                          "
                        >
                          {getMemberName(member)}
                        </p>

                        {isCurrentUser && (
                          <span
                            className="
                              rounded-full
                              bg-[#f5eee3]
                              px-2 py-0.5
                              text-[11px] font-medium
                              text-[#827d73]
                            "
                          >
                            You
                          </span>
                        )}
                      </div>

                      <p
                        className="
                          mt-1 break-all
                          text-xs text-[#827d73]
                        "
                      >
                        {member.email}
                      </p>
                    </div>
                  </div>

                  {/* ================================
                      MEMBER ROLE
                  ================================ */}

                  <div>
                    <p className="mb-1 text-xs text-[#827d73] lg:sr-only">
                      Role
                    </p>

                    <p className="text-sm text-[#173e30]">
                      {MEMBERSHIP_ROLE_LABELS[member.role]
                        ?? "Unknown role"}
                    </p>
                  </div>

                  {/* ================================
                      MEMBERSHIP STATUS
                  ================================ */}

                  <div>
                    <p className="mb-1 text-xs text-[#827d73] lg:sr-only">
                      Status
                    </p>

                    <MembershipStatusBadge
                      status={member.status}
                    />
                  </div>

                  {/* ================================
                      MEMBERSHIP JOINED DATE
                  ================================ */}

                  <div>
                    <p className="mb-1 text-xs text-[#827d73] lg:sr-only">
                      Joined
                    </p>

                    <p className="text-sm text-[#827d73]">
                      {formatJoinedDate(member.joined_at)}
                    </p>
                  </div>

                  {/* ================================
                      MEMBER DETAILS ACTION
                  ================================ */}

                  <div>
                    <button
                      type="button"
                      disabled={isMutating}
                      aria-label={`View details for ${getMemberName(member)}`}
                      onClick={() =>
                        onSelectMember(
                          member.membership_id,
                        )
                      }
                      className="
                        w-full rounded-lg
                        border border-[#ded8ce]
                        px-4 py-2
                        text-sm font-medium
                        text-[#075037]
                        transition-colors
                        hover:bg-[#e8f3ec]
                        disabled:cursor-not-allowed
                        disabled:opacity-50
                        sm:w-auto
                      "
                    >
                      View details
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
              border-t border-[#eee4d8]
              px-6 py-4
              sm:flex-row sm:items-center
              sm:justify-between
            "
          >
            <p
              aria-live="polite"
              className="text-sm text-[#827d73]"
            >
              Showing {firstItem}–{lastItem} of{" "}
              {totalItems} members
            </p>

            <nav
              aria-label="Organization members pagination"
              className="
                flex flex-wrap items-center gap-3
              "
            >
              <button
                type="button"
                disabled={!hasPreviousPage || isMutating}
                onClick={onPreviousPage}
                className="
                  rounded-lg border border-[#eee4d8]
                  px-3 py-2 text-sm text-[#173e30]
                  hover:bg-[#fcf7f0]
                  disabled:cursor-not-allowed
                  disabled:opacity-40
                "
              >
                Previous
              </button>

              <span className="text-xs text-[#827d73]">
                Page {page} of {totalPages}
              </span>

              <button
                type="button"
                disabled={!hasNextPage || isMutating}
                onClick={onNextPage}
                className="
                  rounded-lg border border-[#eee4d8]
                  px-3 py-2 text-sm text-[#173e30]
                  hover:bg-[#fcf7f0]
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