"use client";

import dynamic from "next/dynamic";

const ArenaPlayClient = dynamic(() => import("./ArenaPlayClient"), {
  ssr: false,
  loading: () => (
    <div className="flex h-dvh w-full flex-col items-center justify-center gap-3 bg-gradient-to-b from-sky-200 via-sky-100 to-emerald-50 text-sky-950">
      <div className="h-10 w-10 animate-spin rounded-full border-4 border-sky-300 border-t-sky-700" />
      <p className="text-sm font-semibold">Đang mở Nhà thi đấu đa năng USSH...</p>
      <p className="text-xs text-sky-800/75">Đang khởi tạo Babylon.js và tải mô hình 3D Blender</p>
    </div>
  ),
});

export default function PlayWorkspaceClient() {
  return <ArenaPlayClient />;
}
