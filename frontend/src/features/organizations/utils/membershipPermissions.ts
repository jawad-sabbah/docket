import type {
  MembershipRole,
  AssignableMembershipRole,
  OrganizationMemberResponse,
} from "../types/membership.types";

// =========================================================
// ASSIGNABLE MEMBERSHIP ROLES
// =========================================================

const ASSIGNABLE_ROLES: readonly AssignableMembershipRole[] = [
  "administrator",
  "editor",
  "contributor",
  "viewer",
];


// =========================================================
// VALIDATE MEMBERSHIP ROLE
// =========================================================

function isKnownMembershipRole(
  role: string,
): role is MembershipRole {
  return (
    role === "owner" ||
    ASSIGNABLE_ROLES.some(
      (assignableRole) => assignableRole === role,
    )
  );
}


// =========================================================
// VIEW ORGANIZATION MEMBERS
// =========================================================

export function canViewOrganizationMembers(
  role: string,
): boolean {
  return role === "owner" || role === "administrator";
}

// =========================================================
// ASSIGN ORGANIZATION ROLES
// =========================================================

export function canAssignMemberRoles(
  role: string,
): boolean {
  return role === "owner";
}

// =========================================================
// REMOVE ORGANIZATION MEMBERS
// =========================================================

export function canRemoveOrganizationMembers(
  role: string,
): boolean {
  return role === "owner" || role === "administrator";
}

// =========================================================
// OWNER MEMBERSHIP PROTECTION — DOC-29
// =========================================================

function canModifyOwnerMembership(
  actorRole: MembershipRole,
  activeOwnerCount: number | null,
): boolean {
  return (
    actorRole === "owner" &&
    activeOwnerCount !== null &&
    Number.isInteger(activeOwnerCount) &&
    activeOwnerCount > 1
  );
}

// =========================================================
// CHANGE INDIVIDUAL MEMBER ROLE
// =========================================================

export function canChangeMemberRole(
  actor: OrganizationMemberResponse,
  target: OrganizationMemberResponse,
  activeOwnerCount: number | null,
): boolean {
  if (
    actor.status !== "active" ||
    !isKnownMembershipRole(actor.role)
  ) {
    return false;
  }

  if (!canAssignMemberRoles(actor.role)) {
    return false;
  }

  if (
    target.status !== "active" ||
    !isKnownMembershipRole(target.role)
  ) {
    return false;
  }

  if (target.role === "owner") {
    return canModifyOwnerMembership(
      actor.role,
      activeOwnerCount,
    );
  }

  return true;
}

// =========================================================
// GET AVAILABLE ROLE OPTIONS
// =========================================================

export function getAssignableMemberRoles(
  actor: OrganizationMemberResponse,
  target: OrganizationMemberResponse,
  activeOwnerCount: number | null,
): AssignableMembershipRole[] {
  if (
    !canChangeMemberRole(actor, target, activeOwnerCount)
  ) {
    return [];
  }

  return ASSIGNABLE_ROLES.filter(
    (role) => role !== target.role,
  );
}

// =========================================================
// REMOVE INDIVIDUAL MEMBER
// =========================================================

export function canRemoveMember(
  actor: OrganizationMemberResponse,
  target: OrganizationMemberResponse,
  activeOwnerCount: number | null,
): boolean {
  if (
    actor.status !== "active" ||
    !isKnownMembershipRole(actor.role)
  ) {
    return false;
  }

  if (!canRemoveOrganizationMembers(actor.role)) {
    return false;
  }

  if (
    target.status !== "active" ||
    !isKnownMembershipRole(target.role)
  ) {
    return false;
  }

  if (target.role === "owner") {
    return canModifyOwnerMembership(
      actor.role,
      activeOwnerCount,
    );
  }

  return true;
}