const BASE = (process.env.NEXT_PUBLIC_API_URL || "").trim().replace(/\/+$/, "");

const DEFAULT_HEADERS = {
  "X-Pinggy-No-Screen": "true",
};

async function parseError(res) {
  try {
    const data = await res.json();
    if (typeof data?.detail === "string") return data.detail;
    if (Array.isArray(data?.detail) && data.detail[0]?.msg) {
      return data.detail[0].msg;
    }
  } catch {
    // Bỏ qua lỗi parse JSON
  }
  if (res.status === 503) {
    return "Hệ thống đang tải mô hình hoặc đang bận. Vui lòng thử lại sau ít phút.";
  }
  return `Lỗi máy chủ (HTTP ${res.status}). Vui lòng thử lại.`;
}

export async function getHealth() {
  try {
    const res = await fetch(`${BASE}/api/health`, {
      cache: "no-store",
      headers: DEFAULT_HEADERS,
    });
    if (!res.ok) {
      return { status: "error", error: await parseError(res), model: "" };
    }
    return await res.json();
  } catch {
    return {
      status: "error",
      error: "Không thể kết nối tới máy chủ backend.",
      model: "",
    };
  }
}

export async function sendChat({ question, options = null, lang = "auto", sessionId = null }) {
  const payload = {
    question,
    lang,
  };
  if (options && options.length === 4) {
    payload.options = options;
  }
  if (sessionId) {
    payload.session_id = sessionId;
  }

  let res;
  try {
    res = await fetch(`${BASE}/api/chat`, {
      method: "POST",
      headers: {
        ...DEFAULT_HEADERS,
        "Content-Type": "application/json",
      },
      body: JSON.stringify(payload),
    });
  } catch {
    throw new Error("Không thể kết nối tới máy chủ API. Kiểm tra lại mạng hoặc cấu hình backend.");
  }

  if (!res.ok) {
    throw new Error(await parseError(res));
  }
  return await res.json();
}

export async function getHistory(sessionId, limit = 50) {
  if (!sessionId) return [];
  try {
    const res = await fetch(
      `${BASE}/api/history/${encodeURIComponent(sessionId)}?limit=${limit}`,
      { cache: "no-store", headers: DEFAULT_HEADERS }
    );
    if (!res.ok) return [];
    return await res.json();
  } catch {
    return [];
  }
}
