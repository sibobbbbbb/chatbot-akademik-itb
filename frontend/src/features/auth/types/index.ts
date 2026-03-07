export interface UserProfile {
  id: number;
  email: string;
  identity_number: string;
  full_name: string;
  role: string;
  is_admin: boolean;
  is_super_admin: boolean;
}
