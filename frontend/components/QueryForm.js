"use client";

import { useEffect } from "react";

const LETTERS = ["A", "B", "C", "D"];

export default function QueryForm({
  inputText,
  setInputText,
  parsed,
  forceQa,
  setForceQa,
  loading,
  disabled,
  onSubmit,
  textareaRef,
}) {
  const questionTooLong = parsed.question.length > 1000;
  const blockedPartial = parsed.partialMc && !forceQa;
  const canSubmit =
    !loading &&
    !disabled &&
    Boolean(parsed.question) &&
    !questionTooLong &&
    !blockedPartial;

  useEffect(() => {
    const el = textareaRef?.current;
    if (!el) return;
    el.style.height = "auto";
    el.style.height = `${Math.min(el.scrollHeight, 200)}px`;
  }, [inputText, textareaRef]);

  function handleChange(e) {
    setInputText(e.target.value);
    if (forceQa) setForceQa(false);
  }

  function handleFormSubmit(e) {
    e.preventDefault();
    if (canSubmit) onSubmit();
  }

  function handleKeyDown(e) {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      if (canSubmit) onSubmit();
    }
  }

  function handleInsertTemplate() {
    const base = inputText.trimEnd();
    const template = base
      ? `${base}\nA. \nB. \nC. \nD. `
      : "Câu hỏi khoa học của bạn...\nA. \nB. \nC. \nD. ";
    setInputText(template);
    if (forceQa) setForceQa(false);
    setTimeout(() => {
      const el = textareaRef?.current;
      if (el) {
        el.focus();
        const pos = base ? base.length + 4 : 0;
        el.setSelectionRange(pos, pos);
      }
    }, 0);
  }

  return (
    <form className="gemini-prompt-form" onSubmit={handleFormSubmit}>
      <div className="gemini-prompt-box">
        <textarea
          ref={textareaRef}
          rows={1}
          className="gemini-textarea"
          placeholder="Nhập câu hỏi khoa học, hoặc dán câu hỏi kèm 4 đáp án A. B. C. D. (Enter để gửi, Shift+Enter xuống dòng)..."
          value={inputText}
          onChange={handleChange}
          onKeyDown={handleKeyDown}
          disabled={loading}
          maxLength={2500}
        />

        {parsed.mode === "mc" && parsed.options && (
          <div className="detected-options-row" aria-label="4 đáp án đã nhận diện">
            {parsed.options.map((opt, idx) => (
              <span key={LETTERS[idx]} className="detected-opt-chip">
                <strong>{LETTERS[idx]}.</strong> {opt}
              </span>
            ))}
          </div>
        )}

        <div className="gemini-prompt-toolbar">
          <div className="prompt-status-group">
            {parsed.mode === "mc" ? (
              <span className="detect-pill detect-mc">
                <span>Tự động nhận diện: Trắc nghiệm 4 đáp án</span>
              </span>
            ) : blockedPartial ? (
              <span className="detect-pill detect-warn">
                <span>⚠ Đã nhận {parsed.detectedCount}/4 đáp án A–D</span>
                <button
                  type="button"
                  className="detect-override-btn"
                  onClick={() => setForceQa(true)}
                >
                  Vẫn gửi dạng tự do
                </button>
              </span>
            ) : (
              <span className="detect-pill detect-qa">
                <span>Câu hỏi tự do</span>
              </span>
            )}

            {questionTooLong && (
              <span className="detect-pill detect-error">
                Vượt 1000 ký tự ({parsed.question.length}/1000)
              </span>
            )}
          </div>

          <div className="prompt-actions">
            {parsed.mode !== "mc" && (
              <button
                type="button"
                className="template-btn"
                onClick={handleInsertTemplate}
                disabled={loading}
                title="Chèn sẵn khung A / B / C / D vào ô nhập"
              >
                + Mẫu A/B/C/D
              </button>
            )}

            <button
              type="submit"
              className="gemini-send-btn"
              disabled={!canSubmit}
              aria-label="Gửi câu hỏi"
              title="Gửi câu hỏi (Enter)"
            >
              {loading ? (
                <span className="send-spinner" aria-hidden="true" />
              ) : (
                <svg
                  width="18"
                  height="18"
                  viewBox="0 0 24 24"
                  fill="none"
                  stroke="currentColor"
                  strokeWidth="2.3"
                  strokeLinecap="round"
                  strokeLinejoin="round"
                >
                  <path d="M22 2 11 13" />
                  <path d="m22 2-7 20-4-9-9-4 20-7z" />
                </svg>
              )}
            </button>
          </div>
        </div>
      </div>
    </form>
  );
}
