import { defineStore } from "pinia";
import { authApi } from "@/api";
import type { UserInfo } from "@/types";
import { BROWSER_RUNTIME } from "@/config/runtime";

export const useAuthStore = defineStore("auth", {
  state: () => ({
    user: null as UserInfo | null,
    loaded: false,
  }),
  getters: {
    isLoggedIn: (s) => Boolean(s.user),
  },
  actions: {
    clear() {
      this.user = null;
      this.loaded = true;
    },
    async fetchMe() {
      if (BROWSER_RUNTIME) { this.user = null; this.loaded = true; return null; }
      try {
        this.user = await authApi.me();
      } catch {
        this.user = null;
      } finally {
        this.loaded = true;
      }
      return this.user;
    },
    async login(email: string, password: string) {
      const data = await authApi.login(email, password);
      this.user = data.user;
      this.loaded = true;
      return data.user;
    },
    async register(email: string, password: string) {
      const data = await authApi.register(email, password);
      this.user = data.user;
      this.loaded = true;
      return data.user;
    },
    async logout() {
      try {
        await authApi.logout();
      } finally {
        this.clear();
      }
    },
  },
});
