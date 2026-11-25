let accessToken: string | null = null;

/**
 * Store the access token in memory.
 * Never store it in localStorage or sessionStorage.
 */
export function setAccessToken(token: string): void {
  if (typeof window === "undefined") return;

  accessToken = token;
}

/**
 * Retrieve the current access token.
 */
export function getAccessToken(): string | null {
  if (typeof window === "undefined") return null;

  return accessToken;
}

/**
 * Clear the current access token.
 */
export function clearAccessToken(): void {
  accessToken = null;
}
