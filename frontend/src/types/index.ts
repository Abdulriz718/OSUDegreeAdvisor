export interface Citation {
  title: string;
  course_code?: string | null;
  source_type: "course_catalog" | "degree_checklist" | string;
  url?: string | null;
  snippet: string;
}

export interface ChatMessage {
  id: string;
  role: "user" | "assistant" | "system";
  content: string;
  citations?: Citation[];
  timestamp: string;
  isStreaming?: boolean;
}

export interface CourseFilter {
  department?: string;
  min_level?: number;
  max_level?: number;
  specialization?: string;
}

export interface Course {
  code: string;
  title: string;
  credit_hours: number;
  description: string;
  prerequisites: string[];
  typically_offered: string[];
  specializations: string[];
  syllabus_url?: string;
}

export interface ChatRequest {
  message: string;
  history?: { role: string; content: string }[];
  filters?: CourseFilter | null;
}

export interface ChatResponse {
  answer: string;
  citations: Citation[];
}
