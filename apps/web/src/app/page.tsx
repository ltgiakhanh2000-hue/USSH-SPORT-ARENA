import Link from "next/link";
import { DEFAULT_PORTS, SPORTS_CATALOG } from "@ussh/shared";

const HIGHLIGHTS = [
  {
    icon: "🏛️",
    title: "Kiến trúc bám sát ảnh thực tế",
    desc: "Mái cong đôi xanh dương, vách kính lớn, cầu thang cong ngoài trời, hệ giàn thép cong và khán đài ghế xanh – đỏ kèm chữ USSH 3D.",
  },
  {
    icon: "🚪",
    title: "Lối vào trung tâm mở hoàn toàn",
    desc: "Đã bỏ màn chắn tại lối vào: bạn có thể đi bộ liền mạch từ sân trước vào mặt sân đa năng, leo lên khán đài và hành lang tầng trên.",
  },
  {
    icon: "👕",
    title: "Nhân vật & đồng phục VNU-HCM",
    desc: "Tạo hình sinh viên thân thiện với 3 mẫu đồng phục thực tế (2 mẫu áo Polo VNU-HCM trắng và áo thể dục xanh than), kèm biểu cảm và 6 NPC.",
  },
];

export default function HomePage() {
  return (
    <main className="min-h-dvh bg-gradient-to-b from-sky-100 via-sky-50 to-emerald-50/70 text-slate-900">
      <div className="mx-auto flex max-w-6xl flex-col gap-12 px-6 py-14 sm:py-20">
        {/* Hero */}
        <header className="grid items-center gap-8 lg:grid-cols-[1.2fr_0.8fr]">
          <div className="flex flex-col gap-5">
            <div className="flex flex-wrap items-center gap-2.5">
              <span className="rounded-full border border-sky-300 bg-white/85 px-3 py-1 text-xs font-semibold text-sky-800 shadow-sm">
                Bản thiết kế lại · Sảnh chờ mở 3D
              </span>
              <span className="text-xs font-medium text-slate-600">
                Babylon.js 9 · Blender 5 GLB · Colyseus 0.18
              </span>
            </div>

            <h1 className="text-4xl font-extrabold tracking-tight text-sky-950 sm:text-5xl">
              USSH Virtual Sports Arena
            </h1>

            <p className="max-w-2xl text-base leading-relaxed text-slate-700">
              Trung tâm thể thao ảo góc nhìn thứ ba lấy cảm hứng từ Nhà thi đấu đa năng USSH.
              Khám phá khuôn viên xanh ngoài trời, bước thẳng qua cổng chính mở rộng vào sân đấu
              xanh dương – xanh lá bóng sáng, leo lên khán đài ghế xanh – đỏ và chuẩn bị cho 6 môn
              thể thao multiplayer.
            </p>

            <div className="flex flex-wrap items-center gap-3 pt-1">
              <Link
                href="/play"
                className="inline-flex items-center gap-2 rounded-2xl bg-sky-600 px-6 py-3 text-sm font-bold text-white shadow-md shadow-sky-600/20 transition hover:bg-sky-700"
              >
                Vào tham quan Nhà thi đấu (/play) →
              </Link>
              <span className="rounded-xl border border-emerald-200 bg-emerald-50/90 px-3.5 py-2 text-xs font-semibold text-emerald-800">
                ✓ Không có màn chắn lối vào
              </span>
            </div>
          </div>

          <div className="rounded-3xl border border-white/90 bg-white/80 p-6 shadow-xl shadow-sky-900/5 backdrop-blur-md">
            <div className="mb-3 text-xs font-bold uppercase tracking-wider text-sky-700">
              Điểm nâng cấp nổi bật
            </div>
            <div className="flex flex-col gap-4">
              {HIGHLIGHTS.map((item) => (
                <div key={item.title} className="flex gap-3">
                  <span className="flex h-10 w-10 shrink-0 items-center justify-center rounded-2xl bg-sky-50 text-lg">
                    {item.icon}
                  </span>
                  <div>
                    <div className="text-sm font-bold text-slate-900">{item.title}</div>
                    <p className="mt-0.5 text-xs leading-relaxed text-slate-600">{item.desc}</p>
                  </div>
                </div>
              ))}
            </div>
          </div>
        </header>

        {/* 6 Sports Directory */}
        <section className="flex flex-col gap-4">
          <div className="flex flex-wrap items-end justify-between gap-2">
            <h2 className="text-lg font-bold text-sky-950">
              Quy hoạch 6 khu vực thể thao riêng biệt
            </h2>
            <span className="text-xs text-slate-600">
              Đồng bộ từ <code className="rounded bg-white px-1.5 py-0.5">@ussh/shared</code>
            </span>
          </div>
          <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
            {SPORTS_CATALOG.map((sport) => (
              <div
                key={sport.id}
                className="rounded-2xl border border-white/90 bg-white/85 p-4 shadow-sm transition hover:border-sky-300 hover:shadow-md"
              >
                <div className="text-sm font-bold text-slate-900">{sport.label}</div>
                <div className="mt-2 flex items-center justify-between text-xs font-medium text-sky-800">
                  <span className="rounded-lg bg-sky-50 px-2 py-0.5">{sport.courtsLabel}</span>
                  <span className="text-slate-600">{sport.capacityLabel}</span>
                </div>
              </div>
            ))}
          </div>
        </section>

        {/* Quick Local Ports */}
        <footer className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-white/80 bg-white/70 px-5 py-4 text-xs text-slate-600 backdrop-blur-sm">
          <span className="font-semibold text-slate-800">Cổng development mặc định:</span>
          <div className="flex flex-wrap gap-5">
            <span>Web: localhost:{DEFAULT_PORTS.WEB}</span>
            <span>Colyseus: localhost:{DEFAULT_PORTS.SERVER}</span>
            <span>PostgreSQL (Docker): 127.0.0.1:{DEFAULT_PORTS.POSTGRES}</span>
          </div>
        </footer>
      </div>
    </main>
  );
}
