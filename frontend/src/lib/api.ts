import { ChatEvent, CourseFilter, CourseSummary, Eligibility, Health } from "../types";

const API_BASE = process.env.NEXT_PUBLIC_API_URL || "/api/v1"; // proxied by next.config.mjs

async function request<T>(path: string, body?: unknown): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, body === undefined ? undefined : {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  if (!res.ok) {
    const data = await res.json().catch(() => null);
    throw new Error(typeof data?.detail === "string" ? data.detail : `The server returned ${res.status}.`);
  }
  return res.json();
}

export const getHealth = () => request<Health>("/health");
export const getCourses = () => request<CourseSummary[]>("/courses");
export const checkEligibility = (body: {
  course: string;
  completed: string[];
  in_progress: string[];
  major: string | null;
}) => request<Eligibility>("/eligibility", body);

export async function* streamChat(body: {
  message: string;
  history: { role: string; content: string }[];
  filters: CourseFilter;
}): AsyncGenerator<ChatEvent> {
  const res = await fetch(`${API_BASE}/chat/stream`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  if (!res.ok || !res.body) throw new Error(`The server returned ${res.status}.`);

  const reader = res.body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";
  while (true) {
    const { done, value } = await reader.read();
    if (done) return;
    buffer += decoder.decode(value, { stream: true });
    // A network chunk can end mid-event, so keep the unfinished tail for next time.
    const events = buffer.split("\n\n");
    buffer = events.pop() ?? "";
    for (const event of events) {
      if (event.startsWith("data: ")) yield JSON.parse(event.slice(6));
    }
  }
}
