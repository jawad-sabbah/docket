import "client-only";

// =========================================================
// IN-MEMORY INVITATION TOKEN
// =========================================================

let invitationToken: string | null = null;

let expirationTimer: number | undefined;

// =========================================================
// TEMPORARY MEMORY LIFETIME
// =========================================================

const TOKEN_MEMORY_DURATION = 15 * 60 * 1000;

// =========================================================
// CLEAR INVITATION TOKEN
// =========================================================

export function clearInvitationToken(): void {
  invitationToken = null;

  window.clearTimeout(expirationTimer);

  expirationTimer = undefined;
}

// =========================================================
// GET INVITATION TOKEN
// =========================================================

export function getInvitationToken(): string | null {
  return invitationToken;
}

// =========================================================
// CAPTURE INVITATION TOKEN FROM URL
// =========================================================

export function captureInvitationToken(): boolean {
  const url = new URL(window.location.href);

  const tokens = url.searchParams.getAll("token");

  // Preserve an existing invitation during client navigation.

  if (tokens.length === 0) {
    return invitationToken !== null;
  }

  // Remove any previous invitation context.

  clearInvitationToken();

  // Remove sensitive information from the address bar.

  window.history.replaceState(
    null,
    "",
    url.pathname,
  );

  const token = tokens[0];

  // Reject missing, duplicate or oversized tokens.

  if (
    tokens.length !== 1 ||
    !token.trim() ||
    token.length > 512
  ) {
    return false;
  }

  // Keep the token temporarily in memory.

  invitationToken = token;

  // Automatically clear the token after 15 minutes.

  expirationTimer = window.setTimeout(
    clearInvitationToken,
    TOKEN_MEMORY_DURATION,
  );

  return true;
}