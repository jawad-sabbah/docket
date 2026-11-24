import { apiRequest } from "@/lib/api/api-client";

import type {
  ResendVerificationRequest,
  ResendVerificationResponse,
  VerifyEmailRequest,
  VerifyEmailResponse,
} from "../types/verification.types";

export async function resendVerificationEmail(
  data: ResendVerificationRequest,
): Promise<ResendVerificationResponse> {
  return apiRequest<ResendVerificationResponse>(
    "/auth/email-verification/resend",
    {
      method: "POST",
      body: JSON.stringify(data),
    },
  );
}

export async function verifyEmail(
  data: VerifyEmailRequest,
): Promise<VerifyEmailResponse> {
  return apiRequest<VerifyEmailResponse>(
    "/auth/email-verification/confirm",
    {
      method: "POST",
      body: JSON.stringify(data),
    },
  );
}