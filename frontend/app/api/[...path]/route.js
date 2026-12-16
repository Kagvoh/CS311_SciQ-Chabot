export const runtime = "nodejs";
export const dynamic = "force-dynamic";
export const maxDuration = 60;

function getBackendBase() {
  return (process.env.BACKEND_API_URL || process.env.NEXT_PUBLIC_API_URL || "")
    .trim()
    .replace(/\/+$/, "");
}

async function proxyRequest(request, { params }) {
  const base = getBackendBase();
  if (!base) {
    return Response.json(
      { detail: "Chưa cấu hình NEXT_PUBLIC_API_URL cho backend." },
      { status: 500 }
    );
  }

  const pathParts = Array.isArray(params?.path) ? params.path : [];
  const incomingUrl = new URL(request.url);
  const targetUrl = `${base}/api/${pathParts.join("/")}${incomingUrl.search}`;

  const headers = {
    "X-Pinggy-No-Screen": "true",
    "User-Agent": "SciQ-Vercel-Proxy/1.0",
  };
  const contentType = request.headers.get("content-type");
  if (contentType) headers["Content-Type"] = contentType;

  const init = {
    method: request.method,
    headers,
    cache: "no-store",
  };

  if (request.method !== "GET" && request.method !== "HEAD") {
    init.body = await request.text();
  }

  try {
    const upstream = await fetch(targetUrl, init);
    const body = await upstream.text();
    const resContentType =
      upstream.headers.get("content-type") || "application/json; charset=utf-8";
    return new Response(body, {
      status: upstream.status,
      headers: {
        "Content-Type": resContentType,
        "Cache-Control": "no-store",
      },
    });
  } catch (err) {
    return Response.json(
      { detail: `Không thể kết nối backend (${err?.message || "network error"}).` },
      { status: 502 }
    );
  }
}

export async function GET(request, context) {
  return proxyRequest(request, context);
}

export async function POST(request, context) {
  return proxyRequest(request, context);
}
