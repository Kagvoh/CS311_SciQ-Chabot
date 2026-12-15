"use client";

export default function SupportList({ support }) {
  if (!support || support.length === 0) return null;

  return (
    <details className="details-box">
      <summary>Bằng chứng truy xuất ({support.length} đoạn Support)</summary>
      <ul className="support-list">
        {support.map((item, idx) => (
          <li key={`${item.support_id}-${idx}`} className="support-item">
            <div className="support-head">
              <span>[{item.support_id}]</span>
              {typeof item.score === "number" && (
                <span>Điểm Rerank: {item.score.toFixed(3)}</span>
              )}
            </div>
            <p className="support-text">{item.text}</p>
          </li>
        ))}
      </ul>
    </details>
  );
}
