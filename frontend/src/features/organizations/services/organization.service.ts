import { apiRequest } from "@/lib/api/api-client";

import type {
  CreateOrganizationRequest,
  CreateOrganizationResponse,
} from "../types/organization.types";

export async function createOrganization(
  data: CreateOrganizationRequest,
): Promise<CreateOrganizationResponse> {
  return apiRequest<CreateOrganizationResponse>(
    "/organizations",
    {
      method: "POST",
      body: JSON.stringify(data),
    },
  );
}
