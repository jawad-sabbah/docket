export interface ApiValidationIssue {
  loc?: (string | number)[];
  msg?: string;
  type?: string;
}

interface ApiErrorPayload {
  error?: {
    code?: string;
    message?: string;
  };
  detail?: string | ApiValidationIssue[];
}

export class ApiError extends Error {
  constructor(
    public readonly status: number,
    public readonly code: string | undefined,
    message: string,
    public readonly details?: ApiValidationIssue[],
  ) {
    super(message);
    this.name = "ApiError";
  }
}

export async function apiRequest<T>(
  path: string,
  options: RequestInit = {},
): Promise<T> {
  const baseUrl = process.env.NEXT_PUBLIC_API_BASE_URL;

  if (!baseUrl) {
    throw new Error("API base URL is not configured.");
  }

  const url = `${baseUrl.replace(/\/+$/, "")}/${path.replace(/^\/+/, "")}`;

  const headers = new Headers(options.headers);

  headers.set("Accept", "application/json");

  if (options.body && !headers.has("Content-Type")) {
    headers.set("Content-Type", "application/json");
  }

  let response: Response;

  try {
    response = await fetch(url, {
      ...options,
      headers,
      cache: "no-store",
    });
  } catch {
    throw new Error(
      "Unable to connect to the server. Please try again.",
    );
  }

  const body =
    response.status === 204
      ? null
      : await response.json().catch(() => null);

  if (!response.ok) {
    const errorBody = body as ApiErrorPayload | null;

    const details = Array.isArray(errorBody?.detail)
      ? errorBody.detail
      : undefined;

    const validationMessage = details
      ?.map((issue) => issue.msg)
      .filter(Boolean)
      .join(" ");

    const message =
      errorBody?.error?.message ??
      (typeof errorBody?.detail === "string"
        ? errorBody.detail
        : validationMessage) ??
      "Something went wrong. Please try again.";

    throw new ApiError(
      response.status,
      errorBody?.error?.code,
      message,
      details,
    );
  }

  return body as T;
}
