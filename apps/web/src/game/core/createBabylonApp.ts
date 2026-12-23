import { Engine, Scene } from "@babylonjs/core";

export interface BabylonAppHandle {
  engine: Engine;
  scene: Scene;
  dispose: () => void;
}

export interface CreateBabylonAppOptions {
  canvas: HTMLCanvasElement;
  setupScene: (scene: Scene, canvas: HTMLCanvasElement) => void;
  onContextLost?: () => void;
  onContextRestored?: () => void;
}

/**
 * Browser-only Babylon.js Engine + Scene lifecycle wrapper.
 * Ensures clean resize handling, WebGL context loss callbacks,
 * and deterministic disposal on React unmount / Strict Mode remount.
 */
export function createBabylonApp({
  canvas,
  setupScene,
  onContextLost,
  onContextRestored,
}: CreateBabylonAppOptions): BabylonAppHandle {
  const engine = new Engine(canvas, true, {
    preserveDrawingBuffer: false,
    stencil: true,
    adaptToDeviceRatio: true,
  });

  const scene = new Scene(engine);
  setupScene(scene, canvas);

  const handleResize = () => {
    engine.resize();
  };

  const handleContextLost = (event: Event) => {
    event.preventDefault();
    console.warn("[babylon] WebGL context lost");
    onContextLost?.();
  };

  const handleContextRestored = () => {
    console.info("[babylon] WebGL context restored");
    onContextRestored?.();
  };

  window.addEventListener("resize", handleResize);
  canvas.addEventListener("webglcontextlost", handleContextLost);
  canvas.addEventListener("webglcontextrestored", handleContextRestored);

  engine.runRenderLoop(() => {
    scene.render();
  });

  let disposed = false;
  return {
    engine,
    scene,
    dispose: () => {
      if (disposed) return;
      disposed = true;
      engine.stopRenderLoop();
      window.removeEventListener("resize", handleResize);
      canvas.removeEventListener("webglcontextlost", handleContextLost);
      canvas.removeEventListener("webglcontextrestored", handleContextRestored);
      scene.dispose();
      engine.dispose();
    },
  };
}
