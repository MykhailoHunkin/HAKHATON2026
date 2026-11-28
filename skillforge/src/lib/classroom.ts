"use client";

import { useSyncExternalStore } from "react";
import type { Lesson, Level } from "./types";

export type Role = "student" | "teacher";

export interface Profile {
  role: Role;
  name: string;
  classCode: string;
}

export interface Assignment {
  id: string;
  topic: string;
  level: Level;
  due: string;
  allowCheatSheet: boolean;
  lesson: Lesson;
  createdAt: string;
}

export interface StuckRequest {
  id: string;
  student: string;
  topic: string;
  question: string;
  stepTitle: string;
  hintsUsed: number;
  message: string;
  ts: string;
  reply: string;
  resolved: boolean;
}

export interface Sticker {
  id: string;
  student: string;
  emoji: string;
  note: string;
  ts: string;
}

export interface Classroom {
  profile: Profile | null;
  className: string;
  assignments: Assignment[];
  stuck: StuckRequest[];
  stickers: Sticker[];
  lastStudent: string | null;
}

export const DEMO_CLASS_CODE = "7B-FORGE";

const KEY = "skillforge.classroom.v1";
const DEMO_STUCK: StuckRequest[] = [
  {
    id: "demo-1",
    student: "Eva",
    topic: "Fractions",
    question: "What is 1/4 + 2/3?",
    stepTitle: "Common denominators",
    hintsUsed: 3,
    message: "Why can't I just add the top and the bottom numbers?",
    ts: new Date(Date.now() - 3 * 3600000).toISOString(),
    reply: "",
    resolved: false,
  },
  {
    id: "demo-2",
    student: "Hugo",
    topic: "Photosynthesis",
    question: "If light is removed, why does the Calvin cycle stop soon after?",
    stepTitle: "Calvin cycle",
    hintsUsed: 3,
    message: "",
    ts: new Date(Date.now() - 26 * 3600000).toISOString(),
    reply: "",
    resolved: false,
  },
];

const EMPTY: Classroom = { profile: null, className: "Class 7B", assignments: [], stuck: DEMO_STUCK, stickers: [], lastStudent: null };

let cache: Classroom | null = null;
let hydrated = false;
const listeners = new Set<() => void>();

function read(): Classroom {
  if (cache) return cache;
  try {
    const raw = window.localStorage.getItem(KEY);
    cache = raw ? { ...EMPTY, ...JSON.parse(raw) } : EMPTY;
  } catch {
    cache = EMPTY;
  }
  hydrated = true;
  return cache!;
}

function write(next: Classroom) {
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

const SERVER = { ...EMPTY };

export function useClassroom(): Classroom {
  return useSyncExternalStore(subscribe, read, () => SERVER);
}

export function useHydrated() {
  return useSyncExternalStore(
    subscribe,
    () => {
      read();
      return hydrated;
    },
    () => false,
  );
}

const uid = () => Math.random().toString(36).slice(2, 10);

export function setProfile(profile: Profile | null) {
  const c = read();
  write({ ...c, profile, lastStudent: profile?.role === "student" ? profile.name : c.lastStudent });
}

export function addAssignment(a: Omit<Assignment, "id" | "createdAt">) {
  const c = read();
  const assignment = { ...a, id: uid(), createdAt: new Date().toISOString() };
  write({ ...c, assignments: [assignment, ...c.assignments] });
  return assignment;
}

export function removeAssignment(id: string) {
  const c = read();
  write({ ...c, assignments: c.assignments.filter((a) => a.id !== id) });
}

export function addStuck(r: Omit<StuckRequest, "id" | "ts" | "reply" | "resolved">) {
  const c = read();
  write({ ...c, stuck: [{ ...r, id: uid(), ts: new Date().toISOString(), reply: "", resolved: false }, ...c.stuck] });
}

export function replyStuck(id: string, reply: string) {
  const c = read();
  write({ ...c, stuck: c.stuck.map((s) => (s.id === id ? { ...s, reply, resolved: true } : s)) });
}

export function addSticker(s: Omit<Sticker, "id" | "ts">) {
  const c = read();
  write({ ...c, stickers: [{ ...s, id: uid(), ts: new Date().toISOString() }, ...c.stickers] });
}

export function getAssignment(id: string) {
  return read().assignments.find((a) => a.id === id) ?? null;
}
