import { Eligibility } from "../types";

const STYLES = {
  eligible: { label: "You can take it", box: "border-green-700 bg-green-50", text: "text-green-900" },
  conditional: { label: "Your courses are enough, with conditions", box: "border-amber-600 bg-amber-50", text: "text-amber-900" },
  not_eligible: { label: "Not yet", box: "border-osu-scarlet bg-red-50", text: "text-osu-scarlet-dark" },
};

function List({ title, items }: { title: string; items: string[] }) {
  if (!items.length) return null;
  return (
    <div className="mt-2">
      <p className="font-semibold">{title}</p>
      <ul className="list-disc pl-5">
        {items.map((item) => <li key={item}>{item}</li>)}
      </ul>
    </div>
  );
}

export function Verdict({ result }: { result: Eligibility }) {
  const style = STYLES[result.status];
  return (
    <section className={`rounded-lg border-2 p-4 text-sm text-gray-900 ${style.box}`}>
      <p className={`text-base font-bold ${style.text}`}>{result.blocked.length ? "You can't take this one" : style.label}</p>
      <p className="font-medium">{result.course}: {result.title}</p>
      <List title="Why" items={result.blocked} />
      <List title="Still needed" items={result.missing} />
      <List title={result.status === "eligible" ? "Keep in mind" : "Confirm first"} items={result.conditions} />
      <p className="mt-3 border-t border-black/10 pt-2 text-gray-700">
        OSU&apos;s wording: {result.prereq_text || "no prerequisites listed."}
      </p>
    </section>
  );
}
