// =========================================================
// ORGANIZATION ROLES
// =========================================================

export type InvitationRole =
  | "owner"
  | "administrator"
  | "editor"
  | "contributor"
  | "viewer";


// =========================================================
// INVITATION STATUS
// =========================================================

export type InvitationStatus =
  | "pending"
  | "accepted"
  | "revoked"
  | "expired";

// =========================================================
// ROLE DISPLAY LABELS
// =========================================================

// The backend uses the same role names as the frontend, but we want to display more user-friendly labels in the UI. This mapping is used for that purpose.
export const INVITATION_ROLE_LABELS: Record<
  InvitationRole,
  string
> = {
  owner: "Organization Owner",
  administrator: "Organization Administrator",
  editor: "Editor",
  contributor: "Contributor",
  viewer: "Viewer",
};

// =========================================================
// INVITATION DETAILS
// =========================================================

export interface InvitationDetails {
  organizationName: string;
  role: InvitationRole;
}

// =========================================================
// CREATE INVITATION REQUEST — DOC-26
// =========================================================

export interface CreateInvitationRequest {
  invited_email: string;
  assigned_role: InvitationRole;
}


// =========================================================
// INVITATION RESPONSE — DOC-26
// =========================================================

export interface InvitationResponse
  extends CreateInvitationRequest {
  id: string;
  organization_id: string;
  status: InvitationStatus;
  expires_at: string;
}

// =========================================================
// ACCEPT INVITATION REQUEST
// =========================================================

//This defines the request body that the frontend sends to the backend when the employee accepts the invitation 
export interface AcceptInvitationRequest {
  token: string;
}

// =========================================================
// ACCEPT INVITATION RESPONSE — DOC-27
// =========================================================

// This defines the expected response returned by the backend after successfully accepting the invitation.
export interface AcceptInvitationResponse {
  membership_id: string;
  organization_id: string;
  role: InvitationRole;
  status: string;
  accepted_at: string;
}


// =========================================================
// PENDING INVITATION RESPONSE — DOC-26
// =========================================================

export interface PendingInvitationResponse
  extends CreateInvitationRequest {
  invitation_id: string;
  status: "pending";

  invited_by: {
    user_id: string;
    full_name: string | null;
    email: string;
  } | null;

  created_at: string;
  expires_at: string;
}

// =========================================================
// PAGINATED PENDING INVITATIONS RESPONSE
// =========================================================

export interface PendingInvitationsPage {
  items: PendingInvitationResponse[];

  pagination: {
    page: number;
    page_size: number;
    total_items: number;
    total_pages: number;
    has_next: boolean;
    has_previous: boolean;
  };
}