import React from "react";
import ReactMarkdown from "react-markdown";
import { ChatMessage } from "../types";
import { CitationsDrawer } from "./CitationsDrawer";
import { User, Sparkles } from "lucide-react";

interface ChatMessageItemProps {
  message: ChatMessage;
}

export function ChatMessageItem({ message }: ChatMessageItemProps) {
  const isUser = message.role === "user";

  return (
    <div
      className={`flex w-full mb-6 ${
        isUser ? "justify-end" : "justify-start"
      } animate-fadeIn`}
    >
      <div className={`flex gap-3 max-w-3xl w-full ${isUser ? "flex-row-reverse" : "flex-row"}`}>
        {/* Avatar */}
        <div
          className={`flex-shrink-0 w-8 h-8 rounded-full flex items-center justify-center text-xs font-bold shadow-sm ${
            isUser
              ? "bg-osu-charcoal text-white"
              : "bg-osu-scarlet text-white ring-2 ring-red-100"
          }`}
        >
          {isUser ? <User className="w-4 h-4" /> : <Sparkles className="w-4 h-4" />}
        </div>

        {/* Message Bubble */}
        <div
          className={`flex-1 overflow-hidden rounded-2xl px-5 py-4 shadow-sm border ${
            isUser
              ? "bg-osu-charcoal text-white border-transparent"
              : "bg-white text-gray-900 border-gray-200"
          }`}
        >
          <div className="flex items-center justify-between text-[11px] mb-2 opacity-70">
            <span className="font-semibold">
              {isUser ? "You" : "OSU CSE Advisor"}
            </span>
            <span>{message.timestamp}</span>
          </div>

          <div
            className={`prose prose-sm max-w-none text-sm leading-relaxed ${
              isUser
                ? "prose-invert text-white [&_strong]:text-white [&_code]:text-red-200"
                : "text-gray-800 [&_strong]:text-gray-900 [&_code]:text-osu-scarlet [&_code]:bg-red-50 [&_code]:px-1.5 [&_code]:py-0.5 [&_code]:rounded"
            }`}
          >
            <ReactMarkdown>{message.content}</ReactMarkdown>
            {message.isStreaming && (
              <span className="inline-block w-2 h-4 ml-1 align-middle bg-osu-scarlet animate-pulse" />
            )}
          </div>

          {/* Source Citations */}
          {!isUser && message.citations && message.citations.length > 0 && (
            <CitationsDrawer citations={message.citations} />
          )}
        </div>
      </div>
    </div>
  );
}
