import { Vector3 } from "@babylonjs/core";
import type { InteractableItem } from "../scenes/arenaLayout";

/**
 * Proximity scanner that prioritizes primary interactables (NPCs, doors, kiosk,
 * fitness equipment), and smoothly falls back to the EXACT nearest individual
 * grandstand or team bench seat so players can sit anywhere they choose.
 */
export class InteractionScanner {
  private readonly items: InteractableItem[];
  private seatItems: InteractableItem[] = [];
  private activeId: string | null = null;
  private activePrompt: string | null = null;

  constructor(items: InteractableItem[]) {
    this.items = items;
  }

  public addItems(items: InteractableItem[]): void {
    this.items.push(...items);
  }

  public setDynamicSeats(seats: InteractableItem[]): void {
    this.seatItems = seats;
  }

  public scan(playerPos: Vector3): { changed: boolean; item: InteractableItem | null } {
    let closest: InteractableItem | null = null;
    let bestDistSq = Infinity;

    // 1. Primary interactables (NPCs, door, sports kiosk, fitness)
    for (const item of this.items) {
      const dx = playerPos.x - item.position.x;
      const dy = playerPos.y - item.position.y;
      const dz = playerPos.z - item.position.z;
      if (Math.abs(dy) > 2.2) continue;
      const distSq = dx * dx + dz * dz;
      const rSq = item.radius * item.radius;
      if (distSq <= rSq && distSq < bestDistSq) {
        bestDistSq = distSq;
        closest = item;
      }
    }

    // 2. Any individual grandstand or bench seat (exact nearest seat within 1.25m)
    if (!closest && this.seatItems.length > 0) {
      let bestSeatDistSq = Infinity;
      for (const seat of this.seatItems) {
        const dx = playerPos.x - seat.position.x;
        const dy = playerPos.y - seat.position.y;
        const dz = playerPos.z - seat.position.z;
        if (Math.abs(dy) > 1.35) continue;
        const distSq = dx * dx + dz * dz;
        const rSq = seat.radius * seat.radius;
        if (distSq <= rSq && distSq < bestSeatDistSq) {
          bestSeatDistSq = distSq;
          closest = seat;
        }
      }
    }

    const nextId = closest?.id ?? null;
    const nextPrompt = closest?.prompt ?? null;
    const changed = nextId !== this.activeId || nextPrompt !== this.activePrompt;
    this.activeId = nextId;
    this.activePrompt = nextPrompt;
    return { changed, item: closest };
  }
}
