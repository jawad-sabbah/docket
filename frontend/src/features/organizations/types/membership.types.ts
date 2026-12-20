import type { InvitationRole } from "./invitation.types";

import { INVITATION_ROLE_LABELS } from "./invitation.types";

// =========================================================
// ORGANIZATION MEMBERSHIP ROLES
// =========================================================

export type MembershipRole = InvitationRole;

// Reuse the existing organization role display labels.
export const MEMBERSHIP_ROLE_LABELS: Record<
  MembershipRole,
  string
> = INVITATION_ROLE_LABELS;

// =========================================================
// ASSIGNABLE MEMBERSHIP ROLES
// =========================================================

// The owner role cannot be assigned through the generic
// member role update endpoint.

export type AssignableMembershipRole = Exclude<
  MembershipRole,
  "owner"
>;

// =========================================================
// MEMBERSHIP STATUS
// =========================================================

export type MembershipStatus = "active" | "inactive";

// =========================================================
// MEMBERSHIP STATUS DISPLAY LABELS
// =========================================================

export const MEMBERSHIP_STATUS_LABELS: Record<
  MembershipStatus,
  string
> = {
  active: "Active",
  inactive: "Inactive",
};

// =========================================================
// ORGANIZATION MEMBER RESPONSE — DOC-28
// =========================================================

export interface OrganizationMemberResponse {
  membership_id: string;
  user_id: string;
  full_name: string | null;
  email: string;

  role: MembershipRole;
  status: string;

  joined_at: string;
}

// =========================================================
// PAGINATED ORGANIZATION MEMBERS RESPONSE — DOC-28
// =========================================================

export interface OrganizationMembersPage {
  items: OrganizationMemberResponse[];

  pagination: {
    page: number;
    page_size: number;
    total_items: number;
    total_pages: number;
    has_next: boolean;
    has_previous: boolean;
  };
}

// =========================================================
// UPDATE MEMBER ROLE REQUEST — DOC-29
// =========================================================

export interface UpdateMemberRoleRequest {
  new_role: AssignableMembershipRole;
}

// =========================================================
// UPDATE MEMBER ROLE RESPONSE — DOC-29
// =========================================================

export interface UpdateMemberRoleResponse {
  acting_user_id: string;
  organization_id: string;
  membership_id: string;

  previous_role: MembershipRole;
  new_role: MembershipRole;

  modified_at: string;
}

// =========================================================
// REMOVE ORGANIZATION MEMBER RESPONSE — DOC-29
// =========================================================

export interface RemoveOrganizationMemberResponse {
  acting_user_id: string;
  organization_id: string;
  membership_id: string;

  previous_role: MembershipRole;

  previous_status: "active";
  new_status: "inactive";

  removed_at: string;
}