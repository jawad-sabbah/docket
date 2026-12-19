import { apiRequest } from "@/lib/api/api-client";

import type {
  AcceptInvitationRequest,
  AcceptInvitationResponse,
  CreateInvitationRequest,
  InvitationResponse,
  PendingInvitationsPage,
} from "../types/invitation.types";


// INVITATION API ENDPOINT
const base = "/organizations/invitations";

// =========================================================
// ORGANIZATION REQUEST HEADERS
// =========================================================

function organizationHeaders(organizationId: string) {
  return {
    "X-Organization-ID": organizationId,
  };
}

// =========================================================
// CREATE INVITATION — DOC-26
// =========================================================

export function createInvitation(
  organizationId: string,
  data: CreateInvitationRequest,
) {
  return apiRequest<InvitationResponse>(base, {
    method: "POST",
    headers: organizationHeaders(organizationId),
    body: JSON.stringify(data),
  });
}

// =========================================================
// GET PENDING INVITATIONS — DOC-26
// =========================================================

export function getPendingInvitations(
  organizationId: string,
  page = 1,
  pageSize = 20,
) {
  const query = new URLSearchParams({
    page: String(page),
    page_size: String(pageSize),
  });

  return apiRequest<PendingInvitationsPage>(
    `${base}?${query}`,
    {
      method: "GET",
      headers: organizationHeaders(organizationId),
    },
  );
}

// =========================================================
// RESEND INVITATION — DOC-26
// =========================================================

export function resendInvitation(
  organizationId: string,
  invitationId: string,
) {
  const path =
    `${base}/${encodeURIComponent(invitationId)}/resend`;

  return apiRequest<InvitationResponse>(path, {
    method: "POST",
    headers: organizationHeaders(organizationId),
  });
}

// =========================================================
// REVOKE INVITATION — DOC-26
// =========================================================

export function revokeInvitation(
  organizationId: string,
  invitationId: string,
) {
  const path =
    `${base}/${encodeURIComponent(invitationId)}`;

  return apiRequest<InvitationResponse>(path, {
    method: "DELETE",
    headers: organizationHeaders(organizationId),
  });
}

// =========================================================
// ACCEPT INVITATION — DOC-27
// =========================================================

export function acceptInvitation(
  { token }: AcceptInvitationRequest,
) {
  return apiRequest<AcceptInvitationResponse>(
    "/invitations/accept",
    {
      method: "POST",
      body: JSON.stringify({ token }),
      referrerPolicy: "no-referrer",
    },
  );
}