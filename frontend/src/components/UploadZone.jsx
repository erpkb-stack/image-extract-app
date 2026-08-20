import React, { useCallback, useState } from "react";

const SCHEMAS = [
  { value: "generic_kv", label: "Generic key/value" },
  { value: "invoice", label: "Invoice" },
  { value: "id_card", label: "ID card" },
  { value: "freeform", label: "Freeform text" },
];

export default function UploadZone({ onSubmit, disabled }) {
  const [dragOver, setDragOver] = useState(false);
  const [file, setFile] = useState(null);
  const [schemaHint, setSchemaHint] = useState("generic_kv");

  const handleDrop = useCallback((e) => {
    e.preventDefault();
    setDragOver(false);
    const dropped = e.dataTransfer.files?.[0];
    if (dropped) setFile(dropped);
  }, []);

  const handleSubmit = () => {
    if (file) onSubmit(file, schemaHint);
  };

  return (
    <div className="panel">
      <div
        className={`dropzone ${dragOver ? "dropzone--active" : ""}`}
        onDragOver={(e) => {
          e.preventDefault();
          setDragOver(true);
        }}
        onDragLeave={() => setDragOver(false)}
        onDrop={handleDrop}
      >
        {file ? (
          <div className="dropzone__file">
            <span className="mono">{file.name}</span>
            <button className="link-btn" onClick={() => setFile(null)}>
              remove
            </button>
          </div>
        ) : (
          <>
            <p className="dropzone__title">Drop an image here</p>
            <p className="dropzone__sub">or</p>
            <label className="btn btn--ghost">
              browse files
              <input
                type="file"
                accept="image/*"
                hidden
                onChange={(e) => setFile(e.target.files?.[0] ?? null)}
              />
            </label>
          </>
        )}
      </div>

      <div className="field-row">
        <label className="field-label" htmlFor="schema">
          target schema
        </label>
        <select
          id="schema"
          value={schemaHint}
          onChange={(e) => setSchemaHint(e.target.value)}
        >
          {SCHEMAS.map((s) => (
            <option key={s.value} value={s.value}>
              {s.label}
            </option>
          ))}
        </select>
      </div>

      <button
        className="btn btn--primary"
        disabled={!file || disabled}
        onClick={handleSubmit}
      >
        {disabled ? "extracting…" : "extract text"}
      </button>
    </div>
  );
}
