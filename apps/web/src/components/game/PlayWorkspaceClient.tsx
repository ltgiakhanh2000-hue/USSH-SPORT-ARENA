"use client";

import dynamic from "next/dynamic";

const BabylonSmokeCanvas = dynamic(() => import("./BabylonSmokeCanvas"), {
  ssr: false,
  loading: () => (
    <div className="flex h-dvh w-full items-center justify-center bg-slate-950 text-sm text-slate-300">
      Đang tải engine 3D (Babylon.js)...
    </div>
  ),
});

export default function PlayWorkspaceClient() {
  return <BabylonSmokeCanvas />;
}
