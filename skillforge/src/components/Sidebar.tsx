"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { setProfile, useClassroom, type Role } from "@/lib/classroom";
import { streaks, useProgress } from "@/lib/progress";

const STUDENT = [
  { href: "/", label: "Learn", icon: "📚", match: (p: string) => p === "/" || p.startsWith("/learn") || p.startsWith("/review") || p.startsWith("/photo") },
  { href: "/cards", label: "My cards", icon: "🃏", match: (p: string) => p.startsWith("/cards") || p.startsWith("/cheatsheet") },
  { href: "/progress", label: "Progress", icon: "🔥", match: (p: string) => p.startsWith("/progress") },
];

const TEACHER = [
  { href: "/teacher", label: "Class", icon: "🏫", match: (p: string) => p === "/teacher" },
  { href: "/teacher/assignments", label: "Assignments", icon: "📌", match: (p: string) => p.startsWith("/teacher/assignments") },
  { href: "/teacher/questions", label: "Questions", icon: "🙋", match: (p: string) => p.startsWith("/teacher/questions") },
];

export default function Sidebar({ role, name }: { role: Role; name: string }) {
  const pathname = usePathname();
  const router = useRouter();
  const progress = useProgress();
  const classroom = useClassroom();
  const [mode, setMode] = useState<"live" | "demo" | null>(null);

  useEffect(() => {
    fetch("/api/status")
      .then((r) => r.json())
      .then((d) => setMode(d.mode))
      .catch(() => setMode("demo"));
  }, []);

  const links = role === "student" ? STUDENT : TEACHER;
  const totalXp = Object.values(progress.skills).reduce((a, s) => a + s.xp, 0);
  const st = streaks(progress);
  const openQuestions = classroom.stuck.filter((s) => !s.resolved).length;
  const newReplies = classroom.stuck.filter((s) => s.student === name && s.resolved).length;

  const switchRole = () => {
    const next: Role = role === "student" ? "teacher" : "student";
    setProfile({
      role: next,
      name: next === "teacher" ? "Ms. Novak" : classroom.lastStudent ?? "Alex",
      classCode: classroom.profile?.classCode ?? "7B-FORGE",
    });
    router.push(next === "teacher" ? "/teacher" : "/");
  };

  return (
    <aside className="sticky top-0 flex h-screen w-[248px] shrink-0 flex-col border-r border-line/70 bg-bg-2/70 px-4 py-6 backdrop-blur">
      <Link href={role === "student" ? "/" : "/teacher"} className="flex items-center gap-2 px-2">
        <span className="grid h-10 w-10 place-items-center rounded-xl bg-gradient-to-br from-ember-2 to-ember text-xl shadow-[0_6px_24px_-8px_rgba(255,122,26,0.7)]">
          ⚒️
        </span>
        <span className="font-display text-xl font-extrabold">
          Skill<span className="ember-text">Forge</span>
        </span>
      </Link>

      <div className="mt-6 rounded-2xl bg-panel p-3 ring-1 ring-line">
        <div className="flex items-center gap-3">
          <span className="grid h-10 w-10 place-items-center rounded-full bg-panel-2 text-xl">{role === "student" ? "🧑‍🎓" : "👩‍🏫"}</span>
          <div className="min-w-0">
            <div className="truncate font-semibold">{name}</div>
            <div className="text-xs text-muted">
              {role === "student" ? "Student" : "Teacher"} · {classroom.className}
            </div>
          </div>
        </div>
      </div>

      <nav className="mt-6 flex flex-col gap-1">
        {links.map((l) => {
          const active = l.match(pathname);
          const badge = l.href === "/teacher/questions" ? openQuestions : 0;
          return (
            <Link
              key={l.href}
              href={l.href}
              className={`flex items-center gap-3 rounded-xl px-3 py-3 text-[1.02rem] font-semibold transition ${
                active ? "bg-panel-2 text-text ring-1 ring-ember/40" : "text-muted hover:bg-panel hover:text-text"
              }`}
            >
              <span className="text-xl">{l.icon}</span>
              <span className="flex-1">{l.label}</span>
              {badge > 0 && <span className="rounded-full bg-ember px-2 py-0.5 text-xs font-bold text-[#1a0b00]">{badge}</span>}
            </Link>
          );
        })}
      </nav>

      {role === "student" && (
        <div className="mt-6 grid grid-cols-2 gap-2">
          <div className="rounded-2xl bg-panel p-3 text-center ring-1 ring-line">
            <div className={`text-2xl ${st.activeToday ? "flame" : "opacity-50 grayscale"}`}>🔥</div>
            <div className="font-display text-xl font-extrabold">{st.current}</div>
            <div className="text-[11px] text-muted">day streak</div>
          </div>
          <div className="rounded-2xl bg-panel p-3 text-center ring-1 ring-line">
            <div className="text-2xl">⚡</div>
            <div className="font-display text-xl font-extrabold">{totalXp}</div>
            <div className="text-[11px] text-muted">total XP</div>
          </div>
          {newReplies > 0 && (
            <Link href="/" className="col-span-2 rounded-xl bg-good/10 px-3 py-2 text-center text-xs text-good ring-1 ring-good/30">
              💬 Your teacher replied
            </Link>
          )}
        </div>
      )}

      <div className="mt-auto space-y-2">
        {mode && (
          <div className="chip w-full justify-center" title={mode === "live" ? "Connected to Claude" : "No API key: prepared lessons only"}>
            <span className={`h-2 w-2 rounded-full ${mode === "live" ? "bg-good" : "bg-ember-2"}`} />
            {mode === "live" ? "Live AI" : "Demo mode"}
          </div>
        )}
        <button onClick={switchRole} className="btn btn-ghost w-full !py-2 text-xs">
          🔄 Switch to {role === "student" ? "teacher" : "student"} view
        </button>
        <button
          onClick={() => {
            setProfile(null);
            router.push("/welcome");
          }}
          className="w-full text-center text-xs text-muted hover:text-text"
        >
          Log out
        </button>
      </div>
    </aside>
  );
}
