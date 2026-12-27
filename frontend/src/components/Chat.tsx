"use client";

import { FormEvent, KeyboardEvent, useEffect, useRef, useState } from "react";
import { streamChat } from "../lib/api";
import { CourseFilter, Message } from "../types";
import { ChatMessage } from "./ChatMessage";

const EXAMPLES = [
  "I finished CSE 2221 and 2231. Can I take CSE 2331?",
  "Which electives count toward the AI specialization?",
  "OS class where you actually modify the kernel",
  "What do I need before I can take CSE 3902?",
];

const FILTERS: { label: string; filter: CourseFilter }[] = [
  { label: "All courses", filter: {} },
  { label: "2000 level", filter: { min_level: 2000, max_level: 2999 } },
  { label: "3000 level", filter: { min_level: 3000, max_level: 3999 } },
  { label: "5000 level", filter: { min_level: 5000, max_level: 5999 } },
  { label: "AI specialization", filter: { specialization: "Artificial Intelligence" } },
  { label: "Software Engineering specialization", filter: { specialization: "Software Engineering" } },
  { label: "Cybersecurity specialization", filter: { specialization: "Information and Computation Assurance" } },
  { label: "Computer Systems specialization", filter: { specialization: "Computer Systems" } },
];

const blank = { sources: [], eligibility: null, streaming: false };

export function Chat() {
  const [messages, setMessages] = useState<Message[]>([]);
  const [input, setInput] = useState("");
  const [filter, setFilter] = useState(0);
  const end = useRef<HTMLDivElement>(null);
  const busy = messages.some((m) => m.streaming);

  useEffect(() => {
    if (messages.length) end.current?.scrollIntoView({ block: "end" });
  }, [messages]);

  async function ask(text: string) {
    const question = text.trim();
    if (!question || busy) return;
    setInput("");
    const id = crypto.randomUUID();
    const update = (change: (m: Message) => Partial<Message>) =>
      setMessages((all) => all.map((m) => (m.id === id ? { ...m, ...change(m) } : m)));
    const history = messages.filter((m) => m.content).map(({ role, content }) => ({ role, content }));
    setMessages((all) => [
      ...all,
      { ...blank, id: `${id}-question`, role: "user", content: question },
      { ...blank, id, role: "assistant", content: "", streaming: true },
    ]);
    try {
      for await (const event of streamChat({ message: question, history, filters: FILTERS[filter].filter })) {
        if (event.type === "sources") {
          update(() => ({ sources: event.sources, eligibility: event.eligibility, retrievalMs: event.retrieval_ms }));
        } else if (event.type === "token") update((m) => ({ content: m.content + event.content }));
        else if (event.type === "done") update(() => ({ result: event }));
        else update(() => ({ error: event.message }));
      }
    } catch {
      update(() => ({ error: "Can't reach the server. Check that the backend is running, then ask again." }));
    } finally {
      update(() => ({ streaming: false }));
    }
  }

  function onKeyDown(event: KeyboardEvent<HTMLTextAreaElement>) {
    if (event.key === "Enter" && !event.shiftKey) {
      event.preventDefault();
      ask(input);
    }
  }

  function onSubmit(event: FormEvent) {
    event.preventDefault();
    ask(input);
  }

  return (
    <section className="flex min-h-[70vh] flex-col" aria-label="Ask a question">
      <div className="flex-1 space-y-4 pb-6">
        {messages.length === 0 && (
          <div>
            <h2 className="text-2xl font-bold text-osu-charcoal">Ask about CSE courses and requirements</h2>
            <p className="mt-1 text-gray-700">Answers come from OSU&apos;s class listings and the BS CSE requirement pages.</p>
            <ul className="mt-5 divide-y divide-gray-300 border-y border-gray-300">
              {EXAMPLES.map((q) => (
                <li key={q}>
                  <button onClick={() => ask(q)} className="w-full py-3 text-left font-medium text-osu-scarlet hover:underline">
                    {q}
                  </button>
                </li>
              ))}
            </ul>
          </div>
        )}
        {messages.map((m) => <ChatMessage key={m.id} message={m} />)}
        <div ref={end} />
      </div>

      <form onSubmit={onSubmit} className="sticky bottom-0 border-t border-gray-300 bg-osu-gray-light py-3">
        <div className="mb-2 flex flex-wrap items-center gap-x-4 gap-y-2 text-sm">
          <label htmlFor="filter" className="flex items-center gap-2">
            Search in
            <select id="filter" value={filter} onChange={(e) => setFilter(Number(e.target.value))}
              className="rounded-md border border-gray-400 bg-white px-2 py-1.5">
              {FILTERS.map((f, i) => <option key={f.label} value={i}>{f.label}</option>)}
            </select>
          </label>
          {messages.length > 0 && !busy && (
            <button type="button" onClick={() => setMessages([])} className="text-osu-scarlet underline">Clear chat</button>
          )}
        </div>
        <div className="flex gap-2">
          <label htmlFor="question" className="sr-only">Your question</label>
          <textarea id="question" rows={1} maxLength={2000} value={input} onChange={(e) => setInput(e.target.value)}
            onKeyDown={onKeyDown} placeholder="What do I need before CSE 3902?"
            className="min-w-0 flex-1 resize-none rounded-md border border-gray-400 bg-white px-3 py-2.5 text-base" />
          <button disabled={!input.trim() || busy}
            className="rounded-md bg-osu-scarlet px-5 font-semibold text-white hover:bg-osu-scarlet-dark disabled:bg-gray-400">
            Ask
          </button>
        </div>
      </form>
    </section>
  );
}
