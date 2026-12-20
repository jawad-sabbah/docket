"use client";

import {
  useEffect,
  useRef,
  useState,
} from "react";

import {
  useOrganizationMembers,
} from "../hooks/useOrganizationMembers";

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
          CURRENT USER MEMBERSHIP
      ================================================ */}

      {membership.currentMember && (
        <section
          className="
            rounded-2xl border border-[#eee4d8]
            bg-white p-6 shadow-sm
          "
        >
          <h2 className="font-serif text-xl font-bold text-[#173e30]">
            Your organization membership
          </h2>

          <dl className="mt-4 grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
            <div>
              <dt className="text-xs font-semibold text-[#827d73]">
                Member
              </dt>

              <dd className="mt-2 break-words text-sm text-[#173e30]">
                {membership.currentMember.full_name?.trim()
                  || membership.currentMember.email}
              </dd>
            </div>

            <div>
              <dt className="text-xs font-semibold text-[#827d73]">
                Your role
              </dt>

              <dd className="mt-2 text-sm text-[#173e30]">
                {
                  MEMBERSHIP_ROLE_LABELS[
                    membership.currentMember.role
                  ] ?? "Unknown role"
                }
              </dd>
            </div>

            <div>
              <dt className="text-xs font-semibold text-[#827d73]">
                Membership status
              </dt>

              <dd className="mt-2">
                <MembershipStatusBadge
                  status={membership.currentMember.status}
                />
              </dd>
            </div>
          </dl>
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
            text-sm text-[#075037]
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
            bg-red-50 p-4 text-sm text-red-700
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
          SELECTED MEMBER DETAILS
      ================================================ */}

      {membership.selectedMembershipId &&
        !membership.error && (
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