import { ArcRotateCamera, Ray, Scene, Vector3 } from "@babylonjs/core";

export interface ThirdPersonCameraHandle {
  camera: ArcRotateCamera;
  update: (dt: number, playerPos: Vector3) => void;
  setPointerLock: (enabled: boolean) => void;
  isPointerLocked: () => boolean;
  setYawBehindPlayer: (playerYaw: number) => void;
  dispose: () => void;
}

/**
 * Smooth third-person ArcRotateCamera:
 * - Mouse drag orbits freely by default (never traps cursor when using UI).
 * - Optional Pointer Lock mode toggles via button or pressing 'L'.
 * - Scroll wheel zooms between 3.6m and 15m.
 * - Soft raycast pullback keeps camera inside walls/roofs when exploring indoors.
 */
export function createThirdPersonCamera(
  scene: Scene,
  canvas: HTMLCanvasElement,
  initialPlayerPos: Vector3,
  initialPlayerYaw: number
): ThirdPersonCameraHandle {
  const initialTarget = initialPlayerPos.add(new Vector3(0, 1.48, 0));
  // ArcRotate alpha: camera sits behind player opposite to facing direction (sin(yaw), 0, cos(yaw))
  const startAlpha = -Math.PI / 2 - initialPlayerYaw;

  const camera = new ArcRotateCamera(
    "thirdPersonCam",
    startAlpha,
    1.26,
    7.4,
    initialTarget.clone(),
    scene
  );
  camera.minZ = 0.2;
  camera.maxZ = 300;
  camera.lowerRadiusLimit = 2.6;
  camera.upperRadiusLimit = 18.0;
  camera.lowerBetaLimit = 0.14;
  // Allow looking freely upward toward the roof, trusses, sun & sky clouds (~139 deg)
  camera.upperBetaLimit = 2.42;
  camera.wheelDeltaPercentage = 0.025;
  camera.panningSensibility = 0; // Disable right-click panning
  camera.angularSensibilityX = 520;
  camera.angularSensibilityY = 520;
  camera.inertia = 0.78;
  camera.attachControl(canvas, true);

  let desiredRadius = camera.radius;
  let userScrolling = false;
  let pointerLocked = false;

  const onWheel = () => {
    userScrolling = true;
  };
  canvas.addEventListener("wheel", onWheel, { passive: true });

  const onPointerLockChange = () => {
    pointerLocked = document.pointerLockElement === canvas;
  };
  document.addEventListener("pointerlockchange", onPointerLockChange);

  const onMouseMove = (e: MouseEvent) => {
    if (!pointerLocked) return;
    camera.alpha -= e.movementX * 0.0042;
    camera.beta = Math.max(
      camera.lowerBetaLimit ?? 0.14,
      Math.min(camera.upperBetaLimit ?? 2.42, camera.beta - e.movementY * 0.0038)
    );
  };
  window.addEventListener("mousemove", onMouseMove);

  const smoothTarget = initialTarget.clone();
  const desiredTarget = new Vector3();
  const camDir = new Vector3();

  const update = (dt: number, playerPos: Vector3) => {
    if (userScrolling) {
      desiredRadius = Math.max(
        camera.lowerRadiusLimit ?? 3.2,
        Math.min(camera.upperRadiusLimit ?? 18.0, camera.radius)
      );
      userScrolling = false;
    }

    desiredTarget.set(playerPos.x, playerPos.y + 1.48, playerPos.z);
    const followLerp = 1 - Math.exp(-Math.min(dt, 0.05) * 11);
    Vector3.LerpToRef(smoothTarget, desiredTarget, followLerp, smoothTarget);
    camera.target.copyFrom(smoothTarget);

    // Wall & floor collision pullback so tilting low to look upward never clips underground
    camDir.copyFrom(camera.position).subtractInPlace(smoothTarget);
    const currentLen = camDir.length();
    if (currentLen > 0.1) {
      camDir.scaleInPlace(1 / currentLen);
      const ray = new Ray(smoothTarget, camDir, desiredRadius);
      const hit = scene.pickWithRay(
        ray,
        (mesh) =>
          mesh.isEnabled() &&
          (mesh.metadata?.camBlock === true || mesh.metadata?.walkable === true)
      );
      const targetRad =
        hit && hit.hit && hit.distance < desiredRadius - 0.25
          ? Math.max(1.65, hit.distance - 0.30)
          : desiredRadius;
      camera.radius += (targetRad - camera.radius) * Math.min(1, dt * 14);
    }
  };

  const setPointerLock = (enabled: boolean) => {
    if (enabled && document.pointerLockElement !== canvas) {
      try {
        void canvas.requestPointerLock?.();
      } catch {
        // Silently ignore if browser denies pointer lock
      }
    } else if (!enabled && document.pointerLockElement === canvas) {
      document.exitPointerLock?.();
    }
  };

  const setYawBehindPlayer = (playerYaw: number) => {
    camera.alpha = -Math.PI / 2 - playerYaw;
    camera.beta = 1.26;
  };

  return {
    camera,
    update,
    setPointerLock,
    isPointerLocked: () => pointerLocked,
    setYawBehindPlayer,
    dispose: () => {
      canvas.removeEventListener("wheel", onWheel);
      document.removeEventListener("pointerlockchange", onPointerLockChange);
      window.removeEventListener("mousemove", onMouseMove);
      if (document.pointerLockElement === canvas) {
        document.exitPointerLock?.();
      }
    },
  };
}
