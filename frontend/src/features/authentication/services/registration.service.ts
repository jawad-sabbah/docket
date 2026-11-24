import { apiRequest } from "@/lib/api/api-client";

import type {
  RegisterUserRequest,
  RegisterUserResponse,
} from "../types/registration.types";

export async function registerUser(
  data: RegisterUserRequest,
): Promise<RegisterUserResponse> {
  return apiRequest<RegisterUserResponse>(
    "/auth/register",
    {
      method: "POST",
      body: JSON.stringify(data),
    },
  );
}
