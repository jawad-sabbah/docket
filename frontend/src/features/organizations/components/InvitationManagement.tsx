"use client";

import {
  useCallback,
  useState,
} from "react";

import { ApiError } from "@/lib/api/api-client";

import InvitationForm from "./InvitationForm";

import PendingInvitations from "./PendingInvitations";

// =========================================================
// COMPONENT PROPS
// =========================================================

interface InvitationManagementProps {
  organizationId: string;
  role: string;
}

// =========================================================
// ACCESS ERROR TYPES
// =========================================================

type AccessError =
  | "session"
  | "workspace"
  | "manage";

// =========================================================
// INVITATION MANAGEMENT
// =========================================================

export default function InvitationManagement({
  organizationId,
  role,
}: InvitationManagementProps) {

  // =======================================================
  // COMPONENT STATES
  // =======================================================

  const [revision, setRevision] = useState(0);

  const [accessError, setAccessError] =
    useState<AccessError | null>(null);

  // =======================================================
  // HANDLE BACKEND AUTHORIZATION ERRORS
  // =======================================================

  const onAccessError = useCallback(
    (
      err: unknown,
      operation: "list" | "write",
    ): boolean => {
      // Non-API errors are handled by the child component.

      if (!(err instanceof ApiError)) {
        return false;
      }

      // ===================================================
      // AUTHENTICATION REQUIRED
      // ===================================================

      if (err.status === 401) {
        setAccessError("session");

        return true;
      }

      // Other errors remain the responsibility
      // of the individual component.

      if (err.status !== 403) {
        return false;
      }

      // ===================================================
      // INVITATION MANAGEMENT PERMISSION DENIED
      // ===================================================

      if (
        operation === "write" &&
        err.code === "INVITATION_PERMISSION_DENIED"
      ) {
        // Remove management controls without overriding
        // a previous workspace or session denial.

        setAccessError(
          (current) => current ?? "manage",
        );

        // Ask the backend whether read access remains valid.

        setRevision(
          (previous) => previous + 1,
        );
      } else {
        // =================================================
        // WORKSPACE OR LIST ACCESS DENIED
        // =================================================

        setAccessError("workspace");
      }

      return true;
    },
    [],
  );

  // =======================================================
  // INVITATION SECTION VISIBILITY
  // =======================================================

  if (
    role !== "owner" &&
    role !== "administrator"
  ) {
    return null;
  }

  // =======================================================
  // INVITATION MANAGEMENT VISIBILITY
  // =======================================================

  const canManage =
    role === "owner" && !accessError;

  const canView =
    !accessError || accessError === "manage";

  // =======================================================
  // REFRESH AFTER INVITATION CREATION
  // =======================================================

  function handleInvitationCreated() {
    setRevision(
      (previous) => previous + 1,
    );
  }

  // =======================================================
  // MAIN RENDER
  // =======================================================

  return (
    <>
      {/* Authorization notification */}

      {accessError && (
        <p
          role="alert"
          className="
            mt-6 rounded-xl
            border border-red-200
            bg-red-50 p-4
            font-sans text-[13px] font-normal leading-5 text-red-700
          "
        >
          {accessError === "session" &&
            "Your session expired. Please sign in again."}

          {accessError === "workspace" &&
            "You don’t have permission to view invitations in this workspace."}

          {accessError === "manage" &&
            "You no longer have permission to invite employees or manage invitations."}
        </p>
      )}

      {/* Employee invitation form */}

      {canManage && (
        <InvitationForm
          organizationId={organizationId}
          onInvitationCreated={handleInvitationCreated}
          onAccessError={onAccessError}
        />
      )}

      {/* Pending invitation list */}

      {canView && (
        <PendingInvitations
          key={revision}
          organizationId={organizationId}
          canManage={canManage}
          onAccessError={onAccessError}
        />
      )}
    </>
  );
}