"use client";

import {
  useEffect,
  useRef,
  useState,
} from "react";

import {
  useOrganizationMembers,
} from "../hooks/useOrganizationMembers";

import MemberDetailsDialog from "./MemberDetailsDialog";

import {
  MEMBERSHIP_ROLE_LABELS,
  type MembershipRole,
  type AssignableMembershipRole,
  type OrganizationMemberResponse,
} from "../types/membership.types";

import MembersList from "./MembersList";
import MemberDetails from "./MemberDetails";
import RoleChangeDialog from "./RoleChangeDialog";
import RemoveMemberDialog from "./RemoveMemberDialog";
import MembershipStatusBadge from "./MembershipStatusBadge";

// =========================================================
// COMPONENT PROPS
// =========================================================

interface MembersManagementProps {
  organizationId: string;
  currentUserId: string;
  organizationRole: string;

  onCurrentRoleChanged: (
    role: MembershipRole,
  ) => void;

  onCurrentMembershipRemoved: () => void;
}

// =========================================================
// MANAGEMENT DIALOG STATE
// =========================================================

type ManagementDialog =
  | {
      type: "role";
      member: OrganizationMemberResponse;
    }
  | {
      type: "remove";
      member: OrganizationMemberResponse;
    };

// =========================================================
// MEMBERS MANAGEMENT
// =========================================================

export default function MembersManagement({
  organizationId,
  currentUserId,
  organizationRole,
  onCurrentRoleChanged,
  onCurrentMembershipRemoved,
}: MembersManagementProps) {
  // =======================================================
  // MEMBERSHIP STATE MANAGEMENT
  // =======================================================

  const membership = useOrganizationMembers(
    organizationId,
    currentUserId,
  );

  // =======================================================
  // DIALOG STATE
  // =======================================================

  const [dialog, setDialog] =
    useState<ManagementDialog | null>(null);

  // Prevent completed requests from updating organization
  // context after the management component is unmounted.

  const isMounted = useRef(false);

  useEffect(() => {
    isMounted.current = true;

    return () => {
      isMounted.current = false;
    };
  }, []);

  // =======================================================
  // SYNCHRONIZE CURRENT MEMBERSHIP ROLE
  // =======================================================

  const verifiedRole = membership.currentMember?.role;

  useEffect(() => {
    if (
      verifiedRole &&
      verifiedRole !== organizationRole
    ) {
      onCurrentRoleChanged(verifiedRole);
    }
  }, [
    verifiedRole,
    organizationRole,
    onCurrentRoleChanged,
  ]);

  // =======================================================
  // SELECT MEMBER
  // =======================================================

  function handleSelectMember(membershipId: string) {
    membership.clearFeedback();
    setDialog(null);

    membership.selectMember(membershipId);
  }

  // =======================================================
  // OPEN ROLE CHANGE DIALOG
  // =======================================================

  function handleRequestRoleChange(
    member: OrganizationMemberResponse,
  ) {
    membership.clearFeedback();

    setDialog({
      type: "role",
      member,
    });
  }

  // =======================================================
  // OPEN MEMBER REMOVAL DIALOG
  // =======================================================

  function handleRequestRemove(
    member: OrganizationMemberResponse,
  ) {
    membership.clearFeedback();

    setDialog({
      type: "remove",
      member,
    });
  }

  // =======================================================
  // CLOSE DIALOG AND MEMBER DETAILS
  // =======================================================

  function closeDialog() {
    setDialog(null);
  }

  function closeMemberDetails() {
    setDialog(null);
    membership.closeMemberDetails();
  }

  // =======================================================
  // REFRESH MEMBERS
  // =======================================================

  function handleRefresh() {
    setDialog(null);
    membership.clearFeedback();
    membership.refreshMembers();
  }

  // =======================================================
  // CONFIRM ROLE CHANGE
  // =======================================================

  async function handleConfirmRoleChange(
    membershipId: string,
    newRole: AssignableMembershipRole,
  ) {
    const currentMembershipId =
      membership.currentMember?.membership_id;

    const result = await membership.changeMemberRole(
      membershipId,
      newRole,
    );

    if (!result || !isMounted.current) {
      return result;
    }

    // Synchronize the organization context when the
    // authenticated user's own role is modified.

    if (
      result.organization_id === organizationId &&
      result.membership_id === currentMembershipId
    ) {
      onCurrentRoleChanged(result.new_role);
    }

    return result;
  }

  // =======================================================
  // CONFIRM MEMBER REMOVAL
  // =======================================================

  async function handleConfirmRemoval(
    membershipId: string,
  ) {
    const currentMembershipId =
      membership.currentMember?.membership_id;

    const result = await membership.removeMember(
      membershipId,
    );

    if (!result || !isMounted.current) {
      return result;
    }

    // Self-removal invalidates the active workspace,
    // but must not terminate the global Docket session.

    if (
      result.organization_id === organizationId &&
      result.membership_id === currentMembershipId &&
      result.new_status === "inactive"
    ) {
      onCurrentMembershipRemoved();
    }

    return result;
  }

  // =======================================================
  // VERIFY DIALOG TARGET AGAINST FRESH MEMBER DETAILS
  // =======================================================

  const verifiedDialogMember =
    dialog &&
    membership.selectedMember?.membership_id ===
      dialog.member.membership_id
      ? membership.selectedMember
      : null;

  // Do not enable management actions using stale details.

  const dialogActor = verifiedDialogMember
    ? membership.currentMember
    : null;

  // Keep the confirmation dialog mounted during refresh,
  // but do not display a cached membership as active.

  const dialogMember = dialog
    ? verifiedDialogMember ?? {
        ...dialog.member,
        status: "unverified",
      }
    : null;

  const showDialog =
    dialog !== null &&
    dialogMember !== null &&
    !membership.error &&
    !membership.detailsError;

  // =======================================================
  // MAIN RENDER
  // =======================================================

  return (
    <div className="space-y-6">

      {/* ================================================
              YOUR ORGANIZATION MEMBERSHIP
          ================================================ */}

          {membership.currentMember && (
            <section
              className="
                relative overflow-hidden
                rounded-2xl border border-[#e5e0d5]
                bg-white shadow-sm
              "
            >
              {/* Premium top accent */}

              <div className="h-1 bg-gradient-to-r from-[#075037] via-[#b99755] to-[#e8eee4]" />

              <div className="p-5 sm:p-7">

                {/* Member identity */}

                <div className="flex flex-wrap items-center justify-between gap-4">

                  <div className="flex min-w-0 items-center gap-4">

                    <div
                      className="
                        flex h-14 w-14 shrink-0
                        items-center justify-center
                        rounded-2xl bg-[#e8eee4]
                        font-sans text-[18px] font-semibold text-[#075037]
                        ring-4 ring-[#f5f7f1]
                      "
                    >
                      {(membership.currentMember.full_name?.trim()
                        || membership.currentMember.email)
                        .split(/\s+/)
                        .slice(0, 2)
                        .map((part) => part.charAt(0))
                        .join("")
                        .toUpperCase()}
                    </div>

                    <div className="min-w-0">

                      <p className="
                        font-sans text-[14px] font-medium normal-case
                        text-[#a18b60]
                      ">
                        Your membership
                      </p>

                      <h2 className="
                        mt-1 break-words
                        font-sans text-[22px] font-semibold leading-[1.3] text-[#173e30]
                      ">
                        {membership.currentMember.full_name?.trim()
                          || "Your account"}
                      </h2>

                      <p className="
                        mt-1 break-all font-sans text-[15px] font-normal text-[#827d73]
                      ">
                        {membership.currentMember.email}
                      </p>

                    </div>
                  </div>

                  <div className="flex flex-wrap items-center gap-2">

                    <span className="
                      rounded-full bg-[#f5eee3]
                      px-3 py-1.5 font-sans text-[14px] font-medium text-[#72552c]
                    ">
                      Your account
                    </span>

                    <MembershipStatusBadge
                      status={membership.currentMember.status}
                    />

                  </div>
                </div>

                {/* Membership information */}

                <div className="
                  mt-7 grid gap-3
                  border-t border-[#eee8de] pt-5
                  sm:grid-cols-3
                ">

                  <div className="
                    rounded-xl bg-[#fcf7f0]
                    p-4
                  ">
                    <p className="font-sans text-[14px] font-medium text-[#827d73]">
                      Organization role
                    </p>

                    <p className="
                      mt-2 font-sans text-[16px] font-normal tabular-nums text-[#173e30]
                    ">
                      {MEMBERSHIP_ROLE_LABELS[
                        membership.currentMember.role
                      ] ?? "Unknown role"}
                    </p>

                    <p className="mt-1 font-sans text-[13px] font-normal leading-5 text-[#5f6b66]">
                      Your assigned permissions
                    </p>
                  </div>

                  <div className="
                    rounded-xl bg-[#fcf7f0]
                    p-4
                  ">
                    <p className="font-sans text-[14px] font-medium text-[#827d73]">
                      Member since
                    </p>

                    <p className="
                      mt-2 font-sans text-[16px] font-normal tabular-nums text-[#173e30]
                    ">
                      {new Date(
                        membership.currentMember.joined_at
                      ).toLocaleDateString("en-GB", {
                        day: "numeric",
                        month: "long",
                        year: "numeric",
                        timeZone: "UTC",
                      })}
                    </p>

                    <p className="mt-1 font-sans text-[13px] font-normal leading-5 text-[#5f6b66]">
                      Organization membership date
                    </p>
                  </div>

                  <div className="
                    rounded-xl bg-[#fcf7f0]
                    p-4
                  ">
                    <p className="font-sans text-[14px] font-medium text-[#827d73]">
                      Workspace access
                    </p>

                    <div className="mt-2">
                      <MembershipStatusBadge
                        status={membership.currentMember.status}
                      />
                    </div>

                    <p className="mt-2 font-sans text-[13px] font-normal leading-5 text-[#5f6b66]">
                      Current membership status
                    </p>
                  </div>

                </div>
              </div>
            </section>
          )}

      {/* ================================================
          SUCCESS NOTIFICATION
      ================================================ */}

      {membership.successMessage && (
        <div
          role="status"
          className="
            rounded-xl border border-green-200
            bg-[#e8f3ec] p-4
            font-sans text-[13px] font-normal leading-5 text-[#075037]
          "
        >
          {membership.successMessage}
        </div>
      )}

      {/* ================================================
          OPERATION ERROR NOTIFICATION
      ================================================ */}

      {membership.mutationError && !showDialog && (
        <div
          role="alert"
          className="
            rounded-xl border border-red-200
            bg-red-50 p-4 font-sans text-[13px] font-normal leading-5 text-red-700
          "
        >
          {membership.mutationError}
        </div>
      )}

      {/* ================================================
          ORGANIZATION MEMBERS LIST
      ================================================ */}

      <MembersList
        members={membership.members}
        currentUserId={currentUserId}
        page={membership.page}
        pageSize={membership.pageSize}
        totalPages={membership.totalPages}
        totalItems={membership.totalItems}
        hasNextPage={membership.hasNextPage}
        hasPreviousPage={membership.hasPreviousPage}
        isLoading={membership.isLoading}
        isMutating={membership.isMutating}
        error={membership.error}
        onSelectMember={handleSelectMember}
        onNextPage={membership.nextPage}
        onPreviousPage={membership.previousPage}
        onRetry={handleRefresh}
      />

      {/* ================================================
    SELECTED MEMBER DETAILS — POPUP
================================================ */}

{membership.selectedMembershipId &&
  !membership.error && (
    <MemberDetailsDialog
      onClose={closeMemberDetails}
      isMutating={membership.isMutating}
    >
      <MemberDetails
        member={membership.selectedMember}
        currentMember={membership.currentMember}
        activeOwnerCount={membership.activeOwnerCount}
        isLoading={
          membership.isLoading ||
          membership.isDetailsLoading
        }
        isMutating={membership.isMutating}
        error={membership.detailsError}
        onClose={closeMemberDetails}
        onRetry={handleRefresh}
        onRequestRoleChange={handleRequestRoleChange}
        onRequestRemove={handleRequestRemove}
      />
    </MemberDetailsDialog>
  )}

      {/* ================================================
          ROLE CHANGE CONFIRMATION
      ================================================ */}

      {showDialog &&
        dialog?.type === "role" &&
        dialogMember && (
          <RoleChangeDialog
            key={`role-${dialogMember.membership_id}`}
            member={dialogMember}
            currentMember={dialogActor}
            activeOwnerCount={membership.activeOwnerCount}
            isMutating={membership.isMutating}
            error={membership.mutationError}
            onClose={closeDialog}
            onConfirm={handleConfirmRoleChange}
          />
        )}

      {/* ================================================
          MEMBER REMOVAL CONFIRMATION
      ================================================ */}

      {showDialog &&
        dialog?.type === "remove" &&
        dialogMember && (
          <RemoveMemberDialog
            key={`remove-${dialogMember.membership_id}`}
            member={dialogMember}
            currentMember={dialogActor}
            activeOwnerCount={membership.activeOwnerCount}
            isMutating={membership.isMutating}
            error={membership.mutationError}
            onClose={closeDialog}
            onConfirm={handleConfirmRemoval}
          />
        )}
    </div>
  );
}