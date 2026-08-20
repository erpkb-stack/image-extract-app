import React, { useState } from "react";

function download(filename, content, mime) {
  const blob = new Blob([content], { type: mime });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = filename;
  a.click();
  URL.revokeObjectURL(url);
}

function toCSV(data) {
  if (!data || typeof data !== "object") return "";
  const entries = Object.entries(data);
  const rows = entries.map(([k, v]) => `"${k}","${String(v).replace(/"/g, '""')}"`);
  return ["key,value", ...rows].join("\n");
}

export default function ResultView({ result }) {
  const [tab, setTab] = useState("structured");
  if (!result) return null;

  const { structured_data, raw_text, server_used, used_fallback, retry_count, notes } =
    result;

  return (
    <div className="panel result">
      <div className="result__meta mono">
        <span>engine: {server_used || "—"}</span>
        {used_fallback && <span className="badge">fallback used</span>}
        {retry_count > 0 && <span>retries: {retry_count}</span>}
      </div>

      <div className="tabs">
        <button
          className={`tab ${tab === "structured" ? "tab--active" : ""}`}
          onClick={() => setTab("structured")}
        >
          structured JSON
        </button>
        <button
          className={`tab ${tab === "raw" ? "tab--active" : ""}`}
          onClick={() => setTab("raw")}
        >
          raw text
        </button>
      </div>

      {tab === "structured" ? (
        <pre className="code-block">
          {JSON.stringify(structured_data ?? {}, null, 2)}
        </pre>
      ) : (
        <pre className="code-block">{raw_text || "(empty)"}</pre>
      )}

      <div className="result__actions">
        <button
          className="btn btn--ghost"
          onClick={() =>
            download(
              "extraction.json",
              JSON.stringify(structured_data ?? {}, null, 2),
              "application/json"
            )
          }
        >
          download JSON
        </button>
        <button
          className="btn btn--ghost"
          onClick={() => download("extraction.csv", toCSV(structured_data), "text/csv")}
        >
          download CSV
        </button>
      </div>

      {notes?.length > 0 && (
        <ul className="result__notes mono">
          {notes.map((n, i) => (
            <li key={i}>· {n}</li>
          ))}
        </ul>
      )}
    </div>
  );
}
