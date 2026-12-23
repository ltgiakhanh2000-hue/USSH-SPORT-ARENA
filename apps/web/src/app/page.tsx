import Link from "next/link";
import { DEFAULT_PORTS, SPORTS_CATALOG } from "@ussh/shared";

export default function HomePage() {
  return (
    <main className="min-h-dvh bg-slate-950 text-slate-100">
      <div className="mx-auto flex max-w-5xl flex-col gap-10 px-6 py-16">
        <header className="flex flex-col gap-4 border-b border-slate-800 pb-8">
          <div className="flex items-center gap-3">
            <span className="rounded-full border border-sky-500/40 bg-sky-500/10 px-3 py-1 text-xs font-medium text-sky-300">
              Framework Scaffold · v0.1
            </span>
            <span className="text-xs text-slate-400">
              Next.js App Router · Babylon.js · Colyseus 0.18 · PostgreSQL
            </span>
          </div>
          <h1 className="text-4xl font-bold tracking-tight text-white">
            USSH Virtual Sports Arena
          </h1>
          <p className="max-w-2xl text-base leading-relaxed text-slate-300">
            Nền móng monorepo cho trung tâm thể thao ảo chạy trên trình duyệt. Ở bước hiện tại,
            giao diện và scene 3D chỉ phục vụ nghiệm thu kỹ thuật; bản đồ dựa trên ảnh thực tế
            và gameplay 6 môn sẽ được xây dựng ở các mốc tiếp theo.
          </p>
          <div className="pt-2">
            <Link
              href="/play"
              className="inline-flex items-center rounded-xl bg-sky-600 px-5 py-2.5 text-sm font-semibold text-white transition hover:bg-sky-500"
            >
              Mở Babylon.js Smoke Test (/play) →
            </Link>
          </div>
        </header>

        <section className="flex flex-col gap-4">
          <h2 className="text-sm font-semibold uppercase tracking-wider text-slate-400">
            Danh mục môn thể thao từ @ussh/shared
          </h2>
          <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
            {SPORTS_CATALOG.map((sport) => (
              <div
                key={sport.id}
                className="rounded-xl border border-slate-800 bg-slate-900/60 p-4"
              >
                <div className="text-sm font-semibold text-slate-100">{sport.label}</div>
                <div className="mt-1.5 flex items-center justify-between text-xs text-slate-400">
                  <span>{sport.courtsLabel}</span>
                  <span>{sport.capacityLabel}</span>
                </div>
              </div>
            ))}
          </div>
        </section>

        <section className="rounded-xl border border-slate-800 bg-slate-900/40 p-5 text-xs text-slate-400">
          <div className="font-semibold text-slate-200">Cổng development mặc định</div>
          <div className="mt-2 flex flex-wrap gap-6">
            <span>Web (Next.js): localhost:{DEFAULT_PORTS.WEB}</span>
            <span>Game Server (Colyseus): localhost:{DEFAULT_PORTS.SERVER}</span>
            <span>Database (PostgreSQL Docker): 127.0.0.1:{DEFAULT_PORTS.POSTGRES}</span>
          </div>
        </section>
      </div>
    </main>
  );
}
