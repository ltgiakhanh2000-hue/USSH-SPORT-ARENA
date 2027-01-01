import {
  ArcRotateCamera,
  MeshBuilder,
  Ray,
  Scene,
  Vector3,
} from "@babylonjs/core";
import type { EmoteId } from "../scenes/arenaLayout";
import type { AvatarAnimState, RiggedAvatarHandle } from "../characters";

export type PlayerActivityMode = "free" | "sit" | "pullup" | "cycling";

export interface PlayerControllerHandle {
  position: Vector3;
  getAnimState: () => AvatarAnimState;
  getActivityMode: () => PlayerActivityMode;
  teleportTo: (pos: Vector3, yaw: number) => void;
  enterSit: (seatPos: Vector3, seatYaw: number) => void;
  enterPullup: (pos: Vector3, yaw: number) => void;
  enterCycling: (pos: Vector3, yaw: number) => void;
  exitActivity: () => void;
  triggerEmote: (emote: EmoteId) => void;
  update: (dt: number) => void;
  dispose: () => void;
}

/**
 * Smooth third-person WASD + Shift + Space controller using:
 * - Invisible collider proxy with moveWithCollisions() for solid wall blocking
 * - Downward ground raycast onto walkable floors & smooth stair ramps (zero snagging!)
 * - Camera-relative movement direction
 */
export function createPlayerController(
  scene: Scene,
  camera: ArcRotateCamera,
  avatar: RiggedAvatarHandle,
  initialPos: Vector3,
  initialYaw: number
): PlayerControllerHandle {
  // Invisible collision proxy (centered around torso)
  const collider = MeshBuilder.CreateBox(
    "playerCollider",
    { width: 0.65, height: 1.7, depth: 0.65 },
    scene
  );
  collider.isVisible = false;
  collider.isPickable = false;
  collider.ellipsoid = new Vector3(0.42, 0.85, 0.42);
  collider.ellipsoidOffset = new Vector3(0, 0.85, 0);
  collider.checkCollisions = true;
  collider.position.copyFrom(initialPos);

  avatar.root.position.copyFrom(initialPos);
  avatar.root.rotation.y = initialYaw;

  const keys = new Set<string>();
  const isTypingInInput = (e: KeyboardEvent) => {
    const tag = (e.target as HTMLElement | null)?.tagName;
    return tag === "INPUT" || tag === "TEXTAREA" || tag === "SELECT";
  };

  const onKeyDown = (e: KeyboardEvent) => {
    if (isTypingInInput(e)) return;
    keys.add(e.code);
  };
  const onKeyUp = (e: KeyboardEvent) => {
    keys.delete(e.code);
  };
  const onBlur = () => keys.clear();

  window.addEventListener("keydown", onKeyDown);
  window.addEventListener("keyup", onKeyUp);
  window.addEventListener("blur", onBlur);

  let verticalVel = 0;
  let grounded = true;
  let activity: PlayerActivityMode = "free";
  let activeEmote: EmoteId | null = null;
  let emoteTimer = 0;
  let returnPos = initialPos.clone();
  let currentAnim: AvatarAnimState = "idle";

  const forward = new Vector3();
  const right = new Vector3();
  const moveVec = new Vector3();
  const rayOrigin = new Vector3();
  const downDir = new Vector3(0, -1, 0);
  const upAxis = new Vector3(0, 1, 0);

  const probeGroundY = (x: number, y: number, z: number): number | null => {
    rayOrigin.set(x, y + 1.35, z);
    const ray = new Ray(rayOrigin, downDir, 3.6);
    const hit = scene.pickWithRay(
      ray,
      (mesh) => mesh.isEnabled() && mesh.metadata?.walkable === true
    );
    if (hit && hit.hit && hit.pickedPoint) {
      return hit.pickedPoint.y;
    }
    return null;
  };

  const exitActivity = () => {
    if (activity !== "free") {
      activity = "free";
      collider.position.copyFrom(returnPos);
      verticalVel = 0;
    }
  };

  const teleportTo = (pos: Vector3, yaw: number) => {
    activity = "free";
    activeEmote = null;
    emoteTimer = 0;
    verticalVel = 0;
    grounded = true;
    collider.position.copyFrom(pos);
    avatar.root.position.copyFrom(pos);
    avatar.root.rotation.y = yaw;
  };

  const enterSit = (seatPos: Vector3, seatYaw: number) => {
    if (activity === "free") {
      returnPos = collider.position.clone();
    }
    activity = "sit";
    activeEmote = null;
    verticalVel = 0;
    collider.position.copyFrom(seatPos);
    avatar.root.position.copyFrom(seatPos);
    avatar.root.rotation.y = seatYaw;
  };

  const enterPullup = (pos: Vector3, yaw: number) => {
    if (activity === "free") {
      returnPos = collider.position.clone();
    }
    activity = "pullup";
    activeEmote = null;
    verticalVel = 0;
    collider.position.copyFrom(pos);
    avatar.root.position.copyFrom(pos);
    avatar.root.rotation.y = yaw;
  };

  const enterCycling = (pos: Vector3, yaw: number) => {
    if (activity === "free") {
      returnPos = collider.position.clone();
    }
    activity = "cycling";
    activeEmote = null;
    verticalVel = 0;
    collider.position.copyFrom(pos);
    avatar.root.position.copyFrom(pos);
    avatar.root.rotation.y = yaw;
  };

  const triggerEmote = (emote: EmoteId) => {
    activeEmote = emote;
    emoteTimer = emote.startsWith("dance_") ? 7.0 : 3.0;
  };

  const update = (dtRaw: number) => {
    const dt = Math.min(dtRaw, 0.05);

    if (activity !== "free") {
      if (keys.has("Space") || keys.has("KeyW") || keys.has("KeyA") || keys.has("KeyS") || keys.has("KeyD")) {
        exitActivity();
      } else {
        currentAnim = activity;
        avatar.root.position.copyFrom(collider.position);
        avatar.update(dt, currentAnim);
        return;
      }
    }

    // Camera-relative horizontal basis
    forward.set(
      camera.target.x - camera.position.x,
      0,
      camera.target.z - camera.position.z
    );
    if (forward.lengthSquared() < 1e-4) {
      forward.set(0, 0, -1);
    } else {
      forward.normalize();
    }
    Vector3.CrossToRef(upAxis, forward, right);
    right.normalize();

    let inF = 0;
    let inR = 0;
    if (keys.has("KeyW") || keys.has("ArrowUp")) inF += 1;
    if (keys.has("KeyS") || keys.has("ArrowDown")) inF -= 1;
    if (keys.has("KeyD") || keys.has("ArrowRight")) inR += 1;
    if (keys.has("KeyA") || keys.has("ArrowLeft")) inR -= 1;

    const moving = inF !== 0 || inR !== 0;
    const sprinting = keys.has("ShiftLeft") || keys.has("ShiftRight");
    const speed = sprinting ? 8.4 : 5.2;

    if (moving) {
      // Moving cancels temporary emotes naturally
      activeEmote = null;
      emoteTimer = 0;
      moveVec.set(
        forward.x * inF + right.x * inR,
        0,
        forward.z * inF + right.z * inR
      );
      moveVec.normalize().scaleInPlace(speed * dt);
      collider.moveWithCollisions(moveVec);

      // Smoothly rotate avatar toward movement direction
      const targetYaw = Math.atan2(moveVec.x, moveVec.z);
      let diff = targetYaw - avatar.root.rotation.y;
      while (diff > Math.PI) diff -= Math.PI * 2;
      while (diff < -Math.PI) diff += Math.PI * 2;
      avatar.root.rotation.y += diff * Math.min(1, dt * 13);
    }

    // Vertical physics + smooth stair ramp snapping
    if (grounded && keys.has("Space")) {
      verticalVel = 6.2;
      grounded = false;
      activeEmote = null;
    }

    const groundY = probeGroundY(
      collider.position.x,
      collider.position.y,
      collider.position.z
    );

    if (!grounded) {
      verticalVel -= 17.5 * dt;
      collider.position.y += verticalVel * dt;
      if (groundY !== null && collider.position.y <= groundY && verticalVel <= 0) {
        collider.position.y = groundY;
        verticalVel = 0;
        grounded = true;
      }
    } else if (groundY !== null) {
      // Smoothly follow slopes & stair ramps up or down
      const deltaY = groundY - collider.position.y;
      if (Math.abs(deltaY) < 1.15) {
        collider.position.y += deltaY * Math.min(1, dt * 20);
      } else {
        grounded = false;
      }
    } else {
      grounded = false;
    }

    // Soft world boundary containment
    collider.position.x = Math.max(-44, Math.min(44, collider.position.x));
    collider.position.z = Math.max(-30, Math.min(44, collider.position.z));
    if (collider.position.y < -3) {
      teleportTo(new Vector3(0, 0.05, 32.5), Math.PI);
    }

    avatar.root.position.copyFrom(collider.position);

    // Choose animation state
    if (!grounded) {
      currentAnim = "jump";
    } else if (moving) {
      currentAnim = sprinting ? "run" : "walk";
    } else if (activeEmote) {
      emoteTimer -= dt;
      currentAnim = activeEmote;
      if (emoteTimer <= 0) {
        activeEmote = null;
      }
    } else {
      currentAnim = "idle";
    }

    avatar.update(dt, currentAnim);
  };

  return {
    get position() {
      return collider.position;
    },
    getAnimState: () => currentAnim,
    getActivityMode: () => activity,
    teleportTo,
    enterSit,
    enterPullup,
    enterCycling,
    exitActivity,
    triggerEmote,
    update,
    dispose: () => {
      window.removeEventListener("keydown", onKeyDown);
      window.removeEventListener("keyup", onKeyUp);
      window.removeEventListener("blur", onBlur);
      collider.dispose();
    },
  };
}
