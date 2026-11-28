"use client";

import { useSyncExternalStore } from "react";
import { ACHIEVEMENTS } from "./achievements";
import type { Lesson, Level, QuizQuestion } from "./types";

export interface SkillState {
  id: string;
  name: string;
  category: string;
  icon: string;
  xp: number;
  lessons: number;
  quizCorrect: number;
  quizTotal: number;
  openScoreSum: number;
  openCount: number;
  firstSeen: string;
  lastPracticed: string;
  levelsSeen: Level[];
}

export interface DayActivity {
  xp: number;
  lessons: number;
}

export interface Attempt {
  ts: string;
  skillId: string;
  accuracy: number;
}

export interface Mistake {
  ts: string;
  skillId: string;
  topic: string;
  question: string;
  stepIndex: number;
  stepTitle: string;
  chosen: string;
}

export interface Counters {
  noHintPractices: number;
  comebacks: number;
  reviews: number;
  fadingReviews: number;
  greatExplains: number;
  expertLessons: number;
  hintsUsed: number;
  questionsAnswered: number;
  nightOwl: number;
  earlyBird: number;
  stickers: number;
  photoHelps: number;
  voiceAnswers: number;
}

export interface Progress {
  skills: Record<string, SkillState>;
  activity: Record<string, DayActivity>;
  attempts: Attempt[];
  recent: { topic: string; level: Level; ts: string }[];
  lessons: Record<string, Lesson>;
  bank: Record<string, QuizQuestion[]>;
  mistakes: Mistake[];
  frozenDays: string[];
  achievements: Record<string, string>;
  toastQueue: string[];
  counters: Counters;
  assignmentsDone: Record<string, { score: number; ts: string }>;
  reviewsDone: Record<string, number>;
}

const KEY = "skillforge.progress.v2";

const EMPTY_COUNTERS: Counters = {
  noHintPractices: 0,
  comebacks: 0,
  reviews: 0,
  fadingReviews: 0,
  greatExplains: 0,
  expertLessons: 0,
  hintsUsed: 0,
  questionsAnswered: 0,
  nightOwl: 0,
  earlyBird: 0,
  stickers: 0,
  photoHelps: 0,
  voiceAnswers: 0,
};

const EMPTY: Progress = {
  skills: {},
  activity: {},
  attempts: [],
  recent: [],
  lessons: {},
  bank: {},
  mistakes: [],
  frozenDays: [],
  achievements: {},
  toastQueue: [],
  counters: EMPTY_COUNTERS,
  assignmentsDone: {},
  reviewsDone: {},
};

export const LEVEL_THRESHOLDS = [0, 50, 120, 220, 350, 520, 740, 1000, 1320, 1700];
export const MAX_LEVEL = LEVEL_THRESHOLDS.length;
export const FREEZES_PER_WEEK = 2;

const LEVEL_MULT: Record<Level, number> = { beginner: 1, intermediate: 1.25, expert: 1.5 };
const QUIZ_XP = [20, 15, 10, 5];
const OPEN_MAX = 40;

let cache: Progress | null = null;
const listeners = new Set<() => void>();

function read(): Progress {
  if (cache) return cache;
  try {
    const raw = window.localStorage.getItem(KEY);
    const parsed = raw ? JSON.parse(raw) : {};
    cache = { ...EMPTY, ...parsed, counters: { ...EMPTY_COUNTERS, ...(parsed.counters ?? {}) } };
  } catch {
    cache = EMPTY;
  }
  return cache!;
}

function write(next: Progress) {
  cache = next;
  try {
    window.localStorage.setItem(KEY, JSON.stringify(next));
  } catch {}
  listeners.forEach((l) => l());
}

function subscribe(cb: () => void) {
  listeners.add(cb);
  const onStorage = (e: StorageEvent) => {
    if (e.key === KEY) {
      cache = null;
      cb();
    }
  };
  window.addEventListener("storage", onStorage);
  return () => {
    listeners.delete(cb);
    window.removeEventListener("storage", onStorage);
  };
}

export function useProgress(): Progress {
  return useSyncExternalStore(subscribe, read, () => EMPTY);
}

export function getProgress() {
  return read();
}

export function dayKey(d = new Date()) {
  const y = d.getFullYear();
  const m = String(d.getMonth() + 1).padStart(2, "0");
  const day = String(d.getDate()).padStart(2, "0");
  return `${y}-${m}-${day}`;
}

function parseDay(k: string) {
  const [y, m, d] = k.split("-").map(Number);
  return new Date(y, m - 1, d);
}

export function skillId(name: string) {
  return name.toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/(^-|-$)/g, "");
}

function update(fn: (p: Progress) => void) {
  const p = structuredClone(read());
  fn(p);
  unlockAchievements(p);
  write(p);
}

function touchDay(p: Progress) {
  const k = dayKey();
  p.activity[k] = p.activity[k] ?? { xp: 0, lessons: 0 };
  const h = new Date().getHours();
  if (h >= 21 || h < 4) p.counters.nightOwl += 1;
  if (h >= 5 && h < 8) p.counters.earlyBird += 1;
  return p.activity[k];
}

function addXp(p: Progress, id: string, amount: number) {
  const s = p.skills[id];
  if (!s) return;
  s.xp += amount;
  s.lastPracticed = new Date().toISOString();
  touchDay(p).xp += amount;
}

function ensureSkill(p: Progress, lesson: Lesson) {
  const id = skillId(lesson.skill.name);
  if (!p.skills[id]) {
    const now = new Date().toISOString();
    p.skills[id] = {
      id,
      name: lesson.skill.name,
      category: lesson.skill.category,
      icon: lesson.skill.icon,
      xp: 0,
      lessons: 0,
      quizCorrect: 0,
      quizTotal: 0,
      openScoreSum: 0,
      openCount: 0,
      firstSeen: now,
      lastPracticed: now,
      levelsSeen: [],
    };
  }
  return p.skills[id];
}

export function recordLesson(lesson: Lesson) {
  update((p) => {
    const s = ensureSkill(p, lesson);
    s.lessons += 1;
    if (!s.levelsSeen.includes(lesson.level)) s.levelsSeen.push(lesson.level);
    if (lesson.level === "expert") p.counters.expertLessons += 1;
    touchDay(p).lessons += 1;
    p.lessons[s.id] = lesson;
    const existing = p.bank[s.id] ?? [];
    const merged = [...lesson.quiz, ...existing.filter((q) => !lesson.quiz.some((n) => n.question === q.question))];
    p.bank[s.id] = merged.slice(0, 15);
    p.recent = [{ topic: lesson.topic, level: lesson.level, ts: new Date().toISOString() }, ...p.recent.filter((r) => r.topic !== lesson.topic)].slice(0, 8);
    addXp(p, s.id, Math.round(10 * LEVEL_MULT[lesson.level]));
  });
}

export function recordWrongAnswer(lesson: Lesson, qIndex: number, chosenIndex: number) {
  const q = lesson.quiz[qIndex];
  update((p) => {
    const s = ensureSkill(p, lesson);
    p.mistakes = [
      ...p.mistakes,
      {
        ts: new Date().toISOString(),
        skillId: s.id,
        topic: lesson.skill.name,
        question: q.question,
        stepIndex: q.stepIndex,
        stepTitle: lesson.chain[q.stepIndex]?.title ?? "",
        chosen: q.options[chosenIndex],
      },
    ].slice(-300);
  });
}

export function recordQuizResult(lesson: Lesson, opts: { hintsUsed: number; wrongTries: number; skipped?: boolean }) {
  let gained = 0;
  update((p) => {
    const s = ensureSkill(p, lesson);
    s.quizTotal += 1;
    p.counters.questionsAnswered += 1;
    p.counters.hintsUsed += opts.hintsUsed;
    if (opts.skipped) return;
    if (opts.wrongTries === 0) s.quizCorrect += 1;
    if (opts.hintsUsed >= 3) p.counters.comebacks += 1;
    const base = QUIZ_XP[Math.min(3, opts.hintsUsed)] - Math.min(5, opts.wrongTries * 2);
    gained = Math.max(2, Math.round(base * LEVEL_MULT[lesson.level]));
    addXp(p, s.id, gained);
  });
  return gained;
}

export function recordOpenAnswer(lesson: Lesson, score: number, previousBest = 0, viaVoice = false) {
  const delta = Math.max(0, score - previousBest);
  const gained = Math.round((delta / 100) * OPEN_MAX * LEVEL_MULT[lesson.level]);
  update((p) => {
    const s = ensureSkill(p, lesson);
    s.openScoreSum += delta;
    if (previousBest === 0) s.openCount += 1;
    if (score >= 85 && previousBest < 85) p.counters.greatExplains += 1;
    if (viaVoice) p.counters.voiceAnswers += 1;
    addXp(p, s.id, gained);
  });
  return gained;
}

export function recordPracticeDone(lesson: Lesson, accuracy: number, hintsTotal: number, assignmentId?: string) {
  update((p) => {
    const s = ensureSkill(p, lesson);
    p.attempts = [...p.attempts, { ts: new Date().toISOString(), skillId: s.id, accuracy }].slice(-200);
    if (hintsTotal === 0) p.counters.noHintPractices += 1;
    if (assignmentId) p.assignmentsDone[assignmentId] = { score: accuracy, ts: new Date().toISOString() };
  });
}

export function recordReview(results: { skillId: string; correct: boolean }[]) {
  let gained = 0;
  update((p) => {
    const touched = new Set<string>();
    for (const r of results) {
      const s = p.skills[r.skillId];
      if (!s) continue;
      if (!touched.has(s.id) && freshness(s) < 60) p.counters.fadingReviews += 1;
      touched.add(s.id);
      s.quizTotal += 1;
      if (r.correct) {
        s.quizCorrect += 1;
        gained += 12;
        addXp(p, s.id, 12);
      } else {
        s.lastPracticed = new Date().toISOString();
      }
    }
    touchDay(p);
    p.counters.reviews += 1;
    p.reviewsDone[dayKey()] = results.filter((r) => r.correct).length;
  });
  return gained;
}

export function recordPhotoHelp() {
  update((p) => {
    p.counters.photoHelps += 1;
    touchDay(p);
  });
}

export function receiveSticker() {
  update((p) => {
    p.counters.stickers += 1;
  });
}

export function popToast() {
  const p = read();
  if (!p.toastQueue.length) return null;
  const [first, ...rest] = p.toastQueue;
  write({ ...p, toastQueue: rest });
  return first;
}

export function resetProgress() {
  write(EMPTY);
}

function isActive(p: Progress, k: string) {
  const a = p.activity[k];
  return Boolean(a && (a.xp > 0 || a.lessons > 0));
}

function weekStart(d: Date) {
  const x = new Date(d);
  x.setDate(x.getDate() - ((x.getDay() + 6) % 7));
  return dayKey(x);
}

export function freezesLeft(p: Progress, now = new Date()) {
  const ws = weekStart(now);
  const used = p.frozenDays.filter((k) => weekStart(parseDay(k)) === ws).length;
  return Math.max(0, FREEZES_PER_WEEK - used);
}

export function applyStreakFreeze() {
  const p = read();
  const today = new Date();
  const y = new Date(today);
  y.setDate(y.getDate() - 1);
  const yk = dayKey(y);
  const before = new Date(y);
  before.setDate(before.getDate() - 1);
  const bk = dayKey(before);
  const covered = (k: string) => isActive(p, k) || p.frozenDays.includes(k);
  if (!covered(yk) && covered(bk) && freezesLeft(p, y) > 0) {
    write({ ...p, frozenDays: [...p.frozenDays, yk] });
    return yk;
  }
  return null;
}

export function streaks(p: Pick<Progress, "activity" | "frozenDays">) {
  const active = new Set(Object.keys(p.activity).filter((k) => p.activity[k].xp > 0 || p.activity[k].lessons > 0));
  const frozen = new Set(p.frozenDays ?? []);
  const has = (k: string) => active.has(k) || frozen.has(k);
  const d = new Date();
  if (!has(dayKey(d))) d.setDate(d.getDate() - 1);
  let current = 0;
  while (has(dayKey(d))) {
    current++;
    d.setDate(d.getDate() - 1);
  }
  const all = [...new Set([...active, ...frozen])].sort();
  let best = 0;
  let run = 0;
  let prev: Date | null = null;
  for (const k of all) {
    const cur = parseDay(k);
    run = prev && Math.round((cur.getTime() - prev.getTime()) / 86400000) === 1 ? run + 1 : 1;
    best = Math.max(best, run);
    prev = cur;
  }
  return { current, best: Math.max(best, current), activeToday: active.has(dayKey()) };
}

export function weekDays(p: Progress) {
  const today = new Date();
  const start = parseDay(weekStart(today));
  return Array.from({ length: 7 }).map((_, i) => {
    const d = new Date(start);
    d.setDate(start.getDate() + i);
    const k = dayKey(d);
    const state = isActive(p, k) ? "active" : p.frozenDays.includes(k) ? "frozen" : d > today ? "future" : k === dayKey(today) ? "today" : "missed";
    return { key: k, label: d.toLocaleDateString("en", { weekday: "short" }).slice(0, 2), state };
  });
}

export function levelInfo(xp: number) {
  let level = 1;
  for (let i = 0; i < LEVEL_THRESHOLDS.length; i++) if (xp >= LEVEL_THRESHOLDS[i]) level = i + 1;
  const cur = LEVEL_THRESHOLDS[level - 1];
  const next = LEVEL_THRESHOLDS[level] ?? cur;
  const pct = level >= MAX_LEVEL ? 100 : Math.round(((xp - cur) / (next - cur)) * 100);
  return { level, cur, next, pct, toNext: Math.max(0, next - xp) };
}

export type Rarity = "Common" | "Rare" | "Epic" | "Legendary" | "Mythic";

export function rarity(level: number): Rarity {
  if (level >= 10) return "Mythic";
  if (level >= 8) return "Legendary";
  if (level >= 6) return "Epic";
  if (level >= 4) return "Rare";
  return "Common";
}

export function accuracy(s: SkillState) {
  const quiz = s.quizTotal ? s.quizCorrect / s.quizTotal : null;
  const open = s.openCount ? s.openScoreSum / s.openCount / 100 : null;
  if (quiz === null && open === null) return null;
  if (quiz === null) return Math.round(open! * 100);
  if (open === null) return Math.round(quiz * 100);
  return Math.round((quiz * 0.6 + open * 0.4) * 100);
}

export function freshness(s: SkillState, now = Date.now()) {
  const days = (now - new Date(s.lastPracticed).getTime()) / 86400000;
  return Math.max(0, Math.round(100 - Math.max(0, days - 1) * 12));
}

export function bestImprovement(p: Progress) {
  const bySkill = new Map<string, number[]>();
  for (const a of p.attempts) bySkill.set(a.skillId, [...(bySkill.get(a.skillId) ?? []), a.accuracy]);
  let best: { name: string; icon: string; delta: number } | null = null;
  bySkill.forEach((list, id) => {
    if (list.length < 2) return;
    const delta = list[list.length - 1] - list[0];
    const s = p.skills[id];
    if (s && delta > 0 && (!best || delta > best.delta)) best = { name: s.name, icon: s.icon, delta };
  });
  return best as { name: string; icon: string; delta: number } | null;
}

function unlockAchievements(p: Progress) {
  const st = streaks(p);
  for (const a of ACHIEVEMENTS) {
    if (p.achievements[a.id]) continue;
    if (a.check(p, st.current)) {
      p.achievements[a.id] = new Date().toISOString();
      p.toastQueue = [...p.toastQueue, a.id];
    }
  }
}

export function buildReviewSet(p: Progress, size = 5) {
  const skills = Object.values(p.skills)
    .filter((s) => (p.bank[s.id] ?? []).length > 0)
    .sort((a, b) => freshness(a) - freshness(b));
  const out: { skillId: string; skill: SkillState; q: QuizQuestion }[] = [];
  let round = 0;
  while (out.length < size && round < 15) {
    let added = false;
    for (const s of skills) {
      const q = p.bank[s.id][round];
      if (q && out.length < size) {
        out.push({ skillId: s.id, skill: s, q });
        added = true;
      }
    }
    if (!added) break;
    round++;
  }
  return out;
}

export function seedDemoProgress(lessonsBySkill: Record<string, Lesson>) {
  const now = Date.now();
  const SEED: { name: string; category: string; icon: string; xp: number; acc: number; daysAgo: number }[] = [
    { name: "Fractions", category: "Math", icon: "🍕", xp: 760, acc: 0.86, daysAgo: 0 },
    { name: "Photosynthesis", category: "Biology", icon: "🌿", xp: 540, acc: 0.81, daysAgo: 1 },
    { name: "Compound Interest", category: "Finance", icon: "💰", xp: 380, acc: 0.74, daysAgo: 3 },
    { name: "Recursion", category: "Programming", icon: "🌀", xp: 130, acc: 0.52, daysAgo: 9 },
    { name: "Newton's Laws", category: "Physics", icon: "🍎", xp: 240, acc: 0.63, daysAgo: 6 },
    { name: "French Revolution", category: "History", icon: "🏛️", xp: 60, acc: 0.65, daysAgo: 14 },
  ];
  const p: Progress = structuredClone(EMPTY);
  let rnd = 7;
  const rand = () => {
    rnd = (rnd * 9301 + 49297) % 233280;
    return rnd / 233280;
  };
  for (const s of SEED) {
    const id = skillId(s.name);
    const quizTotal = Math.max(3, Math.round(s.xp / 25));
    const openCount = Math.max(1, Math.round(quizTotal / 3));
    p.skills[id] = {
      id,
      name: s.name,
      category: s.category,
      icon: s.icon,
      xp: s.xp,
      lessons: Math.max(1, Math.round(s.xp / 90)),
      quizCorrect: Math.round(quizTotal * s.acc),
      quizTotal,
      openScoreSum: Math.round(openCount * s.acc * 100),
      openCount,
      firstSeen: new Date(now - 60 * 86400000).toISOString(),
      lastPracticed: new Date(now - s.daysAgo * 86400000).toISOString(),
      levelsSeen: ["beginner", "intermediate"],
    };
    if (lessonsBySkill[id]) {
      p.lessons[id] = lessonsBySkill[id];
      p.bank[id] = lessonsBySkill[id].quiz;
    }
  }
  const d = new Date();
  d.setDate(d.getDate() - 1);
  for (let i = 1; i < 60; i++) {
    const inStreak = i <= 9;
    const gap = i === 4;
    if (gap) p.frozenDays.push(dayKey(d));
    else if (inStreak || rand() > 0.45) p.activity[dayKey(d)] = { xp: Math.round(20 + rand() * 140), lessons: 1 + Math.floor(rand() * 3) };
    d.setDate(d.getDate() - 1);
  }
  const ids = Object.keys(p.skills);
  for (let i = 0; i < 18; i++) {
    const skill = p.skills[ids[i % ids.length]];
    const base = (accuracy(skill) ?? 60) / 100;
    const trend = 0.7 + (i / 18) * 0.3;
    p.attempts.push({
      ts: new Date(now - (18 - i) * 3 * 86400000).toISOString(),
      skillId: skill.id,
      accuracy: Math.round(Math.min(1, base * trend + (rand() - 0.5) * 0.12) * 100),
    });
  }
  p.counters = { ...EMPTY_COUNTERS, noHintPractices: 3, comebacks: 2, reviews: 4, fadingReviews: 1, greatExplains: 2, questionsAnswered: 64, hintsUsed: 41 };
  p.recent = [
    { topic: "Fractions", level: "intermediate", ts: new Date(now).toISOString() },
    { topic: "Photosynthesis", level: "beginner", ts: new Date(now - 86400000).toISOString() },
  ];
  unlockAchievements(p);
  p.toastQueue = [];
  write(p);
}
