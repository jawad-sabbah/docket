"use client";

import { useEffect, useRef, useState } from "react";

import {
  getOrganizationMembers,
  getOrganizationMember,
  updateMemberRole,
  removeOrganizationMember,
} from "../services/membership.service";

import {
  canViewOrganizationMembers,
  canChangeMemberRole,
  canRemoveMember,
  getAssignableMemberRoles,
} from "../utils/membershipPermissions";

import type {
  OrganizationMemberResponse,
  AssignableMembershipRole,
  UpdateMemberRoleResponse,
  RemoveOrganizationMemberResponse,
} from "../types/membership.types";

import {
  resolveMembershipError,
} from "../utils/membershipErrors";


// =========================================================
// PAGINATION CONFIGURATION
// =========================================================

const PAGE_SIZE = 20;
const API_PAGE_SIZE = 100;

// =========================================================
// INTERNAL TYPES
// =========================================================

interface MembersSnapshot {
  members: OrganizationMemberResponse[];
  currentMember: OrganizationMemberResponse | null;
  activeOwnerCount: number;
}

interface RequestState<T> {
  key: string;
  data: T | null;
  error: string | null;
}



// =========================================================
// ORGANIZATION MEMBERS HOOK
// =========================================================

export function useOrganizationMembers(
  organizationId: string,
  currentUserId: string,
) {
  // =======================================================
  // COMPONENT STATE
  // =======================================================

  const [page, setPage] = useState(1);
  const [revision, setRevision] = useState(0);

  const [membersState, setMembersState] =
    useState<RequestState<MembersSnapshot> | null>(null);

  const [selectedMembershipId, setSelectedMembershipId] =
    useState<string | null>(null);

  const [detailsState, setDetailsState] =
    useState<RequestState<OrganizationMemberResponse> | null>(
      null,
    );

  const [isMutating, setIsMutating] = useState(false);

  const [mutationError, setMutationError] =
    useState<string | null>(null);

  const [successMessage, setSuccessMessage] =
    useState<string | null>(null);

  // Prevent simultaneous or repeated mutation requests.
  const mutationLock = useRef(false);

  // =======================================================
  // REQUEST IDENTITY
  // =======================================================

  const requestKey = JSON.stringify([
    organizationId,
    currentUserId,
    revision,
  ]);

  const isLoading = membersState?.key !== requestKey;

  const snapshot =
    membersState?.key === requestKey
      ? membersState.data
      : null;

  const error =
    membersState?.key === requestKey
      ? membersState.error
      : null;

  // =======================================================
  // RETRIEVE ORGANIZATION MEMBERS — DOC-28
  // =======================================================

  useEffect(() => {
    let isActive = true;

    async function loadMembers() {
      try {
        const membersById = new Map<
          string,
          OrganizationMemberResponse
        >();

        let apiPage = 1;
        let hasNext = true;

        // Retrieve every backend page so the current user's
        // membership and active owner count are complete.

        while (hasNext) {
          if (!isActive) return;

          const result = await getOrganizationMembers(
            organizationId,
            apiPage,
            API_PAGE_SIZE,
          );

          if (!isActive) return;

          for (const member of result.items) {
            membersById.set(
              member.membership_id,
              member,
            );
          }

          hasNext = result.pagination.has_next;
          apiPage += 1;
        }

        const allMembers = Array.from(
          membersById.values(),
        );

        // Find the authenticated user's membership using
        // the global Docket user identifier.

        const currentMember =
          allMembers.find(
            (member) =>
              member.user_id === currentUserId,
          ) ?? null;

        // Fail closed if a nonempty response does not
        // contain an eligible current-user membership.

        if (
          allMembers.length > 0 &&
          (
            !currentMember ||
            currentMember.status !== "active" ||
            !canViewOrganizationMembers(
              currentMember.role,
            )
          )
        ) {
          throw new Error(
            "You do not have permission to view organization members.",
          );
        }

        // Count active owners across all retrieved pages.

        const activeOwnerCount = allMembers.filter(
          (member) =>
            member.role === "owner" &&
            member.status === "active",
        ).length;

        setMembersState({
          key: requestKey,
          data: {
            members: allMembers,
            currentMember,
            activeOwnerCount,
          },
          error: null,
        });
      } catch (err) {
        if (!isActive) return;

        const failure = resolveMembershipError(
          err,
          "list",
        );

        setMembersState({
          key: requestKey,
          data: null,
          error: failure.message,
        });
      }
    }

    void loadMembers();

    return () => {
      isActive = false;
    };
  }, [
    organizationId,
    currentUserId,
    requestKey,
  ]);

  // =======================================================
  // MEMBERSHIP DATA AND PAGINATION
  // =======================================================

  const allMembers = snapshot?.members ?? [];

  const currentMember =
    snapshot?.currentMember ?? null;

  const activeOwnerCount =
    snapshot?.activeOwnerCount ?? null;

  const totalItems = allMembers.length;

  const totalPages = Math.ceil(
    totalItems / PAGE_SIZE,
  );

  const currentPage = Math.min(
    page,
    Math.max(totalPages, 1),
  );

  const members = allMembers.slice(
    (currentPage - 1) * PAGE_SIZE,
    currentPage * PAGE_SIZE,
  );

  // =======================================================
  // PAGINATION ACTIONS
  // =======================================================

  function nextPage() {
    if (currentPage < totalPages) {
      setPage(currentPage + 1);
    }
  }

  function previousPage() {
    if (currentPage > 1) {
      setPage(currentPage - 1);
    }
  }

  // =======================================================
  // REFRESH MEMBERS
  // =======================================================

  function refreshMembers() {
    setRevision((previous) => previous + 1);
  }

  // =======================================================
  // MEMBER DETAILS — DOC-28
  // =======================================================

  const detailsRequestKey = JSON.stringify([
    requestKey,
    selectedMembershipId,
  ]);

  useEffect(() => {
    if (
      !selectedMembershipId ||
      !snapshot?.currentMember
    ) {
      return;
    }

    let isActive = true;

    async function loadMemberDetails() {
      try {
        const result = await getOrganizationMember(
          organizationId,
          selectedMembershipId!,
        );

        if (!isActive) return;

        setDetailsState({
          key: detailsRequestKey,
          data: result,
          error: null,
        });
      } catch (err) {
        if (!isActive) return;

        const failure = resolveMembershipError(
          err,
          "details",
        );

        setDetailsState({
          key: detailsRequestKey,
          data: null,
          error: failure.message,
        });

        // A session or workspace access failure invalidates
        // the current members snapshot and management controls.

        if (
          failure.kind === "session" ||
          failure.kind === "workspace"
        ) {
          setMembersState({
            key: requestKey,
            data: null,
            error: failure.message,
          });
        }
      }
    }

    void loadMemberDetails();

    return () => {
      isActive = false;
    };
  }, [
    organizationId,
    selectedMembershipId,
    snapshot,
    detailsRequestKey,
    requestKey
  ]);

  const selectedMember =
    snapshot &&
    selectedMembershipId &&
    detailsState?.key === detailsRequestKey
      ? detailsState.data
      : null;

  const isDetailsLoading =
    Boolean(
      snapshot?.currentMember &&
      selectedMembershipId,
    ) &&
    detailsState?.key !== detailsRequestKey;

  const detailsError =
    snapshot &&
    selectedMembershipId &&
    detailsState?.key === detailsRequestKey
      ? detailsState.error
      : null;

  // =======================================================
  // SELECT AND CLOSE MEMBER DETAILS
  // =======================================================

  function selectMember(membershipId: string) {
    setDetailsState(null);
    setSelectedMembershipId(membershipId);
  }

  function closeMemberDetails() {
    setSelectedMembershipId(null);
    setDetailsState(null);
  }

  // =======================================================
  // SHARED MUTATION HANDLER
  // =======================================================

  async function executeMutation<T>(
  operation: () => Promise<T>,
  message: string,
  operationType: "update" | "remove",
): Promise<T | null> {
  if (mutationLock.current) {
    return null;
  }

  mutationLock.current = true;

  setIsMutating(true);
  setMutationError(null);
  setSuccessMessage(null);

  try {
    const result = await operation();

    setSuccessMessage(message);

    return result;
  } catch (err) {
    const failure = resolveMembershipError(
      err,
      operationType,
    );

    setMutationError(failure.message);

    return null;
  } finally {
    // Retrieve fresh membership information after
    // either a successful or rejected operation.

    refreshMembers();

    mutationLock.current = false;
    setIsMutating(false);
  }
}

  // =======================================================
  // UPDATE MEMBER ROLE — DOC-29
  // =======================================================

  async function changeMemberRole(
    membershipId: string,
    newRole: AssignableMembershipRole,
  ): Promise<UpdateMemberRoleResponse | null> {
    if (mutationLock.current || isLoading) {
      return null;
    }

    const target =
      selectedMember?.membership_id === membershipId
        ? selectedMember
        : allMembers.find(
            (member) =>
              member.membership_id === membershipId,
          );

    if (
      !currentMember ||
      !target ||
      !canChangeMemberRole(
        currentMember,
        target,
        activeOwnerCount,
      )
    ) {
      setSuccessMessage(null);

      setMutationError(
        "You do not have permission to change this member's role.",
      );

      return null;
    }

    const availableRoles = getAssignableMemberRoles(
      currentMember,
      target,
      activeOwnerCount,
    );

    if (!availableRoles.includes(newRole)) {
      setSuccessMessage(null);

      setMutationError(
        "The selected role is not available.",
      );

      return null;
    }

    return executeMutation(
  () =>
    updateMemberRole(
      organizationId,
      membershipId,
      {
        new_role: newRole,
      },
    ),
  "Member role updated successfully.",
  "update",
);
  }

  // =======================================================
  // REMOVE MEMBER — DOC-29
  // =======================================================

  async function removeMember(
    membershipId: string,
  ): Promise<RemoveOrganizationMemberResponse | null> {
    if (mutationLock.current || isLoading) {
      return null;
    }

    const target =
      selectedMember?.membership_id === membershipId
        ? selectedMember
        : allMembers.find(
            (member) =>
              member.membership_id === membershipId,
          );

    if (
      !currentMember ||
      !target ||
      !canRemoveMember(
        currentMember,
        target,
        activeOwnerCount,
      )
    ) {
      setSuccessMessage(null);

      setMutationError(
        "You do not have permission to remove this member.",
      );

      return null;
    }

    return executeMutation(
      () =>
        removeOrganizationMember(
          organizationId,
          membershipId,
        ),
      "Member removed successfully.",
      "remove",
    );
  }

  // =======================================================
  // CLEAR OPERATION FEEDBACK
  // =======================================================

  function clearFeedback() {
    setMutationError(null);
    setSuccessMessage(null);
  }

  // =======================================================
  // HOOK RETURN VALUE
  // =======================================================

  return {
    // Membership data
    members,
    currentMember,
    activeOwnerCount,

    // Pagination
    page: currentPage,
    pageSize: PAGE_SIZE,
    totalItems,
    totalPages,
    hasNextPage: currentPage < totalPages,
    hasPreviousPage: currentPage > 1,
    nextPage,
    previousPage,

    // Loading and errors
    isLoading,
    error,

    // Member details
    selectedMember,
    selectedMembershipId,
    isDetailsLoading,
    detailsError,
    selectMember,
    closeMemberDetails,

    // Membership operations
    changeMemberRole,
    removeMember,
    refreshMembers,

    // Operation feedback
    isMutating,
    mutationError,
    successMessage,
    clearFeedback,
  };
}