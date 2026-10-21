import React from "react";
import { CourseFilter } from "../types";
import { Filter, Layers } from "lucide-react";

interface FilterOption {
  label: string;
  filter: CourseFilter;
  badge?: string;
}

const FILTER_PRESETS: FilterOption[] = [
  { label: "All CSE Courses", filter: {} },
  { label: "2000-Level Core", filter: { min_level: 2000, max_level: 2999 }, badge: "Core" },
  { label: "3000-Level Projects", filter: { min_level: 3000, max_level: 3999 }, badge: "390X" },
  { label: "AI Specialization", filter: { specialization: "Artificial Intelligence" }, badge: "Track" },
  { label: "Software Engineering", filter: { specialization: "Software Engineering" }, badge: "Track" },
  { label: "5000-Level Capstones", filter: { min_level: 5900, max_level: 5999 }, badge: "Capstone" },
];

interface CourseFilterBarProps {
  activeFilter: CourseFilter;
  onSelectFilter: (filter: CourseFilter) => void;
}

export function CourseFilterBar({ activeFilter, onSelectFilter }: CourseFilterBarProps) {
  const isMatch = (preset: CourseFilter) => {
    return (
      preset.min_level === activeFilter.min_level &&
      preset.max_level === activeFilter.max_level &&
      preset.specialization === activeFilter.specialization
    );
  };

  return (
    <div className="py-2.5 px-4 bg-white border-b border-gray-200">
      <div className="max-w-7xl mx-auto flex items-center justify-between gap-3 overflow-x-auto no-scrollbar">
        <div className="flex items-center space-x-1.5 text-xs font-semibold text-gray-500 whitespace-nowrap">
          <Layers className="w-3.5 h-3.5 text-osu-scarlet" />
          <span>Curriculum Filters:</span>
        </div>

        <div className="flex items-center space-x-2">
          {FILTER_PRESETS.map((preset, idx) => {
            const active = isMatch(preset.filter);
            return (
              <button
                key={idx}
                onClick={() => onSelectFilter(preset.filter)}
                className={`inline-flex items-center space-x-1.5 px-3 py-1 rounded-full text-xs font-medium transition-all whitespace-nowrap ${
                  active
                    ? "bg-osu-scarlet text-white shadow-xs"
                    : "bg-gray-100 text-gray-700 hover:bg-gray-200"
                }`}
              >
                <span>{preset.label}</span>
                {preset.badge && (
                  <span
                    className={`text-[10px] px-1.5 py-0.2 rounded-full ${
                      active ? "bg-white/20 text-white" : "bg-white text-gray-500"
                    }`}
                  >
                    {preset.badge}
                  </span>
                )}
              </button>
            );
          })}
        </div>
      </div>
    </div>
  );
}
