import type { Metadata } from "next";
import PlayWorkspaceClient from "@/components/game/PlayWorkspaceClient";

export const metadata: Metadata = {
  title: "Tham quan Nhà thi đấu | USSH Virtual Sports Arena",
  description:
    "Không gian 3D sảnh chờ mở của Nhà thi đấu đa năng USSH với mái cong xanh, khán đài ghế xanh – đỏ và 6 khu vực thể thao.",
};

export default function PlayPage() {
  return <PlayWorkspaceClient />;
}
