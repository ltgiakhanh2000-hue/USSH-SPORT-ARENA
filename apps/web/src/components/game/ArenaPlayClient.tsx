"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import Link from "next/link";
import { SPORTS_CATALOG, type SportSummary } from "@ussh/shared";
import { createBabylonApp } from "@/game/core/createBabylonApp";
import {
  createArenaScene,
  type ArenaSceneController,
} from "@/game/scenes/createArenaScene";
import {
  EMOTE_OPTIONS,
  TOUR_POINTS,
  type EmoteId,
  type InteractableItem,
  type ZoneInfo,
} from "@/game/scenes/arenaLayout";
import {
  DEFAULT_APPEARANCE,
  loadSavedAppearance,
  saveAppearance,
  type CharacterAppearance,
} from "@/game/characters";
import type { PlayerActivityMode } from "@/game/controls";
import CharacterCustomizerModal from "./CharacterCustomizerModal";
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

const SPORT_DESCRIPTIONS: Record<string, string> = {
  futsal: "2 sân 5v5 dùng chung khán đài. Trọng tài NPC theo dõi bàn thắng & biên.",
  volleyball: "2 sân 5v5 biến thể arcade, tối đa 3 lần chạm mỗi đội.",
  basketball: "2 sân 5v5, vạch 2 điểm / 3 điểm rõ ràng theo chuẩn rút gọn.",
  badminton: "2 sân đơn (2 người) + 2 sân đôi (4 người) trong cùng một khu.",
  table_tennis: "4 bàn đơn/đôi, nhịp trận 3 phút hoặc chạm 7 điểm.",
  aerobics: "1 studio lớn chia 4 vùng nhảy nhóm theo nhịp nhạc cộng đồng.",
};

const ZONE_ACCENT_STYLES: Record<ZoneInfo["accent"], string> = {
  sky: "bg-sky-500/15 text-sky-800 border-sky-400/50",
  cyan: "bg-cyan-500/15 text-cyan-800 border-cyan-400/50",
  emerald: "bg-emerald-500/15 text-emerald-800 border-emerald-400/50",
  rose: "bg-rose-500/15 text-rose-800 border-rose-400/50",
  amber: "bg-amber-500/15 text-amber-800 border-amber-400/50",
};

export default function ArenaPlayClient() {
  const canvasRef = useRef<HTMLCanvasElement | null>(null);
  const controllerRef = useRef<ArenaSceneController | null>(null);

  const [engineState, setEngineState] = useState<EngineState>("loading");
  const [engineError, setEngineError] = useState<string | null>(null);
  const [assetsSummary, setAssetsSummary] = useState<string>("Đang tải mô hình Blender...");

  const [zone, setZone] = useState<ZoneInfo | null>(null);
  const [interactable, setInteractable] = useState<InteractableItem | null>(null);
  const [activityMode, setActivityMode] = useState<PlayerActivityMode>("free");
  const [appearance, setAppearance] = useState<CharacterAppearance>(DEFAULT_APPEARANCE);

  const [openMenu, setOpenMenu] = useState<
    null | "sports" | "tour" | "uniform" | "emotes" | "network"
  >(null);
  const [dialogueItem, setDialogueItem] = useState<InteractableItem | null>(null);
  const [dialogueLineIdx, setDialogueLineIdx] = useState(0);
  const [showWelcome, setShowWelcome] = useState(true);
  const [showControlsHint, setShowControlsHint] = useState(true);
  const [selectedSport, setSelectedSport] = useState<SportSummary>(SPORTS_CATALOG[0]);
  const [sportNotice, setSportNotice] = useState<string | null>(null);

  const [netStatus, setNetStatus] = useState<NetworkStatus>({
    kind: "idle",
    summary: "Chưa kiểm tra kết nối Colyseus",
  });

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const saved = loadSavedAppearance();
    const frameInit = window.requestAnimationFrame(() => setAppearance(saved));

    let appHandle: ReturnType<typeof createBabylonApp> | null = null;
    try {
      appHandle = createBabylonApp({
        canvas,
        setupScene: (scene, c) => {
          controllerRef.current = createArenaScene(
            scene,
            c,
            {
              onZoneChange: (nextZone) => setZone(nextZone),
              onInteractableChange: (item) => setInteractable(item),
              onActivityChange: (mode) => setActivityMode(mode),
              onOpenDialogue: (item) => {
                setDialogueItem(item);
                setDialogueLineIdx(0);
                setOpenMenu(null);
              },
              onOpenSportsMenu: () => setOpenMenu("sports"),
              onOpenCustomizer: () => setOpenMenu("uniform"),
              onAssetsLoaded: ({ loadedCount, totalCount }) => {
                setAssetsSummary(`GLB ${loadedCount}/${totalCount} + Nhân vật`);
              },
            },
            saved
          );
        },
        onContextLost: () => setEngineState("context-lost"),
        onContextRestored: () => setEngineState("ready"),
      });

      const frame = window.requestAnimationFrame(() => {
        setEngineState("ready");
        setEngineError(null);
      });

      return () => {
        window.cancelAnimationFrame(frameInit);
        window.cancelAnimationFrame(frame);
        controllerRef.current?.dispose();
        controllerRef.current = null;
        appHandle?.dispose();
        appHandle = null;
      };
    } catch (err) {
      const message =
        err instanceof Error ? err.message : "Không thể khởi tạo WebGL / Babylon.js";
      const frame = window.requestAnimationFrame(() => {
        setEngineState("error");
        setEngineError(message);
      });
      return () => {
        window.cancelAnimationFrame(frameInit);
        window.cancelAnimationFrame(frame);
        controllerRef.current?.dispose();
        controllerRef.current = null;
        appHandle?.dispose();
      };
    }
  }, []);

  // Convenient single-key HUD shortcuts (never intercept input fields)
  useEffect(() => {
    const onKeyDown = (e: KeyboardEvent) => {
      const tag = (e.target as HTMLElement | null)?.tagName;
      if (tag === "INPUT" || tag === "TEXTAREA" || tag === "SELECT") return;
      if (showWelcome && ["KeyW", "KeyA", "KeyS", "KeyD"].includes(e.code)) {
        setShowWelcome(false);
      }
      if (e.code === "KeyM") {
        setOpenMenu((prev) => (prev === "sports" ? null : "sports"));
      } else if (e.code === "KeyT") {
        setOpenMenu((prev) => (prev === "tour" ? null : "tour"));
      } else if (e.code === "KeyU") {
        setOpenMenu((prev) => (prev === "uniform" ? null : "uniform"));
      } else if (e.code === "KeyQ") {
        setOpenMenu((prev) => (prev === "emotes" ? null : "emotes"));
      } else if (e.code === "Escape") {
        setOpenMenu(null);
        setDialogueItem(null);
      }
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [showWelcome]);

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
        summary: `WS OK (${ping.roundTripMs}ms · ${ping.sessionId.slice(0, 6)}) · ${dbText}`,
      });
    } catch (err) {
      const message = err instanceof Error ? err.message : "Kết nối server thất bại";
      setNetStatus({
        kind: "error",
        summary: `Lỗi (${getColyseusWsUrl()}): ${message}`,
      });
    }
  }, []);

  const handleTeleport = (tourId: string) => {
    controllerRef.current?.teleportToPoint(tourId);
    setOpenMenu(null);
    setShowWelcome(false);
  };

  const handleSaveAppearance = (next: CharacterAppearance) => {
    setAppearance(next);
    saveAppearance(next);
    controllerRef.current?.setAppearance(next);
    setOpenMenu(null);
  };

  const handleEmote = (emote: EmoteId) => {
    controllerRef.current?.triggerEmote(emote);
    setOpenMenu(null);
  };

  const toggleMenu = (target: "sports" | "tour" | "uniform" | "emotes" | "network") => {
    setSportNotice(null);
    setOpenMenu((prev) => (prev === target ? null : target));
  };

  const activeDialogueText =
    dialogueItem?.dialogue?.[dialogueLineIdx] ??
    "Chào mừng bạn đến với Nhà thi đấu đa năng USSH!";
  const hasMoreDialogue =
    dialogueItem?.dialogue && dialogueLineIdx < dialogueItem.dialogue.length - 1;

  return (
    <div className="relative h-dvh w-full overflow-hidden bg-sky-200 text-slate-900 select-none">
      <canvas
        ref={canvasRef}
        className="block h-full w-full outline-none cursor-grab active:cursor-grabbing"
        aria-label="USSH Virtual Sports Arena 3D Canvas"
      />

      {/* Top Minimal Daylight HUD */}
      <header className="pointer-events-none fixed inset-x-0 top-0 z-20 flex flex-wrap items-start justify-between gap-3 p-3.5 sm:p-4">
        {/* Left: Back Home + Current Zone Pill */}
        <div className="pointer-events-auto flex items-center gap-2.5">
          <Link
            href="/"
            className="flex h-10 items-center gap-1.5 rounded-2xl border border-white/70 bg-white/85 px-3.5 text-sm font-semibold text-sky-900 shadow-sm backdrop-blur-md transition hover:bg-white"
          >
            <span aria-hidden="true">←</span>
            <span>USSH Arena</span>
          </Link>

          {zone && (
            <div
              className={`flex h-10 flex-col justify-center rounded-2xl border px-3.5 shadow-sm backdrop-blur-md ${ZONE_ACCENT_STYLES[zone.accent]} bg-white/85`}
            >
              <span className="text-xs font-bold leading-tight">{zone.name}</span>
              <span className="hidden text-[11px] leading-tight opacity-80 sm:block">
                {zone.subtitle}
              </span>
            </div>
          )}
        </div>

        {/* Right: Clean Campus Action Bar */}
        <div className="pointer-events-auto flex items-center gap-2">
          <button
            type="button"
            onClick={() => toggleMenu("sports")}
            className={`h-10 rounded-2xl border px-3.5 text-xs font-semibold shadow-sm backdrop-blur-md transition ${
              openMenu === "sports"
                ? "border-sky-600 bg-sky-600 text-white"
                : "border-white/70 bg-white/85 text-slate-800 hover:bg-white"
            }`}
          >
            🏟 Môn thể thao <span className="hidden opacity-65 sm:inline">(M)</span>
          </button>

          <button
            type="button"
            onClick={() => toggleMenu("tour")}
            className={`h-10 rounded-2xl border px-3.5 text-xs font-semibold shadow-sm backdrop-blur-md transition ${
              openMenu === "tour"
                ? "border-sky-600 bg-sky-600 text-white"
                : "border-white/70 bg-white/85 text-slate-800 hover:bg-white"
            }`}
          >
            🧭 Tham quan <span className="hidden opacity-65 sm:inline">(T)</span>
          </button>

          <button
            type="button"
            onClick={() => toggleMenu("uniform")}
            className={`h-10 rounded-2xl border px-3.5 text-xs font-semibold shadow-sm backdrop-blur-md transition ${
              openMenu === "uniform"
                ? "border-sky-600 bg-sky-600 text-white"
                : "border-white/70 bg-white/85 text-slate-800 hover:bg-white"
            }`}
            title="Tùy chỉnh nhân vật (U)"
          >
            👤 <span className="hidden sm:inline">Nhân vật</span>
          </button>

          <button
            type="button"
            onClick={() => toggleMenu("emotes")}
            className={`h-10 rounded-2xl border px-3 text-xs font-semibold shadow-sm backdrop-blur-md transition ${
              openMenu === "emotes"
                ? "border-sky-600 bg-sky-600 text-white"
                : "border-white/70 bg-white/85 text-slate-800 hover:bg-white"
            }`}
            title="Biểu cảm (Q)"
          >
            😊 <span className="hidden sm:inline">Biểu cảm</span>
          </button>

          <button
            type="button"
            onClick={() => toggleMenu("network")}
            className="flex h-10 items-center gap-2 rounded-2xl border border-white/70 bg-white/85 px-3 text-xs font-semibold text-slate-700 shadow-sm backdrop-blur-md transition hover:bg-white"
            title="Kiểm tra trạng thái Server Colyseus & Asset GLB"
          >
            <span
              className={`inline-block h-2.5 w-2.5 rounded-full ${
                netStatus.kind === "ok"
                  ? "bg-emerald-500"
                  : netStatus.kind === "error"
                    ? "bg-rose-500"
                    : engineState === "ready"
                      ? "bg-sky-500"
                      : "bg-amber-400"
              }`}
            />
            <span className="hidden md:inline">Hệ thống</span>
          </button>
        </div>
      </header>

      {/* Dropdown: Quick Tour Teleport */}
      {openMenu === "tour" && (
        <aside className="fixed right-4 top-16 z-30 w-80 rounded-2xl border border-white/80 bg-white/92 p-3 shadow-xl backdrop-blur-lg">
          <div className="mb-2 flex items-center justify-between px-1">
            <h2 className="text-sm font-bold text-slate-900">Điểm tham quan nhanh</h2>
            <button
              type="button"
              onClick={() => setOpenMenu(null)}
              className="rounded-lg px-2 py-0.5 text-xs text-slate-500 hover:bg-slate-100"
            >
              Đóng
            </button>
          </div>
          <div className="flex flex-col gap-1.5">
            {TOUR_POINTS.map((pt) => (
              <button
                key={pt.id}
                type="button"
                onClick={() => handleTeleport(pt.id)}
                className="flex flex-col rounded-xl border border-slate-100 bg-slate-50/80 px-3 py-2 text-left transition hover:border-sky-300 hover:bg-sky-50"
              >
                <span className="text-xs font-bold text-sky-900">{pt.label}</span>
                <span className="text-[11px] text-slate-600">{pt.description}</span>
              </button>
            ))}
          </div>
        </aside>
      )}

      {/* Modal: Live 3D Character Customizer */}
      {openMenu === "uniform" && (
        <CharacterCustomizerModal
          initialAppearance={appearance}
          onSave={handleSaveAppearance}
          onClose={() => setOpenMenu(null)}
        />
      )}

      {/* Dropdown: Emotes (3 TikTok 2026 trend dances + Wave + Clap) */}
      {openMenu === "emotes" && (
        <aside className="fixed right-4 top-16 z-30 w-72 rounded-2xl border border-white/80 bg-white/92 p-3 shadow-xl backdrop-blur-lg">
          <div className="mb-2 flex items-center justify-between px-1">
            <h2 className="text-sm font-bold text-slate-900">Biểu cảm & Dance 2026</h2>
            <button
              type="button"
              onClick={() => setOpenMenu(null)}
              className="rounded-lg px-2 py-0.5 text-xs text-slate-500 hover:bg-slate-100"
            >
              Đóng
            </button>
          </div>
          <div className="grid grid-cols-2 gap-2">
            {EMOTE_OPTIONS.map((em, idx) => (
              <button
                key={em.id}
                type="button"
                onClick={() => handleEmote(em.id)}
                className={`flex flex-col items-center gap-1 rounded-xl border border-slate-200/80 bg-slate-50 px-2 py-2.5 text-xs font-semibold text-slate-800 transition hover:border-sky-400 hover:bg-sky-50 ${
                  idx === 2 ? "col-span-2 flex-row justify-center gap-2 py-2" : ""
                }`}
              >
                <span className="text-xl">{em.icon}</span>
                <span>{em.label}</span>
              </button>
            ))}
          </div>
        </aside>
      )}

      {/* Dropdown: Technical / Server Status Popover (separated cleanly from gameplay HUD) */}
      {openMenu === "network" && (
        <aside className="fixed right-4 top-16 z-30 w-80 rounded-2xl border border-white/80 bg-white/95 p-4 shadow-xl backdrop-blur-lg">
          <div className="mb-2 flex items-center justify-between">
            <h2 className="text-sm font-bold text-slate-900">Trạng thái Kỹ thuật</h2>
            <button
              type="button"
              onClick={() => setOpenMenu(null)}
              className="rounded-lg px-2 py-0.5 text-xs text-slate-500 hover:bg-slate-100"
            >
              Đóng
            </button>
          </div>
          <div className="space-y-2.5 text-xs text-slate-700">
            <div className="flex items-center justify-between rounded-xl bg-slate-50 px-3 py-2">
              <span className="text-slate-500">Engine 3D</span>
              <span className="font-semibold text-emerald-700">
                {engineState === "ready" ? "Babylon.js Ready" : engineState}
              </span>
            </div>
            <div className="flex items-center justify-between rounded-xl bg-slate-50 px-3 py-2">
              <span className="text-slate-500">Mô hình Blender</span>
              <span className="font-semibold text-sky-800">{assetsSummary}</span>
            </div>
            <div className="rounded-xl bg-slate-50 p-3">
              <div className="mb-1 text-[11px] font-semibold uppercase tracking-wide text-slate-500">
                Colyseus & PostgreSQL
              </div>
              <p
                className={`text-xs font-medium ${
                  netStatus.kind === "ok"
                    ? "text-emerald-700"
                    : netStatus.kind === "error"
                      ? "text-rose-600"
                      : "text-slate-600"
                }`}
              >
                {netStatus.summary}
              </p>
              <button
                type="button"
                onClick={() => void handleTestServer()}
                disabled={netStatus.kind === "checking"}
                className="mt-2.5 w-full rounded-xl bg-sky-600 px-3 py-2 text-xs font-semibold text-white transition hover:bg-sky-700 disabled:opacity-60"
              >
                {netStatus.kind === "checking" ? "Đang kiểm tra..." : "Test kết nối Colyseus"}
              </button>
            </div>
            <button
              type="button"
              onClick={() => {
                controllerRef.current?.togglePointerLock();
                setOpenMenu(null);
              }}
              className="w-full rounded-xl border border-slate-200 bg-white px-3 py-2 text-xs font-semibold text-slate-700 transition hover:bg-slate-50"
            >
              Khóa / Mở chuột xoay góc nhìn (Phím L)
            </button>
          </div>
        </aside>
      )}

      {/* Modal: Sport Directory (6 separate Sport Venues preview) */}
      {openMenu === "sports" && (
        <div className="fixed inset-0 z-40 flex items-center justify-center bg-slate-900/35 p-4 backdrop-blur-sm">
          <div className="max-h-[88dvh] w-full max-w-3xl overflow-y-auto rounded-3xl border border-white/80 bg-white/95 p-5 shadow-2xl sm:p-6">
            <div className="flex items-start justify-between gap-4 border-b border-slate-100 pb-4">
              <div>
                <h2 className="text-lg font-bold text-slate-900">
                  Danh mục 6 Khu vực Thể thao (Sport Venues)
                </h2>
                <p className="mt-0.5 text-xs text-slate-600">
                  Sảnh chờ hiện tại là không gian mở để tự do tham quan. Mỗi môn dưới đây sẽ có phòng
                  Colyseus riêng, khán đài chung và lọc hiển thị theo vai trò ở Mốc 2–5.
                </p>
              </div>
              <button
                type="button"
                onClick={() => setOpenMenu(null)}
                className="rounded-xl bg-slate-100 px-3 py-1.5 text-xs font-semibold text-slate-700 hover:bg-slate-200"
              >
                Đóng (Esc)
              </button>
            </div>

            <div className="mt-4 grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
              {SPORTS_CATALOG.map((sport) => {
                const isSelected = selectedSport.id === sport.id;
                return (
                  <button
                    key={sport.id}
                    type="button"
                    onClick={() => {
                      setSelectedSport(sport);
                      setSportNotice(null);
                    }}
                    className={`rounded-2xl border p-3.5 text-left transition ${
                      isSelected
                        ? "border-sky-500 bg-sky-50/90 shadow-sm"
                        : "border-slate-200 bg-white hover:border-sky-300"
                    }`}
                  >
                    <div className="text-sm font-bold text-slate-900">{sport.label}</div>
                    <div className="mt-1 flex items-center justify-between text-[11px] font-medium text-sky-800">
                      <span>{sport.courtsLabel}</span>
                      <span>{sport.capacityLabel}</span>
                    </div>
                  </button>
                );
              })}
            </div>

            <div className="mt-5 rounded-2xl border border-sky-100 bg-sky-50/70 p-4">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div>
                  <h3 className="text-sm font-bold text-sky-950">{selectedSport.label}</h3>
                  <p className="mt-0.5 text-xs text-slate-700">
                    {SPORT_DESCRIPTIONS[selectedSport.id]}
                  </p>
                </div>
                <span className="rounded-full bg-white px-2.5 py-1 text-[11px] font-semibold text-sky-700 shadow-sm">
                  {selectedSport.courtsLabel} · {selectedSport.capacityLabel}
                </span>
              </div>

              <div className="mt-4 flex flex-wrap gap-2.5">
                <button
                  type="button"
                  onClick={() =>
                    setSportNotice(
                      `Chế độ Tham gia (${selectedSport.label}) sẽ kết nối SportVenueRoom riêng và cho phép chọn sân con ở Mốc 2–5.`
                    )
                  }
                  className="rounded-xl bg-sky-600 px-4 py-2 text-xs font-semibold text-white transition hover:bg-sky-700"
                >
                  Tham gia thi đấu (chọn sân con)
                </button>
                <button
                  type="button"
                  onClick={() =>
                    setSportNotice(
                      `Chế độ Khán giả (${selectedSport.label}) sẽ đưa bạn lên khán đài chung nhìn toàn bộ sân con ở Mốc 3.`
                    )
                  }
                  className="rounded-xl border border-sky-300 bg-white px-4 py-2 text-xs font-semibold text-sky-800 transition hover:bg-sky-100"
                >
                  Xem & cổ vũ (khán đài chung)
                </button>
                <button
                  type="button"
                  onClick={() => handleTeleport("court")}
                  className="rounded-xl border border-emerald-300 bg-emerald-50 px-4 py-2 text-xs font-semibold text-emerald-800 transition hover:bg-emerald-100"
                >
                  Đi tới sân thi đấu chính ngay →
                </button>
              </div>

              {sportNotice && (
                <p className="mt-3 rounded-xl bg-white/90 px-3 py-2 text-xs text-slate-700">
                  ℹ️ {sportNotice}
                </p>
              )}
            </div>
          </div>
        </div>
      )}

      {/* Non-intrusive First-Visit Welcome Toast */}
      {showWelcome && engineState === "ready" && (
        <div className="pointer-events-auto fixed bottom-20 left-1/2 z-20 w-[min(92vw,480px)] -translate-x-1/2 rounded-2xl border border-white/80 bg-white/92 px-4 py-3 text-center shadow-lg backdrop-blur-md">
          <p className="text-xs font-semibold text-sky-950">
            Chào mừng đến Nhà thi đấu đa năng USSH! Lối vào trung tâm đã <strong>mở hoàn toàn</strong>.
          </p>
          <p className="mt-0.5 text-[11px] text-slate-600">
            Nhấn <strong>W</strong> để đi qua thềm đá vòng cung vào sân, ngồi <strong>bất kỳ ghế xanh/đỏ nào</strong> bằng <strong>[E]</strong>, hoặc leo cầu thang cong mở cửa vào tầng 2.
          </p>
          <button
            type="button"
            onClick={() => setShowWelcome(false)}
            className="mt-2 rounded-lg bg-sky-600 px-3 py-1 text-[11px] font-semibold text-white hover:bg-sky-700"
          >
            Bắt đầu tham quan
          </button>
        </div>
      )}

      {/* Contextual Interact Prompt */}
      {!dialogueItem && !openMenu && (interactable || activityMode !== "free") && (
        <div className="pointer-events-auto fixed bottom-16 left-1/2 z-20 -translate-x-1/2">
          <button
            type="button"
            onClick={() => controllerRef.current?.triggerInteract()}
            className="flex items-center gap-2 rounded-2xl border border-white/90 bg-slate-900/85 px-4 py-2 text-xs font-semibold text-white shadow-lg backdrop-blur-md transition hover:bg-slate-900"
          >
            <span className="rounded-md bg-sky-400 px-1.5 py-0.5 text-[11px] font-bold text-slate-950">
              {activityMode === "free" ? "E" : "Space"}
            </span>
            <span>
              {activityMode === "sit"
                ? "Đứng dậy rời ghế"
                : activityMode === "pullup"
                  ? "Dừng đu xà đơn"
                  : activityMode === "cycling"
                    ? "Xuống xe đạp tập"
                    : interactable?.prompt}
            </span>
          </button>
        </div>
      )}

      {/* NPC Dialogue Card */}
      {dialogueItem && (
        <div className="pointer-events-auto fixed bottom-6 left-1/2 z-30 w-[min(92vw,540px)] -translate-x-1/2 rounded-3xl border border-white/90 bg-white/95 p-4 shadow-2xl backdrop-blur-lg">
          <div className="flex items-center justify-between gap-2">
            <div>
              <span className="text-sm font-bold text-sky-950">{dialogueItem.label}</span>
              {dialogueItem.npcRole && (
                <span className="ml-2 rounded-full bg-sky-100 px-2 py-0.5 text-[10px] font-semibold text-sky-800">
                  {dialogueItem.npcRole}
                </span>
              )}
            </div>
            <button
              type="button"
              onClick={() => setDialogueItem(null)}
              className="rounded-lg px-2 py-0.5 text-xs text-slate-500 hover:bg-slate-100"
            >
              Đóng
            </button>
          </div>
          <p className="mt-2 text-xs leading-relaxed text-slate-700 sm:text-sm">
            {activeDialogueText}
          </p>
          <div className="mt-3 flex justify-end gap-2">
            {hasMoreDialogue ? (
              <button
                type="button"
                onClick={() => setDialogueLineIdx((i) => i + 1)}
                className="rounded-xl bg-sky-600 px-3.5 py-1.5 text-xs font-semibold text-white hover:bg-sky-700"
              >
                Tiếp theo →
              </button>
            ) : (
              <button
                type="button"
                onClick={() => setDialogueItem(null)}
                className="rounded-xl bg-slate-800 px-3.5 py-1.5 text-xs font-semibold text-white hover:bg-slate-900"
              >
                Cảm ơn!
              </button>
            )}
          </div>
        </div>
      )}

      {/* Bottom-Left Compact Collapsible Controls Hint (offset right of Next.js dev badge) */}
      <div className="pointer-events-auto fixed bottom-3.5 left-16 z-10 flex items-center gap-2">
        <button
          type="button"
          onClick={() => setShowControlsHint((v) => !v)}
          className="rounded-xl border border-white/70 bg-white/80 px-2.5 py-1.5 text-[11px] font-semibold text-slate-700 shadow-sm backdrop-blur-md hover:bg-white"
        >
          {showControlsHint ? "Ẩn phím" : "⌨ Phím"}
        </button>
        {showControlsHint && (
          <div className="hidden items-center gap-2.5 rounded-xl border border-white/70 bg-white/80 px-3 py-1.5 text-[11px] text-slate-700 shadow-sm backdrop-blur-md md:flex">
            <span>
              <strong className="text-sky-900">WASD</strong> Di chuyển
            </span>
            <span>·</span>
            <span>
              <strong className="text-sky-900">Shift</strong> Chạy
            </span>
            <span>·</span>
            <span>
              <strong className="text-sky-900">Space</strong> Nhảy
            </span>
            <span>·</span>
            <span>
              <strong className="text-sky-900">Kéo chuột</strong> Xoay góc nhìn
            </span>
            <span>·</span>
            <span>
              <strong className="text-sky-900">Cuộn</strong> Zoom
            </span>
            <span>·</span>
            <span>
              <strong className="text-sky-900">E</strong> Tương tác
            </span>
          </div>
        )}
      </div>

      {/* Error State Overlay */}
      {engineState === "error" && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/75 p-6 backdrop-blur-sm">
          <div className="max-w-md rounded-3xl border border-rose-200 bg-white p-6 text-center shadow-2xl">
            <h2 className="text-base font-bold text-rose-700">
              Không thể khởi tạo Không gian 3D
            </h2>
            <p className="mt-2 text-sm text-slate-600">
              {engineError ?? "Trình duyệt chưa hỗ trợ WebGL hoặc gặp lỗi khởi tạo Babylon.js."}
            </p>
            <Link
              href="/"
              className="mt-4 inline-block rounded-xl bg-sky-600 px-5 py-2 text-sm font-semibold text-white hover:bg-sky-700"
            >
              Quay lại trang chủ
            </Link>
          </div>
        </div>
      )}
    </div>
  );
}
