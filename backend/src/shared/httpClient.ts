import axios from "axios";
import { config } from "./config";

export const aiServiceClient = axios.create({
  baseURL: config.AI_SERVICE_BASE_URL,
  timeout: 30_000,
  headers: {
    "Content-Type": "application/json",
    "X-Service-Token": config.INTERNAL_SERVICE_TOKEN,
  },
});

