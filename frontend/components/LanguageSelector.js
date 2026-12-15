"use client";

import { useEffect, useRef, useState } from "react";

const LANG_OPTIONS = [
  { value: "auto", code: "Auto", label: "Tự động", desc: "Nhận diện theo câu hỏi" },
  { value: "vi", code: "VI", label: "Tiếng Việt", desc: "Trả lời bằng tiếng Việt" },
  { value: "en", code: "EN", label: "English", desc: "Answer in English" },
];

export default function LanguageSelector({ value, onChange, disabled }) {
  const [open, setOpen] = useState(false);
  const wrapRef = useRef(null);

  const current = LANG_OPTIONS.find((o) => o.value === value) || LANG_OPTIONS[0];

  useEffect(() => {
    if (!open) return;
    function handleOutside(e) {
      if (wrapRef.current && !wrapRef.current.contains(e.target)) {
        setOpen(false);
      }
    }
    function handleKey(e) {
      if (e.key === "Escape") setOpen(false);
    }
    document.addEventListener("mousedown", handleOutside);
    document.addEventListener("keydown", handleKey);
    return () => {
      document.removeEventListener("mousedown", handleOutside);
      document.removeEventListener("keydown", handleKey);
    };
  }, [open]);

  function handleSelect(val) {
    onChange(val);
    setOpen(false);
  }

  return (
    <div className={`lang-dropdown ${open ? "is-open" : ""}`} ref={wrapRef}>
      <button
        type="button"
        className="lang-trigger"
        onClick={() => !disabled && setOpen((v) => !v)}
        disabled={disabled}
        aria-haspopup="listbox"
        aria-expanded={open}
        aria-label="Ngôn ngữ trả lời"
      >
        <svg
          className="lang-globe-icon"
          width="15"
          height="15"
          viewBox="0 0 24 24"
          fill="none"
          stroke="currentColor"
          strokeWidth="2"
          strokeLinecap="round"
          strokeLinejoin="round"
          aria-hidden="true"
        >
          <circle cx="12" cy="12" r="9" />
          <path d="M3 12h18" />
          <path d="M12 3a14 14 0 0 1 0 18" />
          <path d="M12 3a14 14 0 0 0 0 18" />
        </svg>
        <span className="lang-trigger-label">{current.label}</span>
        <svg
          className="lang-chevron"
          width="14"
          height="14"
          viewBox="0 0 24 24"
          fill="none"
          stroke="currentColor"
          strokeWidth="2.3"
          strokeLinecap="round"
          strokeLinejoin="round"
          aria-hidden="true"
        >
          <path d="m6 9 6 6 6-6" />
        </svg>
      </button>

      <div className="lang-menu" role="listbox" aria-label="Chọn ngôn ngữ">
        {LANG_OPTIONS.map((opt) => {
          const active = opt.value === value;
          return (
            <button
              key={opt.value}
              type="button"
              role="option"
              aria-selected={active}
              className={`lang-option ${active ? "active" : ""}`}
              onClick={() => handleSelect(opt.value)}
            >
              <span className="lang-code-badge">{opt.code}</span>
              <span className="lang-option-text">
                <span className="lang-option-title">{opt.label}</span>
                <span className="lang-option-desc">{opt.desc}</span>
              </span>
              {active && (
                <svg
                  className="lang-check"
                  width="15"
                  height="15"
                  viewBox="0 0 24 24"
                  fill="none"
                  stroke="currentColor"
                  strokeWidth="2.6"
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  aria-hidden="true"
                >
                  <path d="M20 6 9 17l-5-5" />
                </svg>
              )}
            </button>
          );
        })}
      </div>
    </div>
  );
}
