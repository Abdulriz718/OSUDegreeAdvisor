export interface Source {
  number: number;
  kind: "course" | "degree";
  code: string;
  title: string;
  url: string;
  snippet: string;
}

export interface Eligibility {
  course: string;
  title: string;
  status: "eligible" | "conditional" | "not_eligible";
  missing: string[];
  blocked: string[];
  conditions: string[];
  prereq_text: string;
}

export interface CourseFilter {
  min_level?: number;
  max_level?: number;
  specialization?: string;
}

export type ChatEvent =
  | { type: "sources"; sources: Source[]; eligibility: Eligibility | null; retrieval_ms: number }
  | { type: "token"; content: string }
  | {
      type: "done";
      mode: "llm" | "catalog";
      notice: string | null;
      llm_error: string | null;
      cited: number[];
      first_token_ms: number | null;
      total_ms: number;
    }
  | { type: "error"; message: string };

export interface Message {
  id: string;
  role: "user" | "assistant";
  content: string;
  sources: Source[];
  eligibility: Eligibility | null;
  retrievalMs?: number;
  result?: Extract<ChatEvent, { type: "done" }>;
  error?: string;
  streaming: boolean;
}

export interface CourseSummary {
  code: string;
  title: string;
}

export interface Health {
  courses: number;
  answers: string;
}
