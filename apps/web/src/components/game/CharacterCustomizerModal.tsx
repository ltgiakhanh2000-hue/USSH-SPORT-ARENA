"use client";

import { useEffect, useRef, useState } from "react";
import {
  ArcRotateCamera,
  Color3,
  Color4,
  DirectionalLight,
  Engine,
  HemisphericLight,
  MeshBuilder,
  Scene,
  StandardMaterial,
  Vector3,
} from "@babylonjs/core";
import {
  BODY_OPTIONS,
  DEFAULT_HAIR_BY_GENDER,
  GENDER_OPTIONS,
  HAIR_COLORS,
  HAIR_OPTIONS,
  SKIN_TONES,
  createRiggedAvatar,
  ensureDaylightPbrEnvironment,
  randomAppearance,
  type AvatarAnimState,
  type CharacterAppearance,
  type CharacterGender,
  type RiggedAvatarHandle,
} from "@/game/characters";

interface CharacterCustomizerModalProps {
  initialAppearance: CharacterAppearance;
  onSave: (appearance: CharacterAppearance) => void;
  onClose: () => void;
}

const PREVIEW_POSES: Array<{ id: AvatarAnimState; label: string }> = [
  { id: "idle", label: "Đứng" },
  { id: "walk", label: "Đi bộ" },
  { id: "run", label: "Chạy" },
  { id: "wave", label: "Vẫy tay" },
  { id: "clap", label: "Vỗ tay" },
  { id: "dance_callback", label: "Call Back" },
  { id: "dance_apple", label: "Apple Pop" },
  { id: "dance_shuffle", label: "Shuffle" },
];

export default function CharacterCustomizerModal({
  initialAppearance,
  onSave,
  onClose,
}: CharacterCustomizerModalProps) {
  const [draft, setDraft] = useState<CharacterAppearance>(initialAppearance);
  const [hairTab, setHairTab] = useState<CharacterGender>(
    initialAppearance.gender
  );
  const [previewPose, setPreviewPose] = useState<AvatarAnimState>("idle");

  const canvasRef = useRef<HTMLCanvasElement | null>(null);
  const avatarRef = useRef<RiggedAvatarHandle | null>(null);
  const poseRef = useRef<AvatarAnimState>("idle");

  useEffect(() => {
    poseRef.current = previewPose;
  }, [previewPose]);

  useEffect(() => {
    avatarRef.current?.applyAppearance(draft);
  }, [draft]);

  // Embedded isolated 3D live preview scene
  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;

    const engine = new Engine(canvas, true, { adaptToDeviceRatio: true });
    const scene = new Scene(engine);
    scene.clearColor = new Color4(0.88, 0.94, 0.99, 1.0);
    scene.imageProcessingConfiguration.toneMappingEnabled = true;
    scene.imageProcessingConfiguration.toneMappingType = 1;
    scene.imageProcessingConfiguration.exposure = 1.05;
    ensureDaylightPbrEnvironment(scene);

    const camera = new ArcRotateCamera(
      "previewCam",
      Math.PI / 2, // Facing straight at front (+Z) of character
      1.38,
      3.15,
      new Vector3(0, 0.90, 0),
      scene
    );
    camera.lowerRadiusLimit = 1.65;
    camera.upperRadiusLimit = 4.6;
    camera.lowerBetaLimit = 0.55;
    camera.upperBetaLimit = 1.68;
    camera.panningSensibility = 0;
    camera.attachControl(canvas, true);

    const hemi = new HemisphericLight("prevHemi", new Vector3(0, 1, 0), scene);
    hemi.intensity = 1.05;
    hemi.groundColor = new Color3(0.68, 0.76, 0.88);

    const key = new DirectionalLight(
      "prevKey",
      new Vector3(-0.45, -0.65, -0.65),
      scene
    );
    key.position = new Vector3(4, 6, 5);
    key.intensity = 1.15;

    // Circular campus-themed pedestal
    const pedestal = MeshBuilder.CreateCylinder(
      "prevPedestal",
      { diameter: 1.5, height: 0.14, tessellation: 32 },
      scene
    );
    pedestal.position.y = -0.07;
    const pedMat = new StandardMaterial("prevPedMat", scene);
    pedMat.diffuseColor = Color3.FromHexString("#2596be");
    pedMat.specularColor = new Color3(0.25, 0.3, 0.35);
    pedestal.material = pedMat;

    const pedRim = MeshBuilder.CreateTorus(
      "prevPedRim",
      { diameter: 1.52, thickness: 0.045, tessellation: 32 },
      scene
    );
    pedRim.position.y = 0.004;
    const rimMat = new StandardMaterial("prevRimMat", scene);
    rimMat.diffuseColor = Color3.FromHexString("#ffffff");
    pedestal.receiveShadows = true;
    pedRim.material = rimMat;

    const avatar = createRiggedAvatar(scene, {
      name: "previewAvatar",
      appearance: initialAppearance,
      scale: 1.0,
    });
    avatarRef.current = avatar;

    const obs = scene.onBeforeRenderObservable.add(() => {
      const dt = Math.min(engine.getDeltaTime() / 1000, 0.05);
      avatar.update(dt, poseRef.current);
    });

    engine.runRenderLoop(() => {
      scene.render();
    });

    const handleResize = () => engine.resize();
    window.addEventListener("resize", handleResize);

    return () => {
      window.removeEventListener("resize", handleResize);
      scene.onBeforeRenderObservable.remove(obs);
      engine.stopRenderLoop();
      avatar.dispose();
      avatarRef.current = null;
      scene.dispose();
      engine.dispose();
    };
    // Mount once per modal open; live changes flow through avatarRef.current.applyAppearance()
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const handleSelectGender = (gender: CharacterGender) => {
    setHairTab(gender);
    setDraft((prev) => {
      const curHair = HAIR_OPTIONS.find((h) => h.id === prev.hairId);
      const nextHair =
        curHair && curHair.gender === gender
          ? prev.hairId
          : DEFAULT_HAIR_BY_GENDER[gender];
      return { ...prev, gender, hairId: nextHair };
    });
  };

  const filteredHairs = HAIR_OPTIONS.filter((h) => h.gender === hairTab);
  const maleCount = HAIR_OPTIONS.filter((h) => h.gender === "male").length;
  const femaleCount = HAIR_OPTIONS.filter((h) => h.gender === "female").length;

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/45 p-3 backdrop-blur-sm sm:p-5">
      <div className="flex max-h-[92dvh] w-full max-w-4xl flex-col overflow-hidden rounded-3xl border border-white/90 bg-white/96 shadow-2xl">
        {/* Header */}
        <div className="flex items-center justify-between border-b border-slate-100 px-5 py-3.5 sm:px-6">
          <div>
            <h2 className="text-lg font-bold text-sky-950">
              Tùy chỉnh Nhân vật
            </h2>
            <p className="text-xs text-slate-600">
              Nhân vật có khung xương 23 xương · 12 hoạt ảnh mượt · 12 kiểu tóc rời thay trực tiếp · 3 đồng phục VNU-HCM
            </p>
          </div>
          <button
            type="button"
            onClick={onClose}
            className="rounded-xl bg-slate-100 px-3 py-1.5 text-xs font-semibold text-slate-700 hover:bg-slate-200"
          >
            Đóng (Esc)
          </button>
        </div>

        {/* Body: Left 3D Preview + Right Option Controls */}
        <div className="grid flex-1 gap-5 overflow-y-auto p-5 md:grid-cols-[0.95fr_1.15fr] sm:p-6">
          {/* Left: Live 3D Character Preview */}
          <div className="flex flex-col gap-3">
            <div className="relative h-72 w-full overflow-hidden rounded-2xl border border-sky-200 bg-gradient-to-b from-sky-100 to-sky-200/70 shadow-inner md:h-96">
              <canvas
                ref={canvasRef}
                className="block h-full w-full cursor-grab outline-none active:cursor-grabbing"
                aria-label="Nhân vật xem trước 3D"
              />
              <div className="pointer-events-none absolute left-3 top-3 rounded-full bg-white/85 px-2.5 py-1 text-[11px] font-semibold text-sky-900 shadow-sm">
                Khung xương 3D · Kéo xoay 360° · Cuộn để zoom
              </div>
            </div>

            {/* Preview Pose Switcher (real skeletal animations!) */}
            <div className="grid grid-cols-4 gap-1.5">
              {PREVIEW_POSES.map((p) => (
                <button
                  key={p.id}
                  type="button"
                  onClick={() => setPreviewPose(p.id)}
                  className={`rounded-xl border px-2 py-1.5 text-[11px] font-semibold transition ${
                    previewPose === p.id
                      ? "border-sky-500 bg-sky-500 text-white"
                      : "border-slate-200 bg-slate-50 text-slate-700 hover:border-sky-300"
                  }`}
                >
                  {p.label}
                </button>
              ))}
            </div>
          </div>

          {/* Right: Customization Options */}
          <div className="flex flex-col gap-4">
            {/* Gender */}
            <section>
              <h3 className="mb-2 text-xs font-bold uppercase tracking-wider text-slate-500">
                Giới tính nhân vật
              </h3>
              <div className="grid grid-cols-2 gap-2">
                {GENDER_OPTIONS.map((g) => {
                  const active = draft.gender === g.id;
                  return (
                    <button
                      key={g.id}
                      type="button"
                      onClick={() => handleSelectGender(g.id)}
                      className={`rounded-xl border px-3 py-2 text-xs font-bold transition ${
                        active
                          ? "border-sky-500 bg-sky-50 text-sky-900 shadow-sm"
                          : "border-slate-200 bg-white text-slate-700 hover:border-sky-300"
                      }`}
                    >
                      {g.id === "male" ? "👦 Sinh viên Nam" : "👧 Sinh viên Nữ"}
                    </button>
                  );
                })}
              </div>
            </section>

            {/* Uniform / Body */}
            <section>
              <h3 className="mb-2 text-xs font-bold uppercase tracking-wider text-slate-500">
                Kiểu áo đồng phục
              </h3>
              <div className="grid gap-1.5">
                {BODY_OPTIONS.map((opt) => {
                  const active = draft.bodyId === opt.id;
                  return (
                    <button
                      key={opt.id}
                      type="button"
                      onClick={() =>
                        setDraft((d) => ({ ...d, bodyId: opt.id }))
                      }
                      className={`flex items-center gap-3 rounded-xl border px-3 py-2 text-left transition ${
                        active
                          ? "border-sky-500 bg-sky-50 shadow-sm"
                          : "border-slate-200 bg-white hover:border-sky-300"
                      }`}
                    >
                      <span
                        className="h-6 w-6 shrink-0 rounded-full border border-slate-300"
                        style={{ backgroundColor: opt.swatchHex }}
                      />
                      <div>
                        <div className="text-xs font-bold text-slate-900">
                          {opt.label}
                        </div>
                        <div className="text-[11px] text-slate-600">
                          {opt.description}
                        </div>
                      </div>
                    </button>
                  );
                })}
              </div>
            </section>

            {/* Modular Hair Style (swapped live onto hair_socket) */}
            <section>
              <div className="mb-2 flex items-center justify-between">
                <h3 className="text-xs font-bold uppercase tracking-wider text-slate-500">
                  Kiểu tóc rời (hair_socket)
                </h3>
                <div className="flex rounded-lg bg-slate-100 p-0.5 text-[11px] font-semibold">
                  <button
                    type="button"
                    onClick={() => setHairTab("male")}
                    className={`rounded-md px-2.5 py-1 transition ${
                      hairTab === "male"
                        ? "bg-white text-sky-900 shadow-sm"
                        : "text-slate-600"
                    }`}
                  >
                    Tóc Nam ({maleCount})
                  </button>
                  <button
                    type="button"
                    onClick={() => setHairTab("female")}
                    className={`rounded-md px-2.5 py-1 transition ${
                      hairTab === "female"
                        ? "bg-white text-sky-900 shadow-sm"
                        : "text-slate-600"
                    }`}
                  >
                    Tóc Nữ ({femaleCount})
                  </button>
                </div>
              </div>
              <div className="grid grid-cols-2 gap-1.5 sm:grid-cols-3">
                {filteredHairs.map((h) => {
                  const active = draft.hairId === h.id;
                  return (
                    <button
                      key={h.id}
                      type="button"
                      onClick={() =>
                        setDraft((d) => ({ ...d, hairId: h.id }))
                      }
                      className={`rounded-xl border px-2.5 py-2 text-center text-[11px] font-semibold transition ${
                        active
                          ? "border-sky-500 bg-sky-50 text-sky-900 shadow-sm"
                          : "border-slate-200 bg-slate-50/70 text-slate-700 hover:border-sky-300"
                      }`}
                    >
                      <span className="mr-1 rounded bg-slate-200/70 px-1 py-0.5 text-[10px] font-bold text-slate-600">
                        {h.code}
                      </span>
                      {h.label}
                    </button>
                  );
                })}
              </div>
            </section>

            {/* Hair Color */}
            <section>
              <h3 className="mb-2 text-xs font-bold uppercase tracking-wider text-slate-500">
                Màu tóc
              </h3>
              <div className="flex flex-wrap gap-2">
                {HAIR_COLORS.map((swatch) => {
                  const active =
                    draft.hairHex.toLowerCase() === swatch.hex.toLowerCase();
                  return (
                    <button
                      key={swatch.hex}
                      type="button"
                      onClick={() =>
                        setDraft((d) => ({ ...d, hairHex: swatch.hex }))
                      }
                      title={swatch.label}
                      className={`h-8 w-8 rounded-full border-2 transition ${
                        active
                          ? "scale-110 border-sky-500 ring-2 ring-sky-200"
                          : "border-white shadow hover:scale-105"
                      }`}
                      style={{ backgroundColor: swatch.hex }}
                    />
                  );
                })}
              </div>
            </section>

            {/* Skin Tone */}
            <section>
              <h3 className="mb-2 text-xs font-bold uppercase tracking-wider text-slate-500">
                Màu da
              </h3>
              <div className="flex flex-wrap gap-2">
                {SKIN_TONES.map((swatch) => {
                  const active =
                    draft.skinHex.toLowerCase() === swatch.hex.toLowerCase();
                  return (
                    <button
                      key={swatch.hex}
                      type="button"
                      onClick={() =>
                        setDraft((d) => ({ ...d, skinHex: swatch.hex }))
                      }
                      title={swatch.label}
                      className={`h-8 w-8 rounded-full border-2 transition ${
                        active
                          ? "scale-110 border-sky-500 ring-2 ring-sky-200"
                          : "border-white shadow hover:scale-105"
                      }`}
                      style={{ backgroundColor: swatch.hex }}
                    />
                  );
                })}
              </div>
            </section>
          </div>
        </div>

        {/* Footer Actions */}
        <div className="flex flex-wrap items-center justify-between gap-2 border-t border-slate-100 bg-slate-50/70 px-5 py-3.5 sm:px-6">
          <button
            type="button"
            onClick={() => {
              const next = randomAppearance();
              setDraft(next);
              setHairTab(next.gender);
            }}
            className="rounded-xl border border-slate-200 bg-white px-3.5 py-2 text-xs font-semibold text-slate-700 hover:bg-slate-100"
          >
            🎲 Ngẫu nhiên
          </button>

          <div className="flex items-center gap-2.5">
            <button
              type="button"
              onClick={onClose}
              className="rounded-xl border border-slate-200 bg-white px-4 py-2 text-xs font-semibold text-slate-700 hover:bg-slate-100"
            >
              Hủy
            </button>
            <button
              type="button"
              onClick={() => onSave(draft)}
              className="rounded-xl bg-sky-600 px-5 py-2 text-xs font-bold text-white shadow-sm transition hover:bg-sky-700"
            >
              Lưu nhân vật
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}
