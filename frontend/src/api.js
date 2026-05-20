import axios from "axios"

// In development React runs on 3000, FastAPI on 8000
const API_BASE = import.meta.env.VITE_API_URL || "http://localhost:8000"

export const api = axios.create({
  baseURL: API_BASE,
})