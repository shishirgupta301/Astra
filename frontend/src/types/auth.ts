export interface UserProfileData {
  telegram_chat_id: string;
  phone_number: string;
}

export interface User {
  id: number;
  email: string;
  username: string;
  first_name: string;
  last_name: string;
  profile: UserProfileData | null;
}

export interface TokenPair {
  access: string;
  refresh: string;
}
