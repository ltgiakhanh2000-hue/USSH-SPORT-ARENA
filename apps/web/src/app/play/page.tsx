import type { Metadata } from "next";
import PlayWorkspaceClient from "@/components/game/PlayWorkspaceClient";

export const metadata: Metadata = {
  title: "Smoke Test | USSH Virtual Sports Arena",
  description: "Babylon.js client-only smoke test canvas and Colyseus connectivity check.",
};

export default function PlayPage() {
  return <PlayWorkspaceClient />;
}
