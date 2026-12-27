import ReactMarkdown from "react-markdown";
import { Message, Source } from "../types";
import { Verdict } from "./Verdict";

/** Turn [1] into a link to source 1. */
function linkCitations(text: string, sources: Source[]): string {
  return text.replace(/\[(\d+)\]/g, (match, n) => {
    const source = sources.find((s) => s.number === Number(n));
    return source ? `[\\[${n}\\]](${source.url})` : match;
  });
}

function Sources({ message }: { message: Message }) {
  const cited = message.result?.cited ?? [];
  const shown = message.sources.filter((s) => cited.includes(s.number));
  if (!shown.length) return null;
  return (
    <div className="mt-4 border-t border-gray-200 pt-3 text-sm">
      <p className="font-semibold text-gray-700">Sources</p>
      <ul className="mt-1 space-y-1">
        {shown.map((s) => (
          <li key={s.number}>
            <details>
              <summary className="cursor-pointer text-gray-800">[{s.number}] {s.title}</summary>
              <p className="my-2 whitespace-pre-line rounded bg-gray-100 p-3 text-gray-700">{s.snippet}</p>
              <a className="font-medium text-osu-scarlet underline" href={s.url} target="_blank" rel="noreferrer">
                {s.kind === "course" ? "Open in OSU class search" : "Open the official requirements page"}
              </a>
            </details>
          </li>
        ))}
      </ul>
    </div>
  );
}

function Timing({ message }: { message: Message }) {
  const { result, retrievalMs } = message;
  if (!result) return null;
  const parts = [`Search ${retrievalMs} ms`];
  if (result.first_token_ms !== null) parts.push(`first word ${(result.first_token_ms / 1000).toFixed(1)} s`);
  parts.push(result.mode === "llm" ? "written by the language model" : "straight from the catalog");
  return <p className="mt-3 text-xs text-gray-600">{result.notice ? `${result.notice} ` : ""}{parts.join(" · ")}</p>;
}

export function ChatMessage({ message }: { message: Message }) {
  if (message.role === "user") {
    return <p className="ml-auto w-fit max-w-[85%] whitespace-pre-wrap rounded-lg bg-osu-charcoal px-4 py-3 text-white">{message.content}</p>;
  }
  // Catalog text already spells out the verdict, so the card would repeat it.
  const showVerdict = message.eligibility && message.result?.mode !== "catalog";
  return (
    <article className="rounded-lg border border-gray-300 bg-white p-4 sm:p-5">
      {showVerdict && <div className="mb-4"><Verdict result={message.eligibility!} /></div>}
      <div className="answer">
        <ReactMarkdown components={{ a: (props) => <a {...props} target="_blank" rel="noreferrer" /> }}>
          {linkCitations(message.content, message.sources)}
        </ReactMarkdown>
      </div>
      {message.streaming && !message.content && <p className="text-gray-600">Looking through the catalog…</p>}
      {message.error && <p role="alert" className="text-red-800">{message.error}</p>}
      <Sources message={message} />
      <Timing message={message} />
    </article>
  );
}
