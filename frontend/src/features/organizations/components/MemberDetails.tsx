"use client";

import {
  MEMBERSHIP_ROLE_LABELS,
  type OrganizationMemberResponse,
} from "../types/membership.types";

import {
  canViewOrganizationMembers,
  canChangeMemberRole,
  canRemoveMember,
} from "../utils/membershipPermissions";

import MembershipStatusBadge from "./MembershipStatusBadge";

// =========================================================
// COMPONENT PROPS
// =========================================================

interface MemberDetailsProps {
  member: OrganizationMemberResponse | null;

  currentMember: OrganizationMemberResponse | null;

  activeOwnerCount: number | null;

  isLoading: boolean;
  isMutating: boolean;

  error: string | null;

  onClose: () => void;
  onRetry: () => void;

  onRequestRoleChange: (
    member: OrganizationMemberResponse,
  ) => void;

  onRequestRemove: (
    member: OrganizationMemberResponse,
  ) => void;
}

// =========================================================
// FORMAT JOINED DATE
// =========================================================

function formatJoinedDate(value: string): string {
  const date = new Date(value);

  if (Number.isNaN(date.getTime())) {
    return "Unavailable";
  }

  return new Intl.DateTimeFormat("en-GB", {
    day: "numeric",
    month: "long",
    year: "numeric",
    timeZone: "UTC",
  }).format(date);
}

// =========================================================
// MEMBER DETAILS
// =========================================================

export default function MemberDetails({
  member,
  currentMember,
  activeOwnerCount,
  isLoading,
  isMutating,
  error,
  onClose,
  onRetry,
  onRequestRoleChange,
  onRequestRemove,
}: MemberDetailsProps) {
  // =======================================================
  // VIEW PERMISSION
  // =======================================================

  const canView =
    currentMember !== null &&
    currentMember.status === "active" &&
    canViewOrganizationMembers(currentMember.role);

  // =======================================================
  // MEMBER ROLE MODIFICATION PERMISSION
  // =======================================================

  const canChangeRole =
    currentMember !== null &&
    member !== null &&
    canChangeMemberRole(
      currentMember,
      member,
      activeOwnerCount,
    );

  // =======================================================
  // MEMBER REMOVAL PERMISSION
  // =======================================================

  const canRemove =
    currentMember !== null &&
    member !== null &&
    canRemoveMember(
      currentMember,
      member,
      activeOwnerCount,
    );

  // =======================================================
  // CURRENT USER IDENTIFICATION
  // =======================================================

  const isCurrentUser =
    currentMember !== null &&
    member !== null &&
    currentMember.user_id === member.user_id;

  // =======================================================
  // LAST ACTIVE OWNER PROTECTION
  // =======================================================

  const isLastActiveOwner =
    member?.role === "owner" &&
    member.status === "active" &&
    activeOwnerCount === 1;

  // =======================================================
  // OWNER COUNT UNAVAILABLE
  // =======================================================

  const isOwnerCountUnavailable =
    member?.role === "owner" &&
    member.status === "active" &&
    activeOwnerCount === null;

  // =======================================================
  // MAIN RENDER
  // =======================================================

  return (
    <section
      aria-labelledby="member-details-heading"
      aria-busy={isLoading}
      className="
        overflow-hidden rounded-2xl
        border border-[#eee4d8]
        bg-white shadow-sm
      "
    >
      {/* ================================================
          HEADER
      ================================================ */}

      <header
        className="
          flex flex-wrap items-center
          justify-between gap-4
          border-b border-[#eee4d8] p-6
        "
      >
        <h2
          id="member-details-heading"
          className="
            font-serif text-2xl font-bold
            text-[#173e30]
          "
        >
          Member details
        </h2>

        <button
          type="button"
          onClick={onClose}
          disabled={isMutating}
          className="
            rounded-lg border border-[#eee4d8]
            px-4 py-2 text-sm font-medium
            text-[#173e30]
            hover:bg-[#fcf7f0]
            disabled:opacity-50
          "
        >
          Close
        </button>
      </header>

      {/* ================================================
          LOADING STATE
      ================================================ */}

      {isLoading ? (

        <div
          role="status"
          className="
            flex min-h-40 flex-col
            items-center justify-center
            gap-3 p-6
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
            Loading member details...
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
            onClick={onRetry}
            disabled={isMutating}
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

      ) : !canView ? (

        /* ==============================================
           UNAUTHORIZED STATE
        ============================================== */

        <div className="p-6">
          <p
            role="alert"
            className="
              rounded-xl bg-red-50 p-4
              text-sm text-red-700
            "
          >
            You do not have permission to view this
            member&apos;s details.
          </p>
        </div>

      ) : !member ? (

        /* ==============================================
           MEMBER UNAVAILABLE
        ============================================== */

        <p className="p-6 text-sm text-[#827d73]">
          Member information is unavailable.
        </p>

      ) : (

        <div className="space-y-6 p-6">

          {/* ============================================
              MEMBER IDENTITY
          ============================================ */}

          <div>
            <div className="flex flex-wrap items-center gap-3">
              <h3
                className="
                  break-words font-serif
                  text-xl font-bold text-[#173e30]
                "
              >
                {member.full_name?.trim() || member.email}
              </h3>

              {isCurrentUser && (
                <span
                  className="
                    rounded-full bg-[#f5eee3]
                    px-3 py-1 text-xs font-medium
                    text-[#827d73]
                  "
                >
                  You
                </span>
              )}
            </div>

            <p className="mt-2 break-all text-sm text-[#827d73]">
              {member.email}
            </p>
          </div>

          {/* ============================================
              MEMBERSHIP INFORMATION
          ============================================ */}

          <dl
            className="
              grid gap-4 rounded-xl
              border border-[#eee4d8]
              bg-[#fcf7f0] p-5
              sm:grid-cols-2
            "
          >
            {/* Current role */}

            <div>
              <dt className="text-xs font-semibold text-[#827d73]">
                Current role
              </dt>

              <dd className="mt-2 text-sm font-medium text-[#173e30]">
                {MEMBERSHIP_ROLE_LABELS[member.role]
                  ?? "Unknown role"}
              </dd>
            </div>

            {/* Membership status */}

            <div>
              <dt className="text-xs font-semibold text-[#827d73]">
                Membership status
              </dt>

              <dd className="mt-2">
                <MembershipStatusBadge
                  status={member.status}
                />
              </dd>
            </div>

            {/* Joined date */}

            <div>
              <dt className="text-xs font-semibold text-[#827d73]">
                Date joined
              </dt>

              <dd className="mt-2 text-sm text-[#173e30]">
                {formatJoinedDate(member.joined_at)}
              </dd>
            </div>

            {/* Email address */}

            <div>
              <dt className="text-xs font-semibold text-[#827d73]">
                Email address
              </dt>

              <dd className="mt-2 break-all text-sm text-[#173e30]">
                {member.email}
              </dd>
            </div>
          </dl>

          {/* ============================================
              LAST OWNER PROTECTION
          ============================================ */}

          {isLastActiveOwner && (
            <div
              className="
                rounded-xl border border-[#e5d6bd]
                bg-[#f5eee3] p-4
              "
            >
              <p className="text-sm font-semibold text-[#72552c]">
                Organization owner protected
              </p>

              <p className="mt-1 text-sm text-[#72552c]">
                The last active organization owner cannot
                be demoted or removed.
              </p>
            </div>
          )}

          {/* ============================================
              OWNER COUNT UNAVAILABLE
          ============================================ */}

          {isOwnerCountUnavailable && (
            <p
              className="
                rounded-xl bg-[#f5eee3] p-4
                text-sm text-[#72552c]
              "
            >
              Owner management actions are unavailable
              until active owner information is verified.
            </p>
          )}

          {/* ============================================
              INACTIVE MEMBERSHIP
          ============================================ */}

          {member.status !== "active" && (
            <p
              className="
                rounded-xl bg-[#f3efea] p-4
                text-sm text-[#827d73]
              "
            >
              This membership is not active.
              Role modification and removal actions
              are unavailable.
            </p>
          )}

          {/* ============================================
              PERMITTED MANAGEMENT ACTIONS
          ============================================ */}

          {(canChangeRole || canRemove) && (
            <div
              className="
                space-y-4 border-t
                border-[#eee4d8] pt-6
              "
            >
              <h3 className="font-semibold text-[#173e30]">
                Membership management
              </h3>

              <div className="flex flex-col gap-3 sm:flex-row">

                {/* Change member role */}

                {canChangeRole && (
                  <button
                    type="button"
                    disabled={isMutating}
                    onClick={() =>
                      onRequestRoleChange(member)
                    }
                    className="
                      rounded-lg bg-[#075037]
                      px-5 py-3
                      text-sm font-semibold text-white
                      transition-colors
                      hover:bg-[#173e30]
                      disabled:cursor-not-allowed
                      disabled:opacity-50
                    "
                  >
                    Change role
                  </button>
                )}

                {/* Remove member */}

                {canRemove && (
                  <button
                    type="button"
                    disabled={isMutating}
                    onClick={() =>
                      onRequestRemove(member)
                    }
                    className="
                      rounded-lg border border-red-200
                      px-5 py-3 text-sm font-medium
                      text-red-700
                      transition-colors hover:bg-red-50
                      disabled:cursor-not-allowed
                      disabled:opacity-50
                    "
                  >
                    Remove member
                  </button>
                )}
              </div>
            </div>
          )}
        </div>
      )}
    </section>
  );
}