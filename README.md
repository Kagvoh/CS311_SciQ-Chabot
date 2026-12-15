# SciQ RAG Chatbot Web

Ứng dụng web hỏi đáp khoa học dựa trên bộ dữ liệu **SciQ**, kết hợp **Hybrid RAG (Qdrant + BM25 → RRF → Cross-Encoder Reranker)**, **Gemini API** và **vòng lặp tự hiệu chỉnh NLI (Self-Reflection Loop)**. Dự án hỗ trợ triển khai linh hoạt với **Frontend trên Vercel + Backend qua Cloudflare Tunnel** (hoặc **Hugging Face Spaces 16 GB RAM**, **VPS/Server GPU bằng Docker Compose**).

## 1. Kiến trúc hệ thống

```mermaid
flowchart LR
    U[Người dùng] --> FE[Frontend Next.js<br/>Vercel / Nginx]
    FE -->|POST /api/chat| BE[Backend FastAPI<br/>Cloudflare Tunnel / HF Spaces / Docker]
    BE --> RET[Hybrid Retriever<br/>Qdrant Dense + BM25 + RRF]
    RET --> RR[Reranker<br/>bge-reranker-v2-m3]
    RR --> LLM[Gemini API<br/>gemini-3.5-flash-lite]
    LLM --> NLI[NLI Verifier<br/>nli-deberta-v3-base]
    NLI -->|Entailment| ANS[Trả lời + Support]
    NLI -->|Chưa đạt & còn vòng| RW[Viết lại truy vấn]
    RW --> RET
    NLI -->|Hết 2 vòng| REF[Từ chối trả lời]
    BE --> DB[(PostgreSQL / SQLite<br/>Lịch sử chat)]
    RET <--> QD[(Qdrant Cloud)]
```

## 2. Công cụ & mô hình sử dụng (theo `RAG_SciQ.pdf`)

| Thành phần | Công cụ / Mô hình |
|---|---|
| Framework RAG | LangChain (`langchain-core`, `langchain-huggingface`, `langchain-qdrant`, `langchain-google-genai`) |
| LLM | Gemini API (`gemini-3.5-flash-lite`, đổi được qua biến `GEMINI_MODEL`) |
| Vector Database | Qdrant Cloud (Dense Search) + `rank_bm25` (BM25 dựng từ KB) |
| Embedding | `BAAI/bge-m3` |
| Reranker | `BAAI/bge-reranker-v2-m3` |
| NLI Verifier | `cross-encoder/nli-deberta-v3-base` |
| Backend | FastAPI + Uvicorn + SQLAlchemy 2 |
| Cơ sở dữ liệu lịch sử | PostgreSQL (tự động hỗ trợ cả `postgres://` và `postgresql://`) / SQLite khi dev |
| Frontend | Next.js 14 (React 18, CSS thuần) |
| Triển khai | Vercel (FE) + Cloudflare Tunnel / Hugging Face Spaces (BE), hoặc VPS/Server GPU với Docker Compose + Nginx |

## 3. Cấu trúc thư mục

```text
CS311_SciQ Chatbot/
├── README.md
├── .gitignore
├── docker-compose.yml
├── docker-compose.gpu.yml
├── scienceqa-chatbot.ipynb
├── nginx/
│   └── nginx.conf
├── backend/
│   ├── Dockerfile
│   ├── .dockerignore
│   ├── .env.example
│   ├── requirements.txt
│   ├── app/
│   │   ├── main.py
│   │   ├── config.py
│   │   ├── schemas.py
│   │   ├── service.py
│   │   ├── api/routes.py
│   │   ├── db/{database,models,crud}.py
│   │   └── rag/{utils,prompts,models,knowledge_base,vectorstore,retriever,nli,llm,pipeline}.py
│   ├── scripts/
│   │   ├── build_index.py
│   │   └── download_models.py
│   └── tests/
│       ├── conftest.py
│       ├── test_utils.py
│       └── test_api.py
└── frontend/
    ├── Dockerfile
    ├── .dockerignore
    ├── .env.example
    ├── package.json
    ├── next.config.mjs
    ├── jsconfig.json
    ├── app/{layout.js,page.js,globals.css}
    ├── components/{ChatWindow,MessageBubble,QueryForm,SupportList,TraceView,StatusBadge}.js
    └── lib/api.js
```

---

## 4. Hướng dẫn triển khai lên server

### Bước A — Tạo Qdrant Cloud và build index 1 lần

1. Tạo cluster miễn phí tại [Qdrant Cloud](https://cloud.qdrant.io/), lấy **`QDRANT_URL`** và **`QDRANT_API_KEY`**.
2. Đẩy dữ liệu SciQ lên Qdrant (chỉ cần làm **một lần**):
   - **Cách 1 (Khuyến nghị — nhanh nhất, dùng GPU Kaggle):** Mở `scienceqa-chatbot.ipynb` trên Kaggle (2×T4 GPU), thêm Kaggle Secrets gồm `GEMINI_API_KEY`, `QDRANT_URL`, `QDRANT_API_KEY` rồi chạy các mục 0 → 2.7. Khi xong, collection `Sciq_kb` đã có sẵn trên Qdrant Cloud (và nếu chạy mục 9 sẽ xuất thêm `kb_docs.jsonl`).
   - **Cách 2 (Chạy script backend):** Điền `QDRANT_URL` và `QDRANT_API_KEY` vào `backend/.env`, sau đó chạy:
     ```bash
     cd backend
     python scripts/build_index.py
     ```
     (Thêm `--recreate` nếu muốn xóa và dựng lại collection từ đầu.)

> Khi server khởi động, nếu chưa có file `data/kb_docs.jsonl`, backend sẽ tự động đọc payload từ Qdrant Cloud để dựng chỉ mục BM25 và lưu cache cục bộ.

---

### Bước B — Mở Backend công khai bằng Cloudflare Tunnel (chạy trên máy cá nhân)

Phù hợp nhất khi demo trực tiếp (tận dụng tốc độ CPU nhiều nhân / GPU của máy cá nhân, không bị giới hạn RAM hay timeout build):

1. Khởi động Backend cục bộ (xem mục 5 bên dưới) ở cổng `8000` và kiểm tra `http://localhost:8000/api/health` trả `"status": "ready"`.
2. Cài đặt **Cloudflare Tunnel (`cloudflared`)** trên Windows (chỉ làm 1 lần):
   ```powershell
   winget install --id Cloudflare.cloudflared
   ```
3. Mở terminal mới và tạo đường hầm HTTPS công khai trỏ tới cổng `8000`:
   ```powershell
   cloudflared tunnel --url http://localhost:8000
   ```
4. Copy URL HTTPS hiện ra trên terminal (dạng `https://ten-ngau-nhien.trycloudflare.com`) và kiểm tra nhanh bằng cách mở `https://ten-ngau-nhien.trycloudflare.com/api/health` trên trình duyệt.

> **Phương án thay thế chạy 24/7 (tắt máy cá nhân vẫn chạy):**
> - **Hugging Face Spaces (Docker SDK, 16 GB RAM miễn phí):** Tạo Space kiểu Docker, đẩy nội dung thư mục `backend` lên, đặt biến `PORT=7860` cùng các Secrets `GEMINI_API_KEY`, `QDRANT_URL`, `QDRANT_API_KEY`, `ALLOWED_ORIGINS`.
> - **VPS / Server GPU (Phương án D bên dưới):** Nếu dùng server có GPU (như đề xuất trong `RAG_SciQ.pdf`), tốc độ phản hồi nhanh hơn CPU gấp 5–10 lần.

---

### Bước C — Deploy Frontend lên Vercel

1. Đẩy thư mục dự án lên GitHub.
2. Vào [Vercel](https://vercel.com/) → **Add New Project** → chọn repository GitHub.
3. Đặt **Root Directory** là `frontend` (Framework Preset: Next.js).
4. Thêm biến môi trường:
   - `NEXT_PUBLIC_API_URL=https://<ten-ngau-nhien>.trycloudflare.com` (không có dấu `/` ở cuối).
5. Nhấn **Deploy**.
6. Quay lại `backend/.env`, cập nhật `ALLOWED_ORIGINS=https://<ten-app>.vercel.app` (hoặc giữ `*` khi đang demo) rồi khởi động lại backend để bảo mật CORS.

> **Lưu ý khi dùng Cloudflare Quick Tunnel (`trycloudflare.com`):**
> - Máy cá nhân phải bật và giữ 2 terminal (`uvicorn` + `cloudflared`) chạy trong lúc demo.
> - Mỗi lần tắt/mở lại `cloudflared`, URL sẽ đổi mới → cần cập nhật lại `NEXT_PUBLIC_API_URL` trên Vercel rồi bấm **Redeploy**.
> - Cloudflare có giới hạn timeout **100 giây/request**. Nếu máy chạy CPU không có GPU và câu 2 vòng hay tiệm cận 90–100s, nên đặt tạm `K_DENSE=12`, `K_BM25=12`, `EXPAND_K_PER_ITER=5` trong `backend/.env`.

---

### Phương án D — Chạy cả Frontend + Backend trên 1 Server / VPS (Docker Compose)

Phù hợp nhất khi bạn thuê 1 VPS (tối thiểu 8–12 GB RAM) hoặc **Server GPU NVIDIA** (theo lưu ý trong `RAG_SciQ.pdf` để giảm độ trễ mạng giữa FE và BE):

```bash
cp backend/.env.example backend/.env
# Mở file backend/.env điền GEMINI_API_KEY, QDRANT_URL, QDRANT_API_KEY
```

- **Chạy trên server CPU:**
  ```bash
  docker compose up -d --build
  ```
- **Chạy trên server có GPU NVIDIA (cần `nvidia-container-toolkit`):**
  ```bash
  docker compose -f docker-compose.yml -f docker-compose.gpu.yml up -d --build
  ```
- **Nếu muốn tự host Qdrant ngay trên server thay vì Qdrant Cloud:**
  Đặt `QDRANT_URL=http://qdrant:6333` và để trống `QDRANT_API_KEY` trong `backend/.env`, rồi chạy:
  ```bash
  docker compose --profile local-qdrant up -d --build
  docker compose exec backend python scripts/build_index.py
  ```

Truy cập ứng dụng tại `http://<IP-hoặc-domain-server>` (Nginx tự định tuyến `/api/*` sang backend và `/` sang frontend).

---

## 5. Chạy thử cục bộ (Development)

> **Lưu ý:** Môi trường ảo `.venv` được đặt ở **thư mục gốc của project** để tránh lỗi giới hạn độ dài đường dẫn (260 ký tự) của Windows khi cài PyTorch, và `HF_HOME=../.hf_cache` trong `backend/.env` giữ toàn bộ mô hình HuggingFace ngay trong thư mục `.hf_cache/` của project.

**Cài đặt môi trường Backend (chạy tại thư mục gốc project):**
```bash
python -m venv .venv
.venv\Scripts\python -m pip install -r backend\requirements.txt
```

**Chạy Backend:**
```bash
cd backend
copy .env.example .env   # điền GEMINI_API_KEY, QDRANT_URL, QDRANT_API_KEY
..\.venv\Scripts\python -m uvicorn app.main:app --port 8000
```

**Chạy Frontend (terminal khác):**
```bash
cd frontend
copy .env.example .env.local   # đặt NEXT_PUBLIC_API_URL=http://localhost:8000
npm install
npm run dev
```

---

## 6. Tài liệu API

- `GET /api/health` — Kiểm tra trạng thái tải mô hình (`idle` | `loading` | `ready` | `error`).
- `POST /api/chat` — Gửi câu hỏi tự do hoặc trắc nghiệm 4 đáp án.
- `GET /api/history/{session_id}` — Lấy lịch sử hội thoại theo phiên.
- `GET /docs` — Swagger UI tương tác.

**Ví dụ `curl` — Dạng 1 (Chỉ câu hỏi):**
```bash
curl -X POST https://<backend-host>/api/chat \
  -H "Content-Type: application/json" \
  -d '{
    "question": "Thức ăn dự trữ trong hạt được gọi là gì?",
    "lang": "vi"
  }'
```

**Ví dụ `curl` — Dạng 2 (Trắc nghiệm 4 đáp án):**
```bash
curl -X POST https://<backend-host>/api/chat \
  -H "Content-Type: application/json" \
  -d '{
    "question": "What type of organism is commonly used in the fermentation of bread and beer?",
    "options": ["Yeast", "Algae", "Moss", "Fern"],
    "lang": "en"
  }'
```

---

## 7. Xử lý sự cố thường gặp

- **API trả về `503 Service Unavailable` ngay khi vừa khởi động:** Backend mở cổng trước rồi mới tải 3 mô hình ở nền. Chờ 1–3 phút hoặc theo dõi `GET /api/health` cho đến khi `status == "ready"`.
- **Lỗi CORS trên trình duyệt:** Kiểm tra `ALLOWED_ORIGINS` trên backend có khớp chính xác giao thức và domain của Vercel (không có dấu `/` cuối) hay không.
- **Lỗi Gemini model không tồn tại:** Đổi biến `GEMINI_MODEL` (ví dụ `gemini-3.5-flash` hoặc model mới hơn mà API key của bạn được cấp quyền).
- **Lỗi kết nối PostgreSQL dạng `postgres://`:** Backend tự động chuyển `postgres://` sang `postgresql://` cho SQLAlchemy 2; nếu vẫn lỗi hãy kiểm tra firewall hoặc SSL của DB.

---

## 8. Giấy phép dữ liệu & Trích dẫn

Bộ dữ liệu **SciQ** (Welbl, Liu, Gardner, 2017 — *Crowdsourcing Multiple Choice Science Questions*, arXiv:1707.06209) được phát hành theo giấy phép **CC BY-NC 3.0** (chỉ sử dụng cho mục đích phi thương mại / nghiên cứu / học thuật).

```bibtex
@inproceedings{SciQ,
  title={Crowdsourcing Multiple Choice Science Questions},
  author={Johannes Welbl, Nelson F. Liu, Matt Gardner},
  year={2017},
  journal={arXiv:1707.06209v1}
}
```
