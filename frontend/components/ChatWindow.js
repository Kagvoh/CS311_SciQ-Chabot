"use client";

import Link from "next/link";
import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { getHistory, sendChat } from "@/lib/api";
import { formatSampleToText, parseUnifiedInput } from "@/lib/parseInput";
import LanguageSelector from "./LanguageSelector";
import MessageBubble from "./MessageBubble";
import QueryForm from "./QueryForm";
import StatusBadge from "./StatusBadge";

const THREADS_KEY = "sciq_chat_threads_v1";
const LEGACY_SESSION_KEY = "sciq_chatbot_session_id";

const THINKING_STAGES = [
  "Đang truy xuất Hybrid RAG (Qdrant + BM25)…",
  "Đang xếp hạng lại bằng Cross-Encoder Reranker…",
  "Gemini đang tổng hợp câu trả lời theo bằng chứng…",
  "Đang kiểm chứng mệnh đề với NLI…",
];

const SAMPLE_QUESTIONS = [
  {
    tag: "Tiếng Việt · Chỉ câu hỏi",
    mode: "qa",
    lang: "vi",
    question: "Thức ăn dự trữ trong hạt được gọi là gì?",
    options: ["", "", "", ""],
    icon: "seed",
  },
  {
    tag: "English · Multiple Choice",
    mode: "mc",
    lang: "en",
    question:
      "What type of organism is commonly used in the fermentation of bread and beer?",
    options: ["Yeast", "Algae", "Moss", "Fern"],
    icon: "flask",
  },
  {
    tag: "Kiểm thử từ chối (NLI)",
    mode: "qa",
    lang: "en",
    question: "Who won the FIFA World Cup in 2022?",
    options: ["", "", "", ""],
    icon: "shield",
  },
];

function SampleIcon({ kind }) {
  if (kind === "flask") {
    return (
      <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.9" strokeLinecap="round" strokeLinejoin="round">
        <path d="M9 3h6" />
        <path d="M10 3v6l-5.2 8.6A2 2 0 0 0 6.5 20.5h11a2 2 0 0 0 1.7-2.9L14 9V3" />
        <path d="M7.5 15h9" />
      </svg>
    );
  }
  if (kind === "shield") {
    return (
      <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.9" strokeLinecap="round" strokeLinejoin="round">
        <path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z" />
        <path d="M12 8v4" />
        <path d="M12 16h.01" />
      </svg>
    );
  }
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.9" strokeLinecap="round" strokeLinejoin="round">
      <path d="M12 22v-9" />
      <path d="M12 13C7 13 4 9.5 4 4c5.5 0 8 3 8 9z" />
      <path d="M12 13c5 0 8-3.5 8-9-5.5 0-8 3-8 9z" />
    </svg>
  );
}

function makeTitle(questionText) {
  const clean = (questionText || "").replace(/\s+/g, " ").trim();
  if (!clean) return "Cuộc trò chuyện mới";
  return clean.length > 46 ? `${clean.slice(0, 46)}…` : clean;
}

function hydrateFromHistoryRows(sessionId, rows) {
  const messages = [];
  for (const row of rows) {
    messages.push({
      id: `h-u-${row.id}`,
      role: "user",
      question: row.question,
      options: row.options || null,
    });
    messages.push({
      id: `h-a-${row.id}`,
      role: "assistant",
      mode: row.mode,
      lang: row.lang,
      answer: row.answer,
      explanation: row.explanation,
      refused: row.refused,
      message: row.message,
      verified: row.verified,
      n_loops: row.n_loops,
      support: (row.support_ids || []).map((sid) => ({
        support_id: sid,
        text: "Bằng chứng đã được liên kết từ phiên trước.",
        score: null,
      })),
      trace: [],
      latency_s: row.latency_s,
      tokens: {
        input_tokens: row.input_tokens || 0,
        output_tokens: row.output_tokens || 0,
      },
    });
  }
  const firstUser = messages.find((m) => m.role === "user");
  return {
    id: `t-${sessionId}`,
    sessionId,
    title: makeTitle(firstUser?.question),
    updatedAt: Date.now(),
    messages,
  };
}

export default function ChatWindow() {
  const [threads, setThreads] = useState([]);
  const [activeThreadId, setActiveThreadId] = useState(null);
  const [threadsReady, setThreadsReady] = useState(false);

  const [inputText, setInputText] = useState("");
  const [forceQa, setForceQa] = useState(false);
  const [lang, setLang] = useState("auto");
  const [loading, setLoading] = useState(false);
  const [thinkingIdx, setThinkingIdx] = useState(0);
  const [serverStatus, setServerStatus] = useState("loading");
  const [sidebarOpen, setSidebarOpen] = useState(true);

  const feedEndRef = useRef(null);
  const textareaRef = useRef(null);

  const parsed = useMemo(
    () => parseUnifiedInput(inputText, { forceQa }),
    [inputText, forceQa]
  );

  const activeThread = useMemo(
    () => threads.find((t) => t.id === activeThreadId) || null,
    [threads, activeThreadId]
  );
  const messages = activeThread?.messages || [];

  const sortedThreads = useMemo(
    () => [...threads].sort((a, b) => (b.updatedAt || 0) - (a.updatedAt || 0)),
    [threads]
  );

  useEffect(() => {
    if (typeof window !== "undefined" && window.innerWidth <= 900) {
      setSidebarOpen(false);
    }
  }, []);

  useEffect(() => {
    let active = true;
    async function initThreads() {
      let loaded = [];
      try {
        const raw = window.localStorage.getItem(THREADS_KEY);
        if (raw) {
          const parsedThreads = JSON.parse(raw);
          if (Array.isArray(parsedThreads)) {
            loaded = parsedThreads;
          }
        }
      } catch {
        // Bỏ qua lỗi đọc localStorage
      }

      if (loaded.length > 0) {
        if (!active) return;
        setThreads(loaded);
        const latest = [...loaded].sort(
          (a, b) => (b.updatedAt || 0) - (a.updatedAt || 0)
        )[0];
        if (latest) setActiveThreadId(latest.id);
        setThreadsReady(true);
        return;
      }

      try {
        const legacySession = window.localStorage.getItem(LEGACY_SESSION_KEY);
        if (legacySession) {
          const rows = await getHistory(legacySession);
          if (active && Array.isArray(rows) && rows.length > 0) {
            const hydrated = hydrateFromHistoryRows(legacySession, rows);
            setThreads([hydrated]);
            setActiveThreadId(hydrated.id);
          }
        }
      } catch {
        // Bỏ qua nếu không đọc được lịch sử cũ
      } finally {
        if (active) setThreadsReady(true);
      }
    }
    initThreads();
    return () => {
      active = false;
    };
  }, []);

  useEffect(() => {
    if (!threadsReady) return;
    try {
      window.localStorage.setItem(THREADS_KEY, JSON.stringify(threads));
    } catch {
      // Bỏ qua nếu localStorage đầy/bị chặn
    }
  }, [threads, threadsReady]);

  useEffect(() => {
    feedEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages.length, loading]);

  useEffect(() => {
    if (!loading) {
      setThinkingIdx(0);
      return;
    }
    const timer = setInterval(() => {
      setThinkingIdx((prev) => (prev + 1) % THINKING_STAGES.length);
    }, 4000);
    return () => clearInterval(timer);
  }, [loading]);

  const handleStatusChange = useCallback((health) => {
    setServerStatus(health.status);
  }, []);

  function handleNewChat() {
    if (loading) return;
    setActiveThreadId(null);
    setInputText("");
    setForceQa(false);
    if (typeof window !== "undefined" && window.innerWidth <= 900) {
      setSidebarOpen(false);
    }
    textareaRef.current?.focus();
  }

  function handleSelectThread(threadId) {
    if (loading) return;
    setActiveThreadId(threadId);
    if (typeof window !== "undefined" && window.innerWidth <= 900) {
      setSidebarOpen(false);
    }
  }

  function handleDeleteThread(e, threadId) {
    e.stopPropagation();
    if (loading) return;
    setThreads((prev) => prev.filter((t) => t.id !== threadId));
    if (activeThreadId === threadId) {
      setActiveThreadId(null);
    }
  }

  function applySample(sample) {
    setLang(sample.lang);
    setForceQa(false);
    setInputText(formatSampleToText(sample));
    setTimeout(() => textareaRef.current?.focus(), 0);
  }

  async function handleSubmit() {
    const q = parsed.question;
    const opts = parsed.mode === "mc" ? parsed.options : null;
    if (!q || q.length > 1000) return;

    const now = Date.now();
    const userMsg = {
      id: `u-${now}`,
      role: "user",
      question: q,
      options: opts,
    };

    const targetThreadId = activeThreadId || `t-${now}`;
    const currentSessionId = activeThread?.sessionId || null;

    setThreads((prev) => {
      const exists = prev.some((t) => t.id === targetThreadId);
      if (exists) {
        return prev.map((t) =>
          t.id === targetThreadId
            ? {
                ...t,
                updatedAt: now,
                messages: [...t.messages, userMsg],
              }
            : t
        );
      }
      return [
        {
          id: targetThreadId,
          sessionId: currentSessionId,
          title: makeTitle(q),
          updatedAt: now,
          messages: [userMsg],
        },
        ...prev,
      ];
    });
    setActiveThreadId(targetThreadId);
    setInputText("");
    setForceQa(false);
    setLoading(true);

    try {
      const res = await sendChat({
        question: q,
        options: opts,
        lang,
        sessionId: currentSessionId,
      });

      if (res.session_id) {
        try {
          window.localStorage.setItem(LEGACY_SESSION_KEY, res.session_id);
        } catch {
          // Bỏ qua
        }
      }

      const assistantMsg = {
        id: `a-${Date.now()}`,
        role: "assistant",
        ...res,
      };

      setThreads((prev) =>
        prev.map((t) =>
          t.id === targetThreadId
            ? {
                ...t,
                sessionId: res.session_id || t.sessionId,
                updatedAt: Date.now(),
                messages: [...t.messages, assistantMsg],
              }
            : t
        )
      );
    } catch (err) {
      const errMsg = {
        id: `e-${Date.now()}`,
        role: "error",
        error: err?.message || "Đã xảy ra lỗi khi gửi câu hỏi.",
      };
      setThreads((prev) =>
        prev.map((t) =>
          t.id === targetThreadId
            ? {
                ...t,
                updatedAt: Date.now(),
                messages: [...t.messages, errMsg],
              }
            : t
        )
      );
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className={`gemini-layout ${sidebarOpen ? "sidebar-open" : "sidebar-closed"}`}>
      {sidebarOpen && (
        <div
          className="sidebar-backdrop"
          onClick={() => setSidebarOpen(false)}
          aria-hidden="true"
        />
      )}

      <aside className="gemini-sidebar" aria-label="Lượt trò chuyện">
        <div className="sidebar-top">
          <Link href="/" className="sidebar-brand">
            <img src="/logo-mark.png" alt="SciQ Logo" width={32} height={32} />
            <span>SciQ Chatbot</span>
          </Link>
        </div>

        <button
          type="button"
          className="new-chat-btn"
          onClick={handleNewChat}
          disabled={loading}
        >
          <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.3" strokeLinecap="round" strokeLinejoin="round">
            <path d="M12 5v14" />
            <path d="M5 12h14" />
          </svg>
          <span>Cuộc trò chuyện mới</span>
        </button>

        <div className="sidebar-section-label">Lượt trò chuyện</div>

        <div className="thread-list">
          {sortedThreads.length === 0 ? (
            <div className="thread-empty">Chưa có lượt trò chuyện nào</div>
          ) : (
            sortedThreads.map((thread) => {
              const turnCount = thread.messages.filter(
                (m) => m.role === "user"
              ).length;
              const isActive = thread.id === activeThreadId;
              return (
                <div
                  key={thread.id}
                  role="button"
                  tabIndex={0}
                  className={`thread-item ${isActive ? "active" : ""}`}
                  onClick={() => handleSelectThread(thread.id)}
                  onKeyDown={(e) => {
                    if (e.key === "Enter" || e.key === " ") {
                      e.preventDefault();
                      handleSelectThread(thread.id);
                    }
                  }}
                >
                  <svg className="thread-icon" width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                    <path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z" />
                  </svg>
                  <span className="thread-title">{thread.title}</span>
                  <span className="thread-count">{turnCount} lượt</span>
                  <button
                    type="button"
                    className="thread-delete-btn"
                    onClick={(e) => handleDeleteThread(e, thread.id)}
                    aria-label="Xóa cuộc trò chuyện"
                    title="Xóa cuộc trò chuyện"
                  >
                    ×
                  </button>
                </div>
              );
            })
          )}
        </div>

        <div className="sidebar-footer">
          <Link href="/" className="sidebar-back-link">
            <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
              <path d="m15 18-6-6 6-6" />
            </svg>
            <span>Trang giới thiệu</span>
          </Link>
        </div>
      </aside>

      <div className="gemini-main">
        <header className="gemini-topbar">
          <div className="topbar-left">
            <button
              type="button"
              className="sidebar-toggle-btn"
              onClick={() => setSidebarOpen((v) => !v)}
              aria-label="Đóng hoặc mở thanh lượt trò chuyện"
              title="Lượt trò chuyện"
            >
              <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                <rect x="3" y="4" width="18" height="16" rx="2" />
                <path d="M9 4v16" />
              </svg>
            </button>

            <Link href="/" className="topbar-brand">
              <img src="/logo-mark.png" alt="SciQ" width={28} height={28} />
              <span className="topbar-brand-title">SciQ Chatbot</span>
              <span className="topbar-brand-sub">
                - Trợ lý hỗ trợ trả lời câu hỏi khoa học
              </span>
            </Link>
          </div>

          <div className="topbar-right">
            <LanguageSelector
              value={lang}
              onChange={setLang}
              disabled={loading}
            />
            <StatusBadge onStatusChange={handleStatusChange} />
          </div>
        </header>

        <main className="gemini-stream" aria-live="polite">
          <div className="gemini-stream-inner">
            {messages.length === 0 ? (
              <div className="gemini-greeting">
                <div className="greeting-logo-ring">
                  <img
                    src="/logo-mark.png"
                    alt="SciQ Chatbot"
                    width={56}
                    height={56}
                  />
                </div>
                <h1 className="greeting-title">
                  Xin chào! Bạn muốn hỏi gì về{" "}
                  <span className="hero-title-gradient">Khoa học?</span>
                </h1>
                <p className="greeting-subtitle">
                  Gửi câu hỏi tự do hoặc câu hỏi trắc nghiệm. Mọi câu trả lời đều
                  được kiểm chứng đúng đắn và minh bạch trên nguồn dữ liệu SciQ.
                </p>

                <div className="sample-cards-grid">
                  {SAMPLE_QUESTIONS.map((sample, idx) => (
                    <button
                      key={idx}
                      type="button"
                      className="gemini-sample-card"
                      onClick={() => applySample(sample)}
                    >
                      <div className="sample-card-head">
                        <span className="sample-card-icon">
                          <SampleIcon kind={sample.icon} />
                        </span>
                        <span className="sample-tag">{sample.tag}</span>
                      </div>
                      <div className="sample-text">{sample.question}</div>
                      {sample.mode === "mc" && sample.options && (
                        <div className="sample-options-preview">
                          {sample.options.map((o, i) => (
                            <span key={i} className="sample-opt-mini">
                              {"ABCD"[i]}. {o}
                            </span>
                          ))}
                        </div>
                      )}
                    </button>
                  ))}
                </div>
              </div>
            ) : (
              <div className="messages-stack">
                {messages.map((msg) => (
                  <MessageBubble key={msg.id} msg={msg} />
                ))}

                {loading && (
                  <div className="message-row assistant">
                    <div className="assistant-turn thinking-turn">
                      <div className="thinking-avatar-wrap" aria-hidden="true">
                        <span className="thinking-ring" />
                        <img
                          src="/logo-mark.png"
                          alt=""
                          width={26}
                          height={26}
                          className="thinking-logo"
                        />
                      </div>
                      <div className="thinking-card">
                        <div className="thinking-label">
                          {THINKING_STAGES[thinkingIdx]}
                        </div>
                        <div className="skeleton-lines" aria-hidden="true">
                          <div className="skeleton-line w-90" />
                          <div className="skeleton-line w-70" />
                          <div className="skeleton-line w-50" />
                        </div>
                      </div>
                    </div>
                  </div>
                )}
              </div>
            )}
            <div ref={feedEndRef} />
          </div>
        </main>

        <div className="gemini-dock">
          <div className="gemini-dock-inner">
            <QueryForm
              inputText={inputText}
              setInputText={setInputText}
              parsed={parsed}
              forceQa={forceQa}
              setForceQa={setForceQa}
              loading={loading}
              disabled={serverStatus === "error"}
              onSubmit={handleSubmit}
              textareaRef={textareaRef}
            />
            <div className="dock-footnote">
              SciQ RAG Chatbot · Hybrid Search + Gemini + NLI · Dữ liệu SciQ (CC BY-NC 3.0)
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
