
import api from "./api";

const authService = {
  async register(email, password) {
    const response = await api.post("/api/auth/register", {
      email,
      password,
    });

    return response.data;
  },

  async login(email, password) {
    const response = await api.post("/api/auth/login", {
      email,
      password,
    });

    return response.data;
  },

  async getCurrentUser() {
    const response = await api.get("/api/auth/me");
    return response.data;
  },

  async logout() {
    try {
      await api.post("/api/auth/logout");
    } finally {
      sessionStorage.removeItem("access_token");
    }
  },
};

export default authService;
