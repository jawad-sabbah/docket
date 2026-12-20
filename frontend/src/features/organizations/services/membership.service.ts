import { apiRequest } from "@/lib/api/api-client";

import type {
  OrganizationMemberResponse,
  OrganizationMembersPage,
  UpdateMemberRoleRequest,
  UpdateMemberRoleResponse,
  RemoveOrganizationMemberResponse,
} from "../types/membership.types";

// =========================================================
// MEMBERSHIP API ENDPOINT
// =========================================================

const base = "/organizations/members";

// =========================================================
// ORGANIZATION REQUEST HEADERS
// =========================================================

function organizationHeaders(organizationId: string) {
  return {
    "X-Organization-ID": organizationId,
  };
}

// =========================================================
// LIST ORGANIZATION MEMBERS — DOC-28
// =========================================================

export function getOrganizationMembers(
  organizationId: string,
  page = 1,
  pageSize = 20,
) {
  const query = new URLSearchParams({
    page: String(page),
    page_size: String(pageSize),
  });

  return apiRequest<OrganizationMembersPage>(
    `${base}?${query}`,
    {
      method: "GET",
      headers: organizationHeaders(organizationId),
    },
  );
}

// =========================================================
// GET ORGANIZATION MEMBER DETAILS — DOC-28
// =========================================================

export function getOrganizationMember(
  organizationId: string,
  membershipId: string,
) {
  const path = `${base}/${encodeURIComponent(membershipId)}`;

  return apiRequest<OrganizationMemberResponse>(path, {
    method: "GET",
    headers: organizationHeaders(organizationId),
  });
}

// =========================================================
// UPDATE ORGANIZATION MEMBER ROLE — DOC-29
// =========================================================

export function updateMemberRole(
  organizationId: string,
  membershipId: string,
  data: UpdateMemberRoleRequest,
) {
  const path =
    `${base}/${encodeURIComponent(membershipId)}/role`;

  return apiRequest<UpdateMemberRoleResponse>(path, {
    method: "PATCH",
    headers: organizationHeaders(organizationId),
    body: JSON.stringify(data),
  });
}

// =========================================================
// REMOVE ORGANIZATION MEMBER — DOC-29
// =========================================================

export function removeOrganizationMember(
  organizationId: string,
  membershipId: string,
) {
  const path = `${base}/${encodeURIComponent(membershipId)}`;

  return apiRequest<RemoveOrganizationMemberResponse>(
    path,
    {
      method: "DELETE",
      headers: organizationHeaders(organizationId),
    },
  );
}