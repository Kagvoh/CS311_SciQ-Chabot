"use client";

import Link from "next/link";
import StatusBadge from "./StatusBadge";

const PIPELINE_STEPS = [
  {
    step: "01",
    title: "Đặt câu hỏi",
    desc: "Hỗ trợ đặt câu hỏi tự do bằng tiếng Việt hoặc tiếng Anh, hoặc gửi câu hỏi kèm các phương án trắc nghiệm A, B, C, D.",
    icon: (
      <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.9" strokeLinecap="round" strokeLinejoin="round">
        <path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z" />
        <path d="M8 9h8" />
        <path d="M8 13h5" />
      </svg>
    ),
  },
  {
    step: "02",
    title: "Hybrid RAG & Reranker",
    desc: "Kết hợp tìm kiếm ngữ nghĩa Vector trên Qdrant, tìm kiếm từ khóa BM25 (RRF) và xếp hạng lại ngữ cảnh (Reranker).",
    icon: (
      <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.9" strokeLinecap="round" strokeLinejoin="round">
        <circle cx="11" cy="11" r="7" />
        <path d="m20 20-3.5-3.5" />
        <path d="M11 8v6" />
        <path d="M8 11h6" />
      </svg>
    ),
  },
  {
    step: "03",
    title: "Gemini Sinh lập luận",
    desc: "Tổng hợp câu trả lời ngắn gọn kèm lời giải thích khoa học bám sát hoàn toàn vào các đoạn bằng chứng (Support).",
    icon: (
      <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.9" strokeLinecap="round" strokeLinejoin="round">
        <path d="M12 3l2.2 5.8L20 11l-5.8 2.2L12 19l-2.2-5.8L4 11l5.8-2.2L12 3z" />
      </svg>
    ),
  },
  {
    step: "04",
    title: "Kiểm chứng NLI tự phản hồi",
    desc: "Natural Language Inference (NLI) đối chiếu từng mệnh đề với bằng chứng; tự viết lại truy vấn nếu thiếu thông tin hoặc từ chối an toàn để chống bịa đặt.",
    icon: (
      <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.9" strokeLinecap="round" strokeLinejoin="round">
        <path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z" />
        <path d="m9 12 2 2 4-4" />
      </svg>
    ),
  },
];

export default function LandingPage() {
  return (
    <div className="landing-page">
      <div className="bg-ambient" aria-hidden="true">
        <div className="ambient-orb orb-1" />
        <div className="ambient-orb orb-2" />
        <div className="ambient-orb orb-3" />
        <div className="science-dot-grid" />
      </div>

      <header className="landing-nav">
        <div className="landing-nav-inner">
          <Link href="/" className="nav-brand">
            <img
              src="/logo-mark.png"
              alt="SciQ Chatbot"
              className="nav-logo-img"
              width={38}
              height={38}
            />
            <div className="nav-brand-text">
              <span className="nav-brand-title">SciQ Chatbot</span>
              <span className="nav-brand-sub">Science Q&amp;A · RAG + NLI</span>
            </div>
          </Link>

          <div className="nav-actions">
            <StatusBadge />
            <Link href="/chat" className="nav-cta-btn">
              <span>Trò chuyện ngay</span>
              <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.2" strokeLinecap="round" strokeLinejoin="round">
                <path d="M5 12h14" />
                <path d="m12 5 7 7-7 7" />
              </svg>
            </Link>
          </div>
        </div>
      </header>

      <main className="landing-main">
        <section className="hero-section">
          <div className="hero-content">
            <div className="hero-pill">
              <span>Hybrid RAG · Gemini · Kiểm chứng NLI</span>
            </div>

            <h1 className="hero-title">
              Khám phá Khoa học Chuẩn xác cùng{" "}
              <span className="hero-title-gradient">SciQ Chatbot</span>
            </h1>

            <p className="hero-desc">
              Hệ thống đóng vai trò như giảng viên ảo hỗ trợ người dùng tìm kiếm và trả
              lời các câu hỏi về lĩnh vực khoa học trong cuộc sống — xoay xung quanh
              các câu hỏi lý thuyết và nghiên cứu. Hỏi đáp tự do hoặc giải trắc nghiệm
              khoa học (Sinh học, Vật lý, Hóa học, Khoa học Trái đất) dựa trên{" "}
              <strong>12.241 đoạn tài liệu bằng chứng khoa học SciQ</strong>, truy xuất bằng{" "}
              <strong>Hybrid RAG + Reranker</strong> và kiểm chứng từng mệnh đề bằng{" "}
              <strong>Natural Language Inference (NLI)</strong> để chống ảo giác.
            </p>

            <p className="hero-disclaimer">
              Chỉ hỗ trợ hỏi đáp các câu hỏi về khoa học · SciQ Chatbot là hệ thống AI
              và có thể mắc lỗi.
            </p>

            <div className="hero-cta-group">
              <Link href="/chat" className="hero-cta-primary">
                <span>Bắt đầu trò chuyện</span>
                <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.3" strokeLinecap="round" strokeLinejoin="round">
                  <path d="M5 12h14" />
                  <path d="m12 5 7 7-7 7" />
                </svg>
              </Link>
              <a href="#how-it-works" className="hero-cta-secondary">
                Xem cơ chế hoạt động
              </a>
            </div>

            <div className="hero-metrics">
              <div className="metric-chip">
                <span className="metric-dot" />
                <span>12.241 Tài liệu SciQ</span>
              </div>
              <div className="metric-chip">
                <span className="metric-dot" />
                <span>Qdrant + BM25 + Reranker</span>
              </div>
              <div className="metric-chip">
                <span className="metric-dot" />
                <span>Chống bịa đặt với NLI</span>
              </div>
            </div>
          </div>

          <div className="hero-visual" aria-label="Minh họa hệ thống SciQ Chatbot">
            <div className="orbital-stage">
              <svg className="orbital-svg" viewBox="0 0 420 420" aria-hidden="true">
                <defs>
                  <linearGradient id="orbitGradBlue" x1="0%" y1="0%" x2="100%" y2="100%">
                    <stop offset="0%" stopColor="#2563eb" stopOpacity="0.45" />
                    <stop offset="50%" stopColor="#0ea5e9" stopOpacity="0.2" />
                    <stop offset="100%" stopColor="#38bdf8" stopOpacity="0.55" />
                  </linearGradient>
                </defs>
                <g className="orbit-ring-outer">
                  <circle
                    cx="210"
                    cy="210"
                    r="186"
                    fill="none"
                    stroke="url(#orbitGradBlue)"
                    strokeWidth="1.5"
                    strokeDasharray="8 8"
                  />
                  <circle cx="210" cy="24" r="6" fill="#0ea5e9" />
                  <circle cx="396" cy="210" r="4.5" fill="#2563eb" />
                </g>
                <g className="orbit-ring-inner">
                  <circle
                    cx="210"
                    cy="210"
                    r="142"
                    fill="none"
                    stroke="rgba(37, 99, 235, 0.22)"
                    strokeWidth="1.4"
                    strokeDasharray="18 10"
                  />
                  <circle cx="210" cy="352" r="5" fill="#38bdf8" />
                </g>
              </svg>

              <div className="logo-pedestal">
                <img
                  src="/logo-full.png"
                  alt="SciQ Chatbot Logo"
                  className="hero-logo-full"
                />
              </div>

              <div className="float-card float-card-dna">
                <div className="float-card-icon icon-sky">
                  <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                    <path d="M4 5c4 0 4 14 8 14s4-14 8-14" />
                    <path d="M4 19c4 0 4-14 8-14s4 14 8 14" />
                    <path d="M7 9h10" />
                    <path d="M7 15h10" />
                  </svg>
                </div>
                <div>
                  <div className="float-card-title">Sinh học &amp; Hóa học</div>
                  <div className="float-card-sub">Dữ liệu học thuật SciQ</div>
                </div>
              </div>

              <div className="float-card float-card-atom">
                <div className="float-card-icon icon-blue">
                  <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                    <circle cx="12" cy="12" r="2" fill="currentColor" />
                    <ellipse cx="12" cy="12" rx="9" ry="4" transform="rotate(30 12 12)" />
                    <ellipse cx="12" cy="12" rx="9" ry="4" transform="rotate(-30 12 12)" />
                    <ellipse cx="12" cy="12" rx="9" ry="4" transform="rotate(90 12 12)" />
                  </svg>
                </div>
                <div>
                  <div className="float-card-title">Vật lý &amp; Trái đất</div>
                  <div className="float-card-sub">Hybrid RAG + Rerank</div>
                </div>
              </div>

              <div className="float-card float-card-shield">
                <div className="float-card-icon icon-emerald">
                  <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.1" strokeLinecap="round" strokeLinejoin="round">
                    <path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z" />
                    <path d="m9 12 2 2 4-4" />
                  </svg>
                </div>
                <div>
                  <div className="float-card-title">NLI Entailment</div>
                  <div className="float-card-sub">Đối chiếu bằng chứng</div>
                </div>
              </div>
            </div>
          </div>
        </section>

        <section id="how-it-works" className="pipeline-section">
          <div className="section-head">
            <span className="section-eyebrow">Kiến trúc suy luận 4 bước</span>
            <h2 className="section-title">Nhanh chóng, Minh bạch &amp; Có kiểm chứng</h2>
            <p className="section-subtitle">
              Mỗi câu hỏi đi qua chuỗi truy xuất lai, tái xếp hạng ngữ nghĩa và vòng lặp tự hiệu chỉnh NLI.
            </p>
          </div>

          <div className="pipeline-grid">
            {PIPELINE_STEPS.map((item) => (
              <article key={item.step} className="pipeline-card">
                <div className="pipeline-card-top">
                  <span className="pipeline-icon">{item.icon}</span>
                  <span className="pipeline-step-num">{item.step}</span>
                </div>
                <h3>{item.title}</h3>
                <p>{item.desc}</p>
              </article>
            ))}
          </div>
        </section>

        <section className="bottom-cta-banner">
          <div className="bottom-cta-text">
            <h2>Sẵn sàng trải nghiệm giao diện hỏi đáp SciQ?</h2>
            <p>
              Hỗ trợ cả câu hỏi tự do và câu hỏi trắc nghiệm.
            </p>
          </div>
          <Link href="/chat" className="hero-cta-primary">
            <span>Mở không gian trò chuyện</span>
            <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.3" strokeLinecap="round" strokeLinejoin="round">
              <path d="M5 12h14" />
              <path d="m12 5 7 7-7 7" />
            </svg>
          </Link>
        </section>
      </main>

      <footer className="landing-footer">
        Dữ liệu SciQ (Welbl et al., 2017) theo giấy phép CC BY-NC 3.0 — chỉ dùng cho mục đích phi thương mại / học thuật.
      </footer>
    </div>
  );
}
