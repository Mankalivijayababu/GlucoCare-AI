
import axios from "axios";

const api = axios.create({
  baseURL: "http://127.0.0.1:8000",
  timeout: 20000,
});

api.interceptors.request.use((config) => {
  const token = sessionStorage.getItem("access_token");

  console.log("JWT token available:", Boolean(token));

  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }

  return config;
});

export default api;
