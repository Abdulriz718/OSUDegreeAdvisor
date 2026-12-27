"use client";

import { useEffect, useState } from "react";
import { getHealth } from "../lib/api";
import { Health } from "../types";

export function Header() {
  const [health, setHealth] = useState<Health | null>();

  useEffect(() => {
    getHealth().then(setHealth, () => setHealth(null));
  }, []);

  return (
    <header className="bg-osu-scarlet text-white">
      <div className="mx-auto flex max-w-7xl flex-wrap items-baseline justify-between gap-x-6 gap-y-1 px-4 py-3 sm:px-6">
        <h1 className="text-xl font-bold">OSU CSE Degree Advisor</h1>
        <p className="text-sm text-white/90" aria-live="polite">
          {health === undefined && "Connecting…"}
          {health === null && "Can't reach the server. Is the backend running on port 8000?"}
          {health && `${health.courses} current CSE courses. Unofficial student project.`}
        </p>
      </div>
    </header>
  );
}
