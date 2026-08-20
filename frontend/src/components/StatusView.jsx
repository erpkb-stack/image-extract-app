import React from "react";

const STEPS = ["queued", "running", "done"];

export default function StatusView({ status, error }) {
  if (error) {
    return (
      <div className="panel status status--error">
        <p className="status__title">extraction failed</p>
        <p className="mono status__detail">{error}</p>
      </div>
    );
  }

  const activeIndex = status === "failed" ? -1 : STEPS.indexOf(status);

  return (
    <div className="panel status">
      <div className="status__track">
        {STEPS.map((step, i) => (
          <div
            key={step}
            className={`status__step ${i <= activeIndex ? "status__step--active" : ""}`}
          >
            <span className="status__dot" />
            <span className="mono">{step}</span>
          </div>
        ))}
      </div>
    </div>
  );
}
