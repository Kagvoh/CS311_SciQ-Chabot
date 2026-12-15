"use client";

import { useEffect, useState } from "react";
import { getHealth } from "@/lib/api";

export default function StatusBadge({ onStatusChange }) {
  const [health, setHealth] = useState({ status: "loading", error: null, model: "" });

  useEffect(() => {
    let active = true;
    let timer = null;

    async function poll() {
      const data = await getHealth();
      if (!active) return;
      setHealth(data);
      if (onStatusChange) onStatusChange(data);
      if (data.status !== "ready") {
        timer = setTimeout(poll, 10000);
      }
    }

    poll();
    return () => {
      active = false;
      if (timer) clearTimeout(timer);
    };
  }, [onStatusChange]);

  const statusMap = {
    ready: { label: "Sẵn sàng", cls: "status-ready" },
    loading: { label: "Đang tải mô hình…", cls: "status-loading" },
    idle: { label: "Đang khởi tạo…", cls: "status-loading" },
    error: { label: "Lỗi hệ thống", cls: "status-error" },
  };
  const info = statusMap[health.status] || statusMap.error;

  return (
    <span
      className={`status-badge ${info.cls}`}
      title={health.error || (health.model ? `Model: ${health.model}` : info.label)}
    >
      <span className="status-dot" />
      <span>{info.label}</span>
    </span>
  );
}
