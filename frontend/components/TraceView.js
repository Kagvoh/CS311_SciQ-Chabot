"use client";

export default function TraceView({ trace }) {
  if (!trace || trace.length === 0) return null;

  return (
    <details className="details-box">
      <summary>Quá trình kiểm chứng NLI ({trace.length} vòng)</summary>
      <ul className="trace-list">
        {trace.map((step) => (
          <li key={step.iteration} className="trace-item">
            <div>
              <strong>Vòng {step.iteration}:</strong> Truy vấn: <code>{step.query}</code> → NLI:{" "}
              <strong>{step.label}</strong>
              {step.answer ? ` (Dự đoán: ${step.answer})` : ""}
            </div>
          </li>
        ))}
      </ul>
    </details>
  );
}
