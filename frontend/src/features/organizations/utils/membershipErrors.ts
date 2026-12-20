import { ApiError } from "@/lib/api/api-client";

// =========================================================
// MEMBERSHIP API OPERATIONS
// =========================================================

export type MembershipOperation =
  | "list"
  | "details"
  | "update"
  | "remove";

// =========================================================
// MEMBERSHIP ERROR TYPES
// =========================================================

export type MembershipErrorKind =
  | "session"
  | "workspace"
  | "permission"
  | "not-found"
  | "conflict"
  | "validation"
  | "unexpected";

// =========================================================
// MEMBERSHIP ERROR RESULT
// =========================================================

export interface MembershipError {
  kind: MembershipErrorKind;
  message: string;
}

// =========================================================
// CENTRALIZED MEMBERSHIP ERROR HANDLING
// =========================================================

export function resolveMembershipError(
  error: unknown,
  operation: MembershipOperation,
): MembershipError {
  // =======================================================
  // NON-API ERRORS
  // =======================================================

  if (!(error instanceof ApiError)) {
    return {
      kind: "unexpected",
      message:
        error instanceof Error
          ? error.message
          : "Something went wrong. Please try again.",
    };
  }

  // =======================================================
  // AUTHENTICATION ERRORS
  // =======================================================

  if (error.status === 401) {
    return {
      kind: "session",
      message:
        "Your session has expired. Please sign in again.",
    };
  }

  // =======================================================
  // ORGANIZATION ACCESS ERRORS
  // =======================================================

  if (error.code === "ORGANIZATION_ACCESS_DENIED") {
    return {
      kind: "workspace",
      message:
        "You no longer have access to this organization.",
    };
  }

  // =======================================================
  // AUTHORIZATION ERRORS
  // =======================================================

  if (error.status === 403) {
    if (
      operation === "list" ||
      operation === "details"
    ) {
      return {
        kind: "workspace",
        message:
          "You do not have permission to view organization members.",
      };
    }

    if (
      error.code ===
      "ORGANIZATION_OWNER_MODIFICATION_NOT_ALLOWED"
    ) {
      return {
        kind: "permission",
        message:
          "Only an organization owner can modify another owner.",
      };
    }

    return {
      kind: "permission",
      message:
        error.code === "MEMBERSHIP_PERMISSION_DENIED"
          ? error.message
          : "You do not have permission to perform this operation.",
    };
  }

  // =======================================================
  // MEMBER NOT FOUND
  // =======================================================

  if (error.status === 404) {
    return {
      kind: "not-found",
      message:
        "The selected organization member is no longer available.",
    };
  }

  // =======================================================
  // MEMBERSHIP CONFLICTS
  // =======================================================

  if (error.status === 409) {
    switch (error.code) {
      case "LAST_ACTIVE_ORGANIZATION_OWNER":
        return {
          kind: "conflict",
          message:
            operation === "remove"
              ? "The last active organization owner cannot be removed."
              : "The last active organization owner cannot be demoted.",
        };

      case "MEMBERSHIP_NOT_ACTIVE":
        return {
          kind: "conflict",
          message:
            "This membership is no longer active.",
        };

      case "MEMBERSHIP_ALREADY_INACTIVE":
        return {
          kind: "conflict",
          message:
            "This organization membership is already inactive.",
        };

      default:
        return {
          kind: "conflict",
          message: error.message,
        };
    }
  }

  // =======================================================
  // VALIDATION ERRORS
  // =======================================================

  if (error.status === 422) {
    if (
      error.code ===
      "OWNER_ROLE_ASSIGNMENT_NOT_ALLOWED"
    ) {
      return {
        kind: "validation",
        message:
          "The owner role cannot be assigned through this operation.",
      };
    }

    if (
      error.code === "INVALID_MEMBERSHIP_ROLE"
    ) {
      return {
        kind: "validation",
        message:
          "The selected organization role is invalid.",
      };
    }

    return {
      kind: "validation",
      message: error.message,
    };
  }

  // =======================================================
  // OTHER API ERRORS
  // =======================================================

  return {
    kind: "unexpected",
    message: error.message,
  };
}