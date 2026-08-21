import axios from "axios";

const API_BASE = import.meta.env.VITE_API_BASE_URL || "http://localhost:8000";

const client = axios.create({ baseURL: API_BASE });

export async function uploadFile(file, title) {
  const form = new FormData();
  form.append("file", file);
  if (title) form.append("title", title);
  const { data } = await client.post("/api/rfp/upload", form, {
    headers: { "Content-Type": "multipart/form-data" },
  });
  return data;
}

export async function uploadText(text, title) {
  const { data } = await client.post("/api/rfp/upload-text", { text, title });
  return data;
}

export async function listRfps() {
  const { data } = await client.get("/api/rfp");
  return data;
}

export async function getRfp(id) {
  const { data } = await client.get(`/api/rfp/${id}`);
  return data;
}

export async function deleteRfp(id) {
  const { data } = await client.delete(`/api/rfp/${id}`);
  return data;
}

export async function healthCheck() {
  const { data } = await client.get("/api/health");
  return data;
}
