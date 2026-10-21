import React from "react";
import { Citation } from "../types";
import { ExternalLink, BookCheck, FileText, Bookmark } from "lucide-react";

interface CitationsDrawerProps {
  citations: Citation[];
  onClose?: () => void;
}

export function CitationsDrawer({ citations }: CitationsDrawerProps) {
  if (!citations || citations.length === 0) return null;

  return (
    <div className="mt-4 pt-3 border-t border-gray-100">
      <div className="flex items-center space-x-2 text-xs font-semibold text-gray-700 uppercase tracking-wider mb-2.5">
        <Bookmark className="w-3.5 h-3.5 text-osu-scarlet" />
        <span>Grounded Sources & Citations ({citations.length})</span>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-2.5">
        {citations.map((cite, idx) => {
          const isCatalog = cite.source_type === "course_catalog";
          return (
            <div
              key={idx}
              className="group p-3 rounded-lg border border-gray-200/80 bg-gray-50/60 hover:bg-white hover:border-osu-scarlet/40 hover:shadow-sm transition-all duration-150 flex flex-col justify-between text-left"
            >
              <div>
                <div className="flex items-center justify-between gap-2 mb-1.5">
                  <div className="flex items-center space-x-1.5">
                    {isCatalog ? (
                      <span className="inline-flex items-center px-2 py-0.5 rounded text-[11px] font-semibold bg-red-100 text-osu-scarlet">
                        <BookCheck className="w-3 h-3 mr-1" />
                        {cite.course_code || "Catalog"}
                      </span>
                    ) : (
                      <span className="inline-flex items-center px-2 py-0.5 rounded text-[11px] font-semibold bg-blue-100 text-blue-800">
                        <FileText className="w-3 h-3 mr-1" />
                        Degree Checklist
                      </span>
                    )}
                  </div>

                  {cite.url && (
                    <a
                      href={cite.url}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="text-gray-400 group-hover:text-osu-scarlet transition-colors"
                      title="View Official OSU Source"
                    >
                      <ExternalLink className="w-3.5 h-3.5" />
                    </a>
                  )}
                </div>

                <h4 className="text-xs font-semibold text-gray-900 line-clamp-1 group-hover:text-osu-scarlet transition-colors">
                  {cite.title}
                </h4>

                <p className="mt-1 text-xs text-gray-600 line-clamp-3 leading-relaxed font-mono text-[11px] bg-white/70 p-1.5 rounded border border-gray-100">
                  {cite.snippet}
                </p>
              </div>

              {cite.url && (
                <div className="mt-2 pt-1 border-t border-gray-100/80 text-[10px] text-gray-500 flex items-center justify-between">
                  <span className="truncate max-w-[200px]">
                    {cite.url.replace(/^https?:\/\//, "")}
                  </span>
                  <span className="text-osu-scarlet font-medium group-hover:underline">
                    Read Document &rarr;
                  </span>
                </div>
              )}
            </div>
          );
        })}
      </div>
    </div>
  );
}
