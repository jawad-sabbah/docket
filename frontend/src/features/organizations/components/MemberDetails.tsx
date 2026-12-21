
"use client";

import type { ReactNode } from "react";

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
// INFORMATION CARD
// =========================================================

function InformationCard({
  label,
  description,
  icon,
  children,
}: {
  label: string;
  description: string;
  icon: ReactNode;
  children: ReactNode;
}) {
  return (
    <div
      className="
        min-w-0 rounded-xl
        border border-[#eee8de]
        bg-[#fcfaf6] p-4
        transition-colors duration-200
        hover:border-[#ded8ca]
      "
    >
      <div className="flex items-center gap-2.5">

        <div
          className="
            flex h-9 w-9 shrink-0
            items-center justify-center
            rounded-lg bg-[#e8eee4]
            text-[#075037]
          "
        >
          {icon}
        </div>

        <p className="
          font-sans text-[14px] font-medium text-[#827d73]
        ">
          {label}
        </p>

      </div>

      <div className="mt-4 min-h-7">
        {children}
      </div>

      <p className="
        mt-2 font-sans text-[13px] font-normal leading-5 text-[#5f6b66]
      ">
        {description}
      </p>

    </div>
  );
}

// =========================================================
// INFORMATION ICONS
// =========================================================

function RoleIcon() {
  return (
    <svg
      width="19"
      height="19"
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="1.7"
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden="true"
    >
      <path d="M12 22s8-4 8-11V5l-8-3-8 3v6c0 7 8 11 8 11Z" />
      <path d="m9 12 2 2 4-4" />
    </svg>
  );
}

function CalendarIcon() {
  return (
    <svg
      width="19"
      height="19"
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="1.7"
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden="true"
    >
      <rect x="3" y="4" width="18" height="17" rx="2" />
      <path d="M16 2v4M8 2v4M3 10h18" />
    </svg>
  );
}

function StatusIcon() {
  return (
    <svg
      width="19"
      height="19"
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="1.7"
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden="true"
    >
      <circle cx="12" cy="12" r="9" />
      <path d="m8 12 2.5 2.5L16 9" />
    </svg>
  );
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
  // PERMISSION VALIDATION
  // =======================================================

  const canView =
    currentMember !== null &&
    currentMember.status === "active" &&
    canViewOrganizationMembers(currentMember.role);

  const canChangeRole =
    currentMember !== null &&
    member !== null &&
    canChangeMemberRole(
      currentMember,
      member,
      activeOwnerCount,
    );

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
  // OWNER PROTECTION
  // =======================================================

  const isActiveOwner =
    member?.role === "owner" &&
    member.status === "active";

  const isLastActiveOwner =
    isActiveOwner &&
    activeOwnerCount === 1;

  const isOwnerCountUnavailable =
    isActiveOwner &&
    activeOwnerCount === null;

  const isAdministratorViewingOwner =
    currentMember?.role === "administrator" &&
    member?.role === "owner";

  // =======================================================
  // MEMBER NAME
  // =======================================================

  const memberName = member
    ? getMemberName(member)
    : "";

  // =======================================================
  // MAIN RENDER
  // =======================================================

  return (
    <section
      aria-labelledby="member-details-heading"
      aria-busy={isLoading}
      className="bg-white"
    >

      {/* ================================================
          POPUP HEADER
      ================================================ */}

      <header
        className="
          sticky top-0 z-10
          flex items-center justify-between
          gap-4 border-b border-[#eee8de]
          bg-white px-5 py-5
          sm:px-7 sm:py-6
        "
      >

        <div>
          <p className="
            font-sans text-[14px] font-medium normal-case
            text-[#a18b60]
          ">
            Team member profile
          </p>

          <h2
            id="member-details-heading"
            className="
              mt-1 font-sans text-[22px] font-semibold leading-[1.3] text-[#173e30]
            "
          >
            Member details
          </h2>
        </div>

        <button
          type="button"
          onClick={onClose}
          disabled={isMutating}
          aria-label="Close member details"
          className="
            flex h-10 w-10 shrink-0
            items-center justify-center
            rounded-xl border border-[#e5e0d5]
            bg-white text-[#52644b]
            transition-colors
            hover:bg-[#f8f6f1]
            disabled:cursor-not-allowed
            disabled:opacity-50
          "
        >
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
            <path d="m18 6-12 12" />
            <path d="m6 6 12 12" />
          </svg>
        </button>

      </header>

      {/* ================================================
          LOADING STATE
      ================================================ */}

      {isLoading ? (

        <div
          role="status"
          className="
            flex min-h-64 flex-col
            items-center justify-center
            gap-4 p-8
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
              font-sans text-[15px] font-medium tabular-nums text-[#173e30]
            ">
              Loading member profile
            </p>

            <p className="
              mt-1 font-sans text-[13px] font-normal leading-5 text-[#5f6b66]
            ">
              Retrieving membership information...
            </p>
          </div>
        </div>

      ) : error ? (

        /* ==============================================
           ERROR STATE
        ============================================== */

        <div className="p-5 sm:p-7">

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
                font-sans text-[14px] font-medium
                text-red-800
              ">
                Unable to load member details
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
              mt-4 rounded-xl
              bg-[#075037] px-5 py-2.5
              font-sans text-[15px] font-medium text-white
              transition-colors
              hover:bg-[#173e30]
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

        <div className="p-5 sm:p-7">
          <div
            role="alert"
            className="
              rounded-xl border border-red-200
              bg-red-50 p-4 font-sans text-[13px] font-normal leading-5 text-red-700
            "
          >
            You do not have permission to view
            organization member details.
          </div>
        </div>

      ) : !member ? (

        /* ==============================================
           MEMBER UNAVAILABLE
        ============================================== */

        <div className="
          p-8 text-center
          text-sm text-[#827d73]
        ">
          Member information is unavailable.
        </div>

      ) : (

        <div className="
          space-y-6 p-5
          sm:space-y-7 sm:p-7
        ">

          {/* ============================================
              MEMBER PROFILE
          ============================================ */}

          <div
            className="
              flex flex-col gap-4
              sm:flex-row sm:items-center
              sm:justify-between
            "
          >

            <div className="
              flex min-w-0 items-center gap-4
            ">

              {/* AVATAR */}

              <div
                aria-hidden="true"
                className="
                  flex h-16 w-16 shrink-0
                  items-center justify-center
                  rounded-2xl bg-[#e8eee4]
                  text-xl font-bold text-[#075037]
                  ring-4 ring-[#f5f7f1]
                "
              >
                {getMemberInitials(member)}
              </div>

              {/* IDENTITY */}

              <div className="min-w-0">

                <div className="
                  flex flex-wrap
                  items-center gap-2
                ">
                  <h3 className="
                    break-words font-sans text-[22px] font-semibold leading-[1.3] text-[#173e30]
                  ">
                    {memberName}
                  </h3>

                  {isCurrentUser && (
                    <span className="
                      rounded-full
                      bg-[#f5eee3]
                      px-2.5 py-1
                      font-sans text-[14px] font-medium text-[#72552c]
                    "> You </span>
                  )}
                </div>

                <p className="
                  mt-1 break-all font-sans text-[15px] font-normal text-[#827d73]
                ">
                  {member.email}
                </p>

                <div className="mt-2">
                  <MembershipStatusBadge
                    status={member.status}
                  />
                </div>

              </div>

            </div>

            <span className="
              hidden shrink-0
              rounded-xl bg-[#faf8f3]
              px-4 py-3
              font-sans text-[14px] font-medium
              text-[#827d73]
              sm:block
            ">
              Organization member
            </span>

          </div>

          {/* ============================================
              MEMBERSHIP INFORMATION
          ============================================ */}

          <div>

            <div className="mb-4">
              <h3 className="font-sans text-[22px] font-semibold leading-[1.3] text-[#173e30]">
                Membership information
              </h3>

              <p className="
                mt-1 font-sans text-[13px] font-normal leading-5 text-[#5f6b66]
              ">
                Details about this employee&apos;s
                organization access.
              </p>
            </div>

            <div className="
              grid grid-cols-1 gap-3
              sm:grid-cols-2
              lg:grid-cols-3
            ">

              {/* ROLE */}

              <InformationCard
                label="Organization role"
                description="Assigned workspace permissions"
                icon={<RoleIcon />}
              >
                <p className="
                  break-words font-sans text-[15px] font-normal text-[#173e30]
                ">
                  {MEMBERSHIP_ROLE_LABELS[member.role]
                    ?? "Unknown role"}
                </p>
              </InformationCard>

              {/* JOINED DATE */}

              <InformationCard
                label="Member since"
                description="Organization membership date"
                icon={<CalendarIcon />}
              >
                <p className="
                  font-sans text-[15px] font-medium tabular-nums text-[#173e30]
                ">
                  {formatJoinedDate(member.joined_at)}
                </p>
              </InformationCard>

              {/* MEMBERSHIP STATUS */}

              <InformationCard
                label="Workspace access"
                description="Current membership status"
                icon={<StatusIcon />}
              >
                <MembershipStatusBadge
                  status={member.status}
                />
              </InformationCard>

            </div>
          </div>

          {/* ============================================
              LAST ACTIVE OWNER PROTECTION
          ============================================ */}

          {isLastActiveOwner && (
            <div
              className="
                flex items-start gap-3
                rounded-xl border border-[#e5d6bd]
                bg-[#f5eee3] p-4
              "
            >
              <div className="
                flex h-10 w-10 shrink-0
                items-center justify-center
                rounded-xl bg-white/70
                text-[#92703c]
              ">
                <RoleIcon />
              </div>

              <div>
                <p className="
                  font-sans text-[14px] font-medium
                  text-[#72552c]
                ">
                  Primary ownership protection
                </p>

                <p className="
                  mt-1 font-sans text-[13px] font-normal leading-5
                  text-[#806b49]
                ">
                  This is the organization&apos;s last active
                  owner. To preserve workspace ownership,
                  this membership cannot be demoted
                  or removed.
                </p>
              </div>
            </div>
          )}

          {/* ============================================
              OWNER COUNT UNAVAILABLE
          ============================================ */}

          {isOwnerCountUnavailable && (
            <div className="
              flex items-start gap-3
              rounded-xl border border-[#e5d6bd]
              bg-[#f5eee3] p-4
            ">
              <StatusIcon />

              <p className="
                font-sans text-[16px] font-normal leading-[26px]
                text-[#72552c]
              ">
                Owner information is currently unavailable.
                Management actions remain disabled until
                ownership information is verified.
              </p>
            </div>
          )}

          {/* ============================================
              ADMINISTRATOR OWNER RESTRICTION
          ============================================ */}

          {isAdministratorViewingOwner && (
            <div className="
              rounded-xl border border-[#e5d6bd]
              bg-[#f5eee3] p-4
            ">
              <p className="
                font-sans text-[14px] font-medium
                text-[#72552c]
              ">
                Owner management is restricted
              </p>

              <p className="
                mt-1 font-sans text-[13px] font-normal leading-5
                text-[#806b49]
              ">
                Only an authorized organization owner
                can modify or remove another owner.
              </p>
            </div>
          )}

          {/* ============================================
              INACTIVE MEMBERSHIP
          ============================================ */}

          {member.status !== "active" && (
            <div className="
              rounded-xl border border-[#e5e0d5]
              bg-[#f8f6f1] p-4
            ">
              <p className="
                font-sans text-[14px] font-medium
                text-[#52644b]
              ">
                Membership is inactive
              </p>

              <p className="
                mt-1 font-sans text-[13px] font-normal leading-5 text-[#5f6b66]
              ">
                This employee no longer has active access
                to the current organization. Management
                operations are unavailable.
              </p>
            </div>
          )}

          {/* ============================================
              SELF-MANAGEMENT INFORMATION
          ============================================ */}

          {isCurrentUser &&
            (canChangeRole || canRemove) && (
              <div className="
                rounded-xl border border-[#d4dfd1]
                bg-[#e8eee4] p-4
              ">
                <p className="
                  font-sans text-[14px] font-medium
                  text-[#075037]
                ">
                  Managing your own membership
                </p>

                <p className="
                  mt-1 font-sans text-[13px] font-normal leading-5
                  text-[#52644b]
                ">
                  Changes to your own role or membership
                  may affect your access to this workspace.
                  Your global Docket account will remain intact.
                </p>
              </div>
            )}

          {/* ============================================
              MEMBERSHIP MANAGEMENT
          ============================================ */}

          {(canChangeRole || canRemove) && (
            <div className="
              border-t border-[#eee8de]
              pt-6
            ">

              <div className="mb-5">
                <h3 className="font-sans text-[22px] font-semibold leading-[1.3] text-[#173e30]">
                  Manage membership
                </h3>

                <p className="
                  mt-1 font-sans text-[13px] font-normal leading-5 text-[#5f6b66]
                ">
                  Available actions depend on your
                  organization permissions.
                </p>
              </div>

              <div className="
                flex flex-col gap-3
                sm:flex-row
              ">

                {/* CHANGE ROLE */}

                {canChangeRole && (
                  <button
                    type="button"
                    disabled={isMutating}
                    onClick={() =>
                      onRequestRoleChange(member)
                    }
                    className="
                      inline-flex flex-1
                      items-center justify-center
                      gap-2 rounded-xl
                      bg-[#075037] px-5 py-3
                      font-sans text-[15px] font-medium text-white shadow-sm
                      transition-all duration-200
                      hover:bg-[#173e30]
                      hover:shadow-md
                      disabled:cursor-not-allowed
                      disabled:opacity-50
                    "
                  >
                    <svg
                      width="17"
                      height="17"
                      viewBox="0 0 24 24"
                      fill="none"
                      stroke="currentColor"
                      strokeWidth="1.8"
                      strokeLinecap="round"
                      strokeLinejoin="round"
                      aria-hidden="true"
                    >
                      <path d="M12 20h9" />
                      <path d="M16.5 3.5a2.1 2.1 0 0 1 3 3L8 18l-4 1 1-4Z" />
                    </svg>

                    Change role
                  </button>
                )}

                {/* REMOVE MEMBER */}

                {canRemove && (
                  <button
                    type="button"
                    disabled={isMutating}
                    onClick={() =>
                      onRequestRemove(member)
                    }
                    className="
                      inline-flex flex-1
                      items-center justify-center
                      gap-2 rounded-xl
                      border border-[#e6caca]
                      bg-white px-5 py-3
                      font-sans text-[15px] font-medium text-[#a43d3d]
                      transition-all duration-200
                      hover:border-red-300
                      hover:bg-red-50
                      disabled:cursor-not-allowed
                      disabled:opacity-50
                    "
                  >
                    <svg
                      width="17"
                      height="17"
                      viewBox="0 0 24 24"
                      fill="none"
                      stroke="currentColor"
                      strokeWidth="1.8"
                      strokeLinecap="round"
                      strokeLinejoin="round"
                      aria-hidden="true"
                    >
                      <path d="M3 6h18" />
                      <path d="M8 6V4h8v2" />
                      <path d="m19 6-1 14H6L5 6" />
                      <path d="M10 11v5M14 11v5" />
                    </svg>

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
