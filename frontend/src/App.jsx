import React, { useCallback, useEffect, useRef, useState } from "react";
import UploadZone from "./components/UploadZone.jsx";
import StatusView from "./components/StatusView.jsx";
import ResultView from "./components/ResultView.jsx";
import { submitExtraction, getStatus, getResult } from "./api.js";

export default function App() {
  const [jobId, setJobId] = useState(null);
  const [status, setStatus] = useState(null);
  const [error, setError] = useState(null);
  const [result, setResult] = useState(null);
  const pollRef = useRef(null);

  const stopPolling = useCallback(() => {
    if (pollRef.current) {
      clearInterval(pollRef.current);
      pollRef.current = null;
    }
  }, []);

  const handleSubmit = async (file, schemaHint) => {
    setError(null);
    setResult(null);
    setStatus("queued");
    try {
      const { job_id } = await submitExtraction(file, schemaHint);
      setJobId(job_id);
    } catch (e) {
      setError(e.message);
      setStatus(null);
    }
  };

  useEffect(() => {
    if (!jobId) return;

    pollRef.current = setInterval(async () => {
      try {
        const s = await getStatus(jobId);
        setStatus(s.status);

        if (s.status === "done" || s.status === "failed") {
          stopPolling();
          const r = await getResult(jobId);
          if (s.status === "failed") {
            setError(r.error || "extraction failed");
          } else {
            setResult(r.result);
          }
        }
      } catch (e) {
        setError(e.message);
        stopPolling();
      }
    }, 1200);

    return stopPolling;
  }, [jobId, stopPolling]);

  const running = status === "queued" || status === "running";

  return (
    <div className="app">
      <header className="app__header">
        <div className="app__brand">
          <span className="app__mark">◧</span>
          <div>
            <h1>Extract</h1>
            <p className="app__tagline">multi-agent image → structured text</p>
          </div>
        </div>
      </header>

      <main className="app__main">
        <UploadZone onSubmit={handleSubmit} disabled={running} />

        {error && !running && (
          <div className="panel status status--error">
            <p className="status__title">something went wrong</p>
            <p className="mono status__detail">{error}</p>
          </div>
        )}

        {status && !error && <StatusView status={status} error={null} />}

        {result && <ResultView result={result} />}
      </main>
    </div>
  );
}
