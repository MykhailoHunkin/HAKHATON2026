"use client";

import { findDemoLesson } from "./demo";
import { seedDemoProgress, skillId } from "./progress";
import type { Lesson } from "./types";

export function loadDemoProfile() {
  const lessons: Record<string, Lesson> = {};
  for (const t of ["Fractions", "Photosynthesis", "Compound Interest", "Recursion"]) {
    const l = findDemoLesson(t, "intermediate");
    if (l) lessons[skillId(l.skill.name)] = l;
  }
  seedDemoProgress(lessons);
}
