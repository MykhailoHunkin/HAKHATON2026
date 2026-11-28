"use client";

import { useRouter } from "next/navigation";
import { useState } from "react";
import { DEMO_CLASS_CODE, setProfile, type Role } from "@/lib/classroom";

export default function WelcomePage() {
  const router = useRouter();
  const [role, setRole] = useState<Role>("student");
  const [name, setName] = useState("");
  const [code, setCode] = useState("");
  const [error, setError] = useState<string | null>(null);

  const enter = (e: React.FormEvent) => {
    e.preventDefault();
    const n = name.trim();
    if (!n) return setError("Please type your name.");
    if (role === "student" && code.trim().toUpperCase() !== DEMO_CLASS_CODE) {
      return setError(`Class not found. For the demo, use the code ${DEMO_CLASS_CODE}.`);
    }
    setProfile({ role, name: n, classCode: DEMO_CLASS_CODE });
    router.replace(role === "student" ? "/" : "/teacher");
  };

  return (
    <div className="mx-auto grid min-h-screen max-w-6xl grid-cols-[1.1fr_1fr] items-center gap-14 px-10 py-12">
      <section>
        <div className="flex items-center gap-3">
          <span className="grid h-14 w-14 place-items-center rounded-2xl bg-gradient-to-br from-ember-2 to-ember text-3xl shadow-[0_10px_30px_-10px_rgba(255,122,26,0.8)]">⚒️</span>
          <span className="font-display text-3xl font-extrabold">
            Skill<span className="ember-text">Forge</span>
          </span>
        </div>
        <h1 className="font-display mt-8 text-6xl font-extrabold leading-[1.02]">
          Don’t just get the answer.
          <br />
          <span className="ember-text">Forge the skill.</span>
        </h1>
        <p className="mt-5 max-w-xl text-lg text-muted">
          An AI tutor for middle school that <b className="text-text">never gives away the answer</b>. It explains topics as a logical
          chain, picks the right depth for you, and guides you with hints — while your teacher sees where the class gets stuck.
        </p>
        <div className="mt-8 grid max-w-xl grid-cols-3 gap-3">
          {[
            ["🔗", "Logical chains", "Understand, don’t memorize"],
            ["💡", "Hints 1-2-3", "Never the answer"],
            ["🏫", "Teacher view", "See where students stuck"],
          ].map(([i, t, d]) => (
            <div key={t} className="panel p-4">
              <div className="text-2xl">{i}</div>
              <div className="mt-1 font-semibold">{t}</div>
              <div className="text-sm text-muted">{d}</div>
            </div>
          ))}
        </div>
      </section>

      <form onSubmit={enter} className="panel rise p-8">
        <h2 className="font-display text-3xl font-extrabold">Welcome!</h2>
        <p className="mt-1 text-muted">Who are you?</p>
        <div className="mt-5 grid grid-cols-2 gap-3">
          {(
            [
              ["student", "🧑‍🎓", "I’m a student"],
              ["teacher", "👩‍🏫", "I’m a teacher"],
            ] as const
          ).map(([r, icon, label]) => (
            <button
              type="button"
              key={r}
              onClick={() => {
                setRole(r);
                setError(null);
              }}
              className={`rounded-2xl border p-5 text-left transition ${role === r ? "border-ember bg-ember/10" : "border-line bg-bg-2 hover:border-ember/50"}`}
            >
              <div className="text-4xl">{icon}</div>
              <div className="mt-2 text-lg font-bold">{label}</div>
            </button>
          ))}
        </div>

        <label className="mt-6 block">
          <span className="text-sm font-semibold">Your name</span>
          <input
            value={name}
            onChange={(e) => setName(e.target.value)}
            placeholder={role === "student" ? "e.g. Alex" : "e.g. Ms. Novak"}
            className="mt-1 h-12 w-full rounded-xl border border-line bg-bg-2 px-4 text-lg focus:border-ember/70"
          />
        </label>

        {role === "student" && (
          <label className="mt-4 block">
            <span className="text-sm font-semibold">Class code from your teacher</span>
            <input
              value={code}
              onChange={(e) => setCode(e.target.value)}
              placeholder={DEMO_CLASS_CODE}
              className="mt-1 h-12 w-full rounded-xl border border-line bg-bg-2 px-4 font-mono text-lg uppercase tracking-widest focus:border-ember/70"
            />
            <span className="mt-1 block text-xs text-muted">Demo code: {DEMO_CLASS_CODE}</span>
          </label>
        )}
        {role === "teacher" && (
          <p className="mt-4 rounded-xl bg-bg-2 p-3 text-sm text-muted">
            Your class <b className="text-text">7B</b> is ready. Students join with the code <b className="font-mono text-text">{DEMO_CLASS_CODE}</b>.
          </p>
        )}

        {error && <p className="mt-4 rounded-xl bg-bad/10 p-3 text-sm text-bad ring-1 ring-bad/30">{error}</p>}

        <button type="submit" className="btn btn-primary mt-6 h-12 w-full text-base">
          Let’s go →
        </button>
        <button
          type="button"
          onClick={() => {
            setProfile(role === "student" ? { role, name: "Alex", classCode: DEMO_CLASS_CODE } : { role, name: "Ms. Novak", classCode: DEMO_CLASS_CODE });
            router.replace(role === "student" ? "/" : "/teacher");
          }}
          className="mt-3 w-full text-center text-sm text-muted hover:text-text"
        >
          Quick demo login
        </button>
      </form>
    </div>
  );
}
