import { apiRequest } from "@/lib/api/api-client";

import type {
  LoginUserRequest,
  LoginUserResponse,
} from "../types/login.types";

export async function loginUser(
  data: LoginUserRequest,
): Promise<LoginUserResponse> {
  return apiRequest<LoginUserResponse>(
    "/auth/login",
    {
      method: "POST",
      body: JSON.stringify(data),
      credentials: "include",
    },
  );
}
