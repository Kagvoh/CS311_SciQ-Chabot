import "./globals.css";

export const metadata = {
  title: "SciQ Chatbot — Trợ lý Khoa học",
  description:
    "Chatbot hỏi đáp khoa học dựa trên bộ dữ liệu SciQ sử dụng Hybrid RAG (Qdrant + BM25 + Reranker), Gemini và vòng lặp kiểm chứng NLI.",
};

export default function RootLayout({ children }) {
  return (
    <html lang="vi">
      <body>{children}</body>
    </html>
  );
}
