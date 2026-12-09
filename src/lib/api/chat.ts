import axios from "axios";

/**
 * Qurashi AI concierge — talks to the Python FastAPI service in `ai-engineer/`.
 * Contract mirrors ai-engineer/app/schemas.py (ChatRequest / ChatResponse).
 * The service is not live yet; all calls fail gracefully in the widget.
 */

const AI_URL = process.env.NEXT_PUBLIC_AI_URL ?? "http://localhost:8000";

export interface ChatPreferences {
  families?: string[];
  notes?: string[];
  disliked_notes?: string[];
  occasions?: string[];
  seasons?: string[];
  budget_max?: number | null;
  intensity?: "light" | "moderate" | "strong" | null;
  gender?: "men" | "women" | "unisex" | null;
}

export interface ChatProduct {
  id: number;
  sku: string;
  name: string;
  brand: string;
  family: string;
  notes: string[];
  price: number;
  currency: string;
  image_url?: string | null;
  url?: string | null;
  score: number;
  why: string;
}

export type ChatResponseType =
  | "recommendations"
  | "clarification"
  | "off_topic"
  | "cooldown"
  | "no_results"
  | "error";

export interface ChatResponse {
  type: ChatResponseType;
  session_id: string;
  message: string;
  products: ChatProduct[];
  clarification_questions: string[];
  quick_replies: string[];
  recommendation_id?: string | null;
  retry_after?: number | null;
}

const chatApi = axios.create({
  baseURL: AI_URL,
  timeout: 20000,
});

const SESSION_KEY = "qurashi_chat_session";

export function getChatSessionId(): string {
  if (typeof window === "undefined") return "";
  let id = localStorage.getItem(SESSION_KEY);
  if (!id) {
    id = crypto.randomUUID();
    localStorage.setItem(SESSION_KEY, id);
  }
  return id;
}

export async function sendChatMessage(message: string): Promise<ChatResponse> {
  const { data } = await chatApi.post<ChatResponse>("/chat", {
    message,
    session_id: getChatSessionId(),
  });
  return data;
}
