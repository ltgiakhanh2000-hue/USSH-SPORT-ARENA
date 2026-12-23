import {
  ArcRotateCamera,
  Color3,
  Color4,
  DirectionalLight,
  HemisphericLight,
  MeshBuilder,
  Scene,
  StandardMaterial,
  Vector3,
} from "@babylonjs/core";

/**
 * Minimal framework smoke-test scene only.
 * The real USSH Sports Arena environment (built from HinhanhgameUSSH reference photos)
 * will replace this scene in the next milestone.
 */
export function createSmokeScene(scene: Scene, canvas: HTMLCanvasElement): void {
  scene.clearColor = new Color4(0.05, 0.09, 0.16, 1.0);

  const camera = new ArcRotateCamera(
    "smokeCamera",
    -Math.PI / 3,
    Math.PI / 3,
    11,
    new Vector3(0, 1.2, 0),
    scene
  );
  camera.lowerRadiusLimit = 5;
  camera.upperRadiusLimit = 22;
  camera.upperBetaLimit = Math.PI / 2 - 0.05;
  camera.attachControl(canvas, true);

  const hemi = new HemisphericLight("smokeHemi", new Vector3(0, 1, 0), scene);
  hemi.intensity = 0.85;
  hemi.groundColor = new Color3(0.18, 0.25, 0.35);

  const dir = new DirectionalLight("smokeDir", new Vector3(-0.6, -1, 0.5), scene);
  dir.position = new Vector3(10, 18, -10);
  dir.intensity = 0.7;

  const ground = MeshBuilder.CreateGround(
    "smokeGround",
    { width: 16, height: 16, subdivisions: 8 },
    scene
  );
  const groundMat = new StandardMaterial("smokeGroundMat", scene);
  groundMat.diffuseColor = new Color3(0.09, 0.16, 0.26);
  groundMat.specularColor = new Color3(0.05, 0.05, 0.05);
  groundMat.wireframe = false;
  ground.material = groundMat;

  const gridLines = MeshBuilder.CreateGround(
    "smokeGrid",
    { width: 16, height: 16, subdivisions: 8 },
    scene
  );
  gridLines.position.y = 0.01;
  const gridMat = new StandardMaterial("smokeGridMat", scene);
  gridMat.emissiveColor = new Color3(0.16, 0.48, 0.72);
  gridMat.wireframe = true;
  gridMat.alpha = 0.35;
  gridLines.material = gridMat;

  const plinth = MeshBuilder.CreateCylinder(
    "smokePlinth",
    { diameter: 3.2, height: 0.24, tessellation: 32 },
    scene
  );
  plinth.position.y = 0.12;
  const plinthMat = new StandardMaterial("smokePlinthMat", scene);
  plinthMat.diffuseColor = new Color3(0.12, 0.58, 0.82);
  plinthMat.specularColor = new Color3(0.25, 0.25, 0.25);
  plinth.material = plinthMat;

  const cube = MeshBuilder.CreateBox("smokeMarker", { size: 1.45 }, scene);
  cube.position.y = 1.6;
  const cubeMat = new StandardMaterial("smokeMarkerMat", scene);
  cubeMat.diffuseColor = new Color3(0.22, 0.74, 0.97);
  cubeMat.emissiveColor = new Color3(0.04, 0.18, 0.28);
  cubeMat.specularColor = new Color3(0.3, 0.3, 0.3);
  cube.material = cubeMat;

  scene.onBeforeRenderObservable.add(() => {
    const dt = scene.getEngine().getDeltaTime() / 1000;
    cube.rotation.y += dt * 0.65;
    cube.rotation.x += dt * 0.2;
  });
}
