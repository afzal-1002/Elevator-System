import { create } from "zustand";
import { api } from "./api";

export type StaffUser = {
  id: string;
  email: string;
  full_name: string;
  roles: string[];
  permissions: string[];
};

type AuthState = {
  user: StaffUser | null;
  loading: boolean;
  refresh: () => Promise<void>;
  logout: () => Promise<void>;
};

export const useAuth = create<AuthState>((set) => ({
  user: null,
  loading: true,
  refresh: async () => {
    try {
      const user = await api<StaffUser>("/api/v1/users/me");
      set({ user, loading: false });
    } catch {
      set({ user: null, loading: false });
    }
  },
  logout: async () => {
    await api("/api/v1/auth/logout", { method: "POST" });
    set({ user: null, loading: false });
  },
}));

export function can(user: StaffUser | null, permission: string) {
  return Boolean(user?.permissions.includes(permission));
}
