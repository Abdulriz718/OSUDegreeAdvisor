"use client";

import { FormEvent, useEffect, useState } from "react";
import { checkEligibility, getCourses } from "../lib/api";
import { CourseSummary, Eligibility } from "../types";
import { Verdict } from "./Verdict";

const MAJORS = ["CSE", "CIS", "ECE", "Data Analytics", "Math"];
const STORAGE_KEY = "advisor.transcript";

/**
 * "2221, Math 1151 and 2568, 2231" -> CSE 2221, Math 1151, Math 2568, CSE 2231.
 * A bare number is a CSE course if CSE offers it; otherwise it keeps the last subject.
 */
function parseCourseList(text: string, cseCourses: Set<string>): string[] {
  let subject = "CSE";
  return Array.from(text.matchAll(/(?:([A-Za-z]+)[\s-]*)?(\d{4}(?:\.\d{2})?[Hh]?)/g), ([, word, number]) => {
    if (word && !/^(and|or)$/i.test(word)) subject = word;
    else if (cseCourses.has(`CSE ${number.toUpperCase()}`)) subject = "CSE";
    return `${subject} ${number}`;
  });
}

export function EligibilityPanel() {
  const [courses, setCourses] = useState<CourseSummary[]>([]);
  const [target, setTarget] = useState("");
  const [completed, setCompleted] = useState("");
  const [inProgress, setInProgress] = useState("");
  const [major, setMajor] = useState("CSE");
  const [result, setResult] = useState<Eligibility | null>(null);
  const [error, setError] = useState("");

  useEffect(() => {
    getCourses().then(setCourses, () => undefined);
    try {
      const saved = JSON.parse(localStorage.getItem(STORAGE_KEY) ?? "{}");
      setCompleted(saved.completed ?? "");
      setInProgress(saved.inProgress ?? "");
      setMajor(saved.major ?? "CSE");
    } catch {
      localStorage.removeItem(STORAGE_KEY);
    }
  }, []);

  async function submit(event: FormEvent) {
    event.preventDefault();
    setError("");
    try {
      const known = new Set(courses.map((c) => c.code));
      localStorage.setItem(STORAGE_KEY, JSON.stringify({ completed, inProgress, major }));
      setResult(await checkEligibility({
        course: target,
        completed: parseCourseList(completed, known),
        in_progress: parseCourseList(inProgress, known),
        major: major || null,
      }));
    } catch (err) {
      setResult(null);
      setError(err instanceof Error && err.message !== "Failed to fetch" ? err.message : "Can't reach the server.");
    }
  }

  const input = "mt-1 w-full rounded-md border border-gray-400 bg-white px-3 py-2 text-base text-gray-900";
  return (
    <aside className="space-y-4">
      <form onSubmit={submit} className="space-y-3 rounded-lg border border-gray-300 bg-white p-4">
        <h2 className="text-lg font-bold text-osu-charcoal">Can I take it?</h2>
        <label className="block text-sm font-medium" htmlFor="target">
          Course you want
          <input id="target" className={input} list="courses" required placeholder="CSE 3901"
            value={target} onChange={(e) => setTarget(e.target.value)} />
          <datalist id="courses">
            {courses.map((c) => <option key={c.code} value={c.code}>{c.title}</option>)}
          </datalist>
        </label>
        <label className="block text-sm font-medium" htmlFor="completed">
          Courses you&apos;ve finished
          <textarea id="completed" className={input} rows={3} placeholder="CSE 2221, 2231, 2321, Math 1151"
            value={completed} onChange={(e) => setCompleted(e.target.value)} />
        </label>
        <label className="block text-sm font-medium" htmlFor="in-progress">
          Taking now or at the same time
          <input id="in-progress" className={input} placeholder="CSE 2421"
            value={inProgress} onChange={(e) => setInProgress(e.target.value)} />
        </label>
        <label className="block text-sm font-medium" htmlFor="major">
          Major
          <select id="major" className={input} value={major} onChange={(e) => setMajor(e.target.value)}>
            {MAJORS.map((m) => <option key={m}>{m}</option>)}
            <option value="">Other or undecided</option>
          </select>
        </label>
        <button className="w-full rounded-md bg-osu-scarlet px-4 py-2.5 font-semibold text-white hover:bg-osu-scarlet-dark">
          Check prerequisites
        </button>
      </form>
      <div aria-live="polite">
        {error && <p className="rounded-lg border border-red-300 bg-red-50 p-3 text-sm text-red-900">{error}</p>}
        {result && <Verdict result={result} />}
      </div>
    </aside>
  );
}
