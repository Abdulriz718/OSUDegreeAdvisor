import React from "react";
import { GraduationCap, BookOpen, ExternalLink } from "lucide-react";

export function Header() {
  return (
    <header className="sticky top-0 z-40 w-full border-b border-gray-200 bg-white/95 backdrop-blur">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        <div className="flex items-center justify-between h-16">
          {/* Logo and Brand */}
          <div className="flex items-center space-x-3">
            <div className="w-10 h-10 rounded-lg bg-osu-scarlet flex items-center justify-center text-white font-bold shadow-sm">
              <GraduationCap className="w-6 h-6" />
            </div>
            <div>
              <div className="flex items-center space-x-2">
                <span className="text-xs uppercase tracking-wider font-semibold text-osu-scarlet">
                  The Ohio State University
                </span>
                <span className="text-xs px-2 py-0.5 rounded-full bg-gray-100 text-gray-700 font-medium">
                  CSE
                </span>
              </div>
              <h1 className="text-lg font-bold text-osu-charcoal leading-tight">
                Degree & Course Advisor
              </h1>
            </div>
          </div>

          {/* Quick Links */}
          <div className="flex items-center space-x-4">
            <a
              href="https://cse.osu.edu/courses"
              target="_blank"
              rel="noopener noreferrer"
              className="hidden sm:inline-flex items-center space-x-1.5 text-xs text-gray-600 hover:text-osu-scarlet transition-colors font-medium"
            >
              <BookOpen className="w-3.5 h-3.5" />
              <span>OSU Course Catalog</span>
              <ExternalLink className="w-3 h-3 text-gray-400" />
            </a>

            <div className="flex items-center space-x-1.5 px-3 py-1 rounded-full bg-green-50 border border-green-200 text-green-700 text-xs font-medium">
              <span className="w-2 h-2 rounded-full bg-green-500 animate-pulse" />
              <span>RAG Engine Online</span>
            </div>
          </div>
        </div>
      </div>
    </header>
  );
}
