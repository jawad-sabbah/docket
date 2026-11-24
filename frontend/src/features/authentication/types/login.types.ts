export interface LoginUserRequest {
  email: string;
  password: string;
}

export interface LoginUserInfo {
  id: string;
  full_name: string;
  email: string;
}

export interface LoginUserResponse {
  access_token: string;
  token_type: "Bearer";
  expires_in: number;
  user: LoginUserInfo;
}
