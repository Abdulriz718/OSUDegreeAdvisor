"use client";

import React, { useState, useRef, useEffect } from "react";
import { ChatMessage, CourseFilter } from "../types";
import { ChatMessageItem } from "./ChatMessageItem";
import { streamChatMessage } from "../lib/api";
import { Send, Sparkles, RefreshCw, AlertCircle, ArrowRight } from "lucide-react";

interface ChatBoxProps {
  activeFilter: CourseFilter;
}

const SAMPLE_QUESTIONS = [
  {
    category: "Prerequisites",
    text: "What do I need before I can take CSE 3902?",
    desc: "Interactive Systems Junior Project prereqs & corequisites",
  },
  {
    category: "Specializations",
    text: "Which electives count toward the AI specialization?",
    desc: "Machine learning, AI techniques & capstone options",
  },
  {
    category: "Capstones",
    text: "What are the prerequisites for the software capstone CSE 5911?",
    desc: "Senior design requirements, ethics & writing course rules",
  },
  {
    category: "Projects",
    text: "What is the difference between CSE 3901 and CSE 3902?",
    desc: "Web Applications vs Interactive Systems / Game development",
  },
];

export function ChatBox({ activeFilter }: ChatBoxProps) {
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [input, setInput] = useState("");
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const messagesEndRef = useRef<HTMLDivElement>(null);
  const textareaRef = useRef<HTMLTextAreaElement>(null);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages]);

  const handleSubmit = async (textToSend?: string) => {
    const query = (textToSend || input).trim();
    if (!query || isLoading) return;

    setError(null);
    setInput("");

    const timestamp = new Date().toLocaleTimeString([], {
      hour: "2-digit",
      minute: "2-digit",
    });

    const userMessage: ChatMessage = {
      id: `user-${Date.now()}`,
      role: "user",
      content: query,
      timestamp,
    };

    const assistantId = `assistant-${Date.now()}`;
    const assistantMessage: ChatMessage = {
      id: assistantId,
      role: "assistant",
      content: "",
      citations: [],
      timestamp,
      isStreaming: true,
    };

    setMessages((prev) => [...prev, userMessage, assistantMessage]);
    setIsLoading(true);

    try {
      const history = messages.map((m) => ({
        role: m.role,
        content: m.content,
      }));

      await streamChatMessage(
        {
          message: query,
          history,
          filters: activeFilter,
        },
        (chunk) => {
          setMessages((prev) =>
            prev.map((m) =>
              m.id === assistantId
                ? { ...m, content: m.content + chunk, isStreaming: true }
                : m
            )
          );
        },
        (citations) => {
          setMessages((prev) =>
            prev.map((m) =>
              m.id === assistantId ? { ...m, citations, isStreaming: false } : m
            )
          );
        }
      );
    } catch (err: any) {
      console.error("Chat error:", err);
      setError(err.message || "Failed to communicate with advisor backend");
      setMessages((prev) =>
        prev.map((m) =>
          m.id === assistantId
            ? {
                ...m,
                content:
                  "An error occurred while retrieving course advisory information. Please verify the backend is running.",
                isStreaming: false,
              }
            : m
        )
      );
    } finally {
      setIsLoading(false);
      setMessages((prev) =>
        prev.map((m) =>
          m.id === assistantId ? { ...m, isStreaming: false } : m
        )
      );
    }
  };

  const handleKeyDown = (e: React.KeyboardEvent<HTMLTextAreaElement>) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      handleSubmit();
    }
  };

  const clearChat = () => {
    setMessages([]);
    setError(null);
  };

  return (
    <div className="flex flex-col flex-1 h-[calc(100vh-120px)] max-w-5xl mx-auto w-full px-4 sm:px-6">
      {/* Scrollable Messages Area */}
      <div className="flex-1 overflow-y-auto py-6 space-y-4">
        {messages.length === 0 ? (
          <div className="flex flex-col items-center justify-center min-h-[50vh] text-center px-4">
            <div className="w-14 h-14 rounded-2xl bg-red-50 border border-red-100 flex items-center justify-center text-osu-scarlet mb-4 shadow-sm">
              <Sparkles className="w-7 h-7" />
            </div>

            <h2 className="text-xl sm:text-2xl font-bold text-osu-charcoal">
              Welcome to the OSU CSE Degree Advisor
            </h2>
            <p className="mt-2 text-sm text-gray-600 max-w-md">
              Ask natural-language questions about Ohio State CSE prerequisites, degree tracks, and technical electives with verified citations from official catalogs.
            </p>

            {/* Suggested Question Cards */}
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 mt-8 w-full max-w-2xl">
              {SAMPLE_QUESTIONS.map((q, idx) => (
                <button
                  key={idx}
                  onClick={() => handleSubmit(q.text)}
                  className="flex flex-col text-left p-3.5 rounded-xl border border-gray-200 bg-white hover:border-osu-scarlet hover:shadow-md transition-all group"
                >
                  <div className="flex items-center justify-between text-[11px] font-semibold uppercase text-osu-scarlet mb-1">
                    <span>{q.category}</span>
                    <ArrowRight className="w-3.5 h-3.5 text-gray-400 group-hover:text-osu-scarlet group-hover:translate-x-0.5 transition-all" />
                  </div>
                  <span className="text-xs font-medium text-gray-900 group-hover:text-osu-scarlet transition-colors">
                    {q.text}
                  </span>
                  <span className="text-[11px] text-gray-500 mt-1">
                    {q.desc}
                  </span>
                </button>
              ))}
            </div>
          </div>
        ) : (
          messages.map((msg) => <ChatMessageItem key={msg.id} message={msg} />)
        )}

        {error && (
          <div className="flex items-center space-x-2 p-3 text-xs text-red-700 bg-red-50 border border-red-200 rounded-lg">
            <AlertCircle className="w-4 h-4 flex-shrink-0" />
            <span>{error}</span>
          </div>
        )}

        <div ref={messagesEndRef} />
      </div>

      {/* Input Box Footer */}
      <div className="py-4 border-t border-gray-200 bg-gradient-to-t from-white via-white to-transparent">
        <div className="flex items-center justify-between mb-2 px-1">
          <div className="text-[11px] text-gray-500">
            Answers are grounded in official OSU course catalogs & degree checklists.
          </div>
          {messages.length > 0 && (
            <button
              onClick={clearChat}
              className="inline-flex items-center space-x-1 text-[11px] text-gray-500 hover:text-osu-scarlet transition-colors"
            >
              <RefreshCw className="w-3 h-3" />
              <span>Reset Chat</span>
            </button>
          )}
        </div>

        <div className="relative flex items-center rounded-2xl border border-gray-300 bg-white shadow-sm focus-within:border-osu-scarlet focus-within:ring-2 focus-within:ring-red-100 transition-all">
          <textarea
            ref={textareaRef}
            rows={1}
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={handleKeyDown}
            placeholder="Ask about prerequisites, electives, or degree requirements... (e.g. 'what do I need before CSE 3902')"
            className="flex-1 max-h-32 min-h-[50px] resize-none bg-transparent px-4 py-3.5 text-sm text-gray-900 placeholder-gray-400 focus:outline-none"
          />

          <button
            onClick={() => handleSubmit()}
            disabled={!input.trim() || isLoading}
            className={`mr-2.5 p-2 rounded-xl text-white transition-all ${
              input.trim() && !isLoading
                ? "bg-osu-scarlet hover:bg-osu-scarlet-dark shadow-sm"
                : "bg-gray-200 text-gray-400 cursor-not-allowed"
            }`}
          >
            {isLoading ? (
              <RefreshCw className="w-4 h-4 animate-spin text-white" />
            ) : (
              <Send className="w-4 h-4" />
            )}
          </button>
        </div>
      </div>
    </div>
  );
}
