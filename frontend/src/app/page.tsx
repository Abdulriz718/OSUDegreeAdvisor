"use client";

import React, { useState } from "react";
import { Header } from "../components/Header";
import { CourseFilterBar } from "../components/CourseFilterBar";
import { ChatBox } from "../components/ChatBox";
import { CourseFilter } from "../types";

export default function Home() {
  const [activeFilter, setActiveFilter] = useState<CourseFilter>({});

  return (
    <main className="flex flex-col min-h-screen bg-slate-50">
      <Header />
      <CourseFilterBar
        activeFilter={activeFilter}
        onSelectFilter={setActiveFilter}
      />
      <div className="flex-1 flex flex-col">
        <ChatBox activeFilter={activeFilter} />
      </div>
    </main>
  );
}
