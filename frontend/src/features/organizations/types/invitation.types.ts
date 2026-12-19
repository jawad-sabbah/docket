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