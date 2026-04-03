import axios from "axios";

const api = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL || "",
  timeout: 20000
});

api.interceptors.request.use((config) => {
  const token = localStorage.getItem("skillsync_token");
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

api.interceptors.response.use(
  (response) => response,
  (error) => {
    const message =
      error.response?.data?.detail ||
      error.response?.data?.message ||
      error.message ||
      "Something went wrong.";

    if (error.response?.status === 401) {
      localStorage.removeItem("skillsync_token");
      localStorage.removeItem("skillsync_user");
      window.location.href = "/login";
    }

    return Promise.reject(new Error(message));
  }
);

export async function loginUser(payload) {
  const response = await api.post("/auth/login", payload);
  return response.data;
}

export async function uploadResume(file) {
  const formData = new FormData();
  formData.append("file", file);
  const response = await api.post("/upload-resume", formData, {
    headers: { "Content-Type": "multipart/form-data" }
  });
  return response.data;
}

export async function analyzeResume(payload) {
  const response = await api.post("/analyze", payload);
  return response.data;
}

export async function getResultById(resultId) {
  const response = await api.get(`/results/${resultId}`);
  return response.data;
}

export default api;
