"use client";

import { useState } from "react";
import SupportList from "./SupportList";
import TraceView from "./TraceView";

export default function MessageBubble({ msg }) {
  const [copied, setCopied] = useState(false);

  if (msg.role === "user") {
    return (
      <div className="message-row user">
        <div className="bubble user">
          <div className="user-question-text">{msg.question}</div>
          {msg.options && msg.options.length === 4 && (
            <div className="user-options-grid">
              {msg.options.map((opt, idx) => (
                <div key={idx} className="user-option-chip">
                  <span className="user-option-letter">{"ABCD"[idx]}</span>
                  <span>{opt}</span>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    );
  }

  if (msg.role === "error") {
    return (
      <div className="message-row assistant">
        <div className="assistant-turn">
          <div className="assistant-avatar error-avatar" aria-hidden="true">
            !
          </div>
          <div className="bubble error">{msg.error}</div>
        </div>
      </div>
    );
  }

  const totalTokens =
    (msg.tokens?.input_tokens || 0) + (msg.tokens?.output_tokens || 0);

  async function handleCopy() {
    const text = msg.refused
      ? msg.message || ""
      : [
          msg.answer ? `Trả lời: ${msg.answer}` : "",
          msg.explanation ? `Giải thích: ${msg.explanation}` : "",
        ]
          .filter(Boolean)
          .join("\n");
    if (!text) return;
    try {
      await navigator.clipboard.writeText(text);
      setCopied(true);
      setTimeout(() => setCopied(false), 1800);
    } catch {
      // Bỏ qua nếu trình duyệt chặn clipboard
    }
  }

  return (
    <div className="message-row assistant">
      <div className="assistant-turn">
        <div className="assistant-avatar" aria-hidden="true">
          <img src="/logo-mark.png" alt="" width={28} height={28} />
        </div>

        <div className="bubble assistant">
          <div className="bubble-top-bar">
            <div className="badge-row">
              {msg.refused ? (
                <span className="pill pill-refused">⚠ Từ chối (thiếu bằng chứng)</span>
              ) : (
                <span className="pill pill-verified">✓ Đã kiểm chứng NLI</span>
              )}
              <span className="pill pill-mode">
                {msg.mode === "mc" ? "Trắc nghiệm" : "Chỉ câu hỏi"}
              </span>
            </div>

            <button
              type="button"
              className={`copy-btn ${copied ? "copied" : ""}`}
              onClick={handleCopy}
              title="Sao chép câu trả lời"
            >
              {copied ? "Đã chép ✓" : "Sao chép"}
            </button>
          </div>

          {msg.refused ? (
            <p className="refusal-box">{msg.message}</p>
          ) : (
            <div className="answer-body">
              <div className="answer-highlight">
                <span className="answer-label">Trả lời</span>
                <p className="answer-title">{msg.answer}</p>
              </div>
              {msg.explanation && (
                <p className="answer-explanation">{msg.explanation}</p>
              )}
            </div>
          )}

          <SupportList support={msg.support} />
          <TraceView trace={msg.trace} />

          <div className="meta-footer">
            <span className="meta-chip">Số vòng: {msg.n_loops}</span>
            <span className="meta-chip">
              Thời gian:{" "}
              {typeof msg.latency_s === "number"
                ? `${msg.latency_s.toFixed(2)}s`
                : "—"}
            </span>
            <span className="meta-chip">Tokens: {totalTokens}</span>
          </div>
        </div>
      </div>
    </div>
  );
}
