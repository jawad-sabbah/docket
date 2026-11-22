export interface RegisterUserRequest {
  full_name: string;
  email: string;
  password: string;
}

export interface RegisterUserResponse {
  id: string;
  full_name: string;
  email: string;
  is_active: boolean;
  email_verified_at: string | null;
  verification_email_sent: boolean;
}
