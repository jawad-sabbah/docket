import { apiRequest } from "@/lib/api/api-client";

import type {
  ForgotPasswordRequest,
  ForgotPasswordResponse,
  ValidateResetPasswordTokenRequest,
  ValidateResetPasswordTokenResponse,
  ResetPasswordRequest,
  ResetPasswordResponse,
} from "../types/password-recovery.types";

export async function forgotPassword(
  data: ForgotPasswordRequest,
): Promise<ForgotPasswordResponse> {
  return apiRequest<ForgotPasswordResponse>(
    "/auth/forgot-password",
    {
      method: "POST",
      body: JSON.stringify(data),
    },
  );
}

export async function validateResetPasswordToken(
  data: ValidateResetPasswordTokenRequest,
): Promise<ValidateResetPasswordTokenResponse> {
  return apiRequest<ValidateResetPasswordTokenResponse>(
    "/auth/reset-password/validate",
    {
      method: "POST",
      body: JSON.stringify(data),
    },
  );
}

export async function resetPassword(
  data: ResetPasswordRequest,
): Promise<ResetPasswordResponse> {
  return apiRequest<ResetPasswordResponse>(
    "/auth/reset-password",
    {
      method: "POST",
      body: JSON.stringify(data),
    },
  );
}