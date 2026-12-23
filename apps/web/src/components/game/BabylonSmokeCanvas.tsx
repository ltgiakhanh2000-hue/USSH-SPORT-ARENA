"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import Link from "next/link";
import { createBabylonApp } from "@/game/core/createBabylonApp";
import { createSmokeScene } from "@/game/scenes/createSmokeScene";
import {
  fetchServerHealth,
  getColyseusWsUrl,
  runColyseusSmokePing,
} from "@/game/networking/colyseusClient";

type EngineState = "loading" | "ready" | "context-lost" | "error";

interface NetworkStatus {
  kind: "idle" | "checking" | "ok" | "error";
  summary: string;
}

export default function BabylonSmokeCanvas() {
  const canvasRef = useRef<HTMLCanvasElement | null>(null);
  const [engineState, setEngineState] = useState<EngineState>("loading");
  const [engineError, setEngineError] = useState<string | null>(null);
  const [netStatus, setNetStatus] = useState<NetworkStatus>({
    kind: "idle",
    summary: "Chưa kiểm tra kết nối Colyseus",
  });

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;

    let appHandle: ReturnType<typeof createBabylonApp> | null = null;
    try {
      appHandle = createBabylonApp({
        canvas,
        setupScene: createSmokeScene,
        onContextLost: () => setEngineState("context-lost"),
        onContextRestored: () => setEngineState("ready"),
      });
      // Schedule state transition cleanly to satisfy React effect linting rules
      const frame = window.requestAnimationFrame(() => {
        setEngineState("ready");
        setEngineError(null);
      });

      return () => {
        window.cancelAnimationFrame(frame);
        appHandle?.dispose();
        appHandle = null;
      };
    } catch (err) {
      const message = err instanceof Error ? err.message : "Không thể khởi tạo WebGL / Babylon.js";
      const frame = window.requestAnimationFrame(() => {
        setEngineState("error");
        setEngineError(message);
      });
      return () => {
        window.cancelAnimationFrame(frame);
        appHandle?.dispose();
      };
    }
  }, []);

  const handleTestServer = useCallback(async () => {
    setNetStatus({ kind: "checking", summary: "Đang kiểm tra /health và smoke_room..." });
    try {
      const health = await fetchServerHealth();
      const ping = await runColyseusSmokePing();
      const dbText = health.database.ok
        ? `DB OK (${health.database.latencyMs ?? 0}ms)`
        : health.database.configured
          ? `DB lỗi: ${health.database.error ?? "unknown"}`
          : "DB chưa cấu hình";
      setNetStatus({
        kind: "ok",
        summary: `WS OK (${ping.roundTripMs}ms · session ${ping.sessionId.slice(0, 6)}) · ${dbText}`,
      });
    } catch (err) {
      const message = err instanceof Error ? err.message : "Kết nối server thất bại";
      setNetStatus({
        kind: "error",
        summary: `Lỗi kết nối (${getColyseusWsUrl()}): ${message}`,
      });
    }
  }, []);

  return (
    <div className="relative h-dvh w-full overflow-hidden bg-slate-950 text-slate-100">
      <canvas
        ref={canvasRef}
        className="block h-full w-full outline-none"
        aria-label="Babylon.js Smoke Test Canvas"
      />

      <header className="pointer-events-none fixed inset-x-0 top-0 z-10 flex items-center justify-between gap-4 p-4">
        <div className="pointer-events-auto flex items-center gap-3 rounded-xl border border-slate-700/70 bg-slate-900/80 px-3.5 py-2 backdrop-blur">
          <Link
            href="/"
            className="text-sm font-semibold text-sky-300 transition hover:text-sky-200"
          >
            ← USSH Arena
          </Link>
          <span className="h-4 w-px bg-slate-700" />
          <span className="text-xs text-slate-300">
            Smoke Test Scene (chỉ kiểm tra framework)
          </span>
        </div>

        <div className="pointer-events-auto flex items-center gap-2 rounded-xl border border-slate-700/70 bg-slate-900/80 px-3 py-1.5 backdrop-blur">
          <span
            className={`inline-block h-2 w-2 rounded-full ${
              engineState === "ready"
                ? "bg-emerald-400"
                : engineState === "loading"
                  ? "bg-amber-400"
                  : "bg-rose-400"
            }`}
          />
          <span className="text-xs font-medium text-slate-200">
            {engineState === "ready"
              ? "Babylon.js Ready"
              : engineState === "loading"
                ? "Đang khởi tạo..."
                : engineState === "context-lost"
                  ? "Mất WebGL Context"
                  : "Lỗi WebGL"}
          </span>
        </div>
      </header>

      <footer className="pointer-events-none fixed inset-x-0 bottom-0 z-10 flex flex-wrap items-center justify-between gap-3 p-4">
        <div className="pointer-events-auto rounded-xl border border-slate-700/70 bg-slate-900/80 px-3.5 py-2 text-xs text-slate-300 backdrop-blur">
          Kéo chuột để xoay · Cuộn chuột để zoom · Thay thế bằng bản đồ USSH thực tế ở giai đoạn kế tiếp
        </div>

        <div className="pointer-events-auto flex items-center gap-3 rounded-xl border border-slate-700/70 bg-slate-900/80 px-3.5 py-2 backdrop-blur">
          <span
            className={`text-xs ${
              netStatus.kind === "ok"
                ? "text-emerald-300"
                : netStatus.kind === "error"
                  ? "text-rose-300"
                  : "text-slate-300"
            }`}
          >
            {netStatus.summary}
          </span>
          <button
            type="button"
            onClick={() => void handleTestServer()}
            disabled={netStatus.kind === "checking"}
            className="rounded-lg bg-sky-600 px-3 py-1.5 text-xs font-semibold text-white transition hover:bg-sky-500 disabled:cursor-wait disabled:opacity-60"
          >
            {netStatus.kind === "checking" ? "Đang test..." : "Test Colyseus"}
          </button>
        </div>
      </footer>

      {engineState === "error" && (
        <div className="fixed inset-0 z-20 flex items-center justify-center bg-slate-950/90 p-6">
          <div className="max-w-md rounded-2xl border border-rose-500/40 bg-slate-900 p-6 text-center">
            <h2 className="text-base font-semibold text-rose-300">
              Không thể khởi tạo 3D Canvas
            </h2>
            <p className="mt-2 text-sm text-slate-300">
              {engineError ?? "Trình duyệt không hỗ trợ WebGL hoặc gặp lỗi khởi tạo Babylon.js."}
            </p>
            <Link
              href="/"
              className="mt-4 inline-block rounded-lg bg-slate-800 px-4 py-2 text-sm font-medium text-slate-100 hover:bg-slate-700"
            >
              Quay lại trang chủ
            </Link>
          </div>
        </div>
      )}
    </div>
  );
}
