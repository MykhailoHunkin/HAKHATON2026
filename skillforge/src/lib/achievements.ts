import type { Progress } from "./progress";

export interface Achievement {
  id: string;
  icon: string;
  title: string;
  description: string;
  check: (p: Progress, streak: number) => boolean;
}

const lessonsTotal = (p: Progress) => Object.values(p.skills).reduce((a, s) => a + s.lessons, 0);
const cards = (p: Progress) => Object.keys(p.skills).length;

export const ACHIEVEMENTS: Achievement[] = [
  { id: "first-step", icon: "🌱", title: "First Step", description: "Finish your first lesson", check: (p) => lessonsTotal(p) >= 1 },
  { id: "week-fire", icon: "🔥", title: "Week on Fire", description: "Keep a 7-day streak", check: (_, s) => s >= 7 },
  { id: "month-fire", icon: "🌋", title: "Month on Fire", description: "Keep a 30-day streak", check: (_, s) => s >= 30 },
  { id: "no-hints", icon: "🧠", title: "No Hints Needed", description: "Finish a practice without any hint", check: (p) => p.counters.noHintPractices >= 1 },
  { id: "never-give-up", icon: "💪", title: "Never Gave Up", description: "Solve a question after all 3 hints", check: (p) => p.counters.comebacks >= 1 },
  { id: "comeback", icon: "🔁", title: "Back to It", description: "Review a skill that was fading", check: (p) => p.counters.fadingReviews >= 1 },
  { id: "daily-review", icon: "📅", title: "Memory Keeper", description: "Complete 3 daily reviews", check: (p) => p.counters.reviews >= 3 },
  { id: "teacher-self", icon: "🎓", title: "Own Teacher", description: "Score 85+ explaining in your own words", check: (p) => p.counters.greatExplains >= 1 },
  { id: "hardcore", icon: "🌶️", title: "Hardcore", description: "Finish a lesson at Hardcore depth", check: (p) => p.counters.expertLessons >= 1 },
  { id: "collector-5", icon: "🃏", title: "Collector", description: "Collect 5 skill cards", check: (p) => cards(p) >= 5 },
  { id: "collector-10", icon: "🗂️", title: "Big Collector", description: "Collect 10 skill cards", check: (p) => cards(p) >= 10 },
  { id: "voice", icon: "🎤", title: "Say It Out Loud", description: "Answer an explanation by voice", check: (p) => p.counters.voiceAnswers >= 1 },
  { id: "photo", icon: "📷", title: "Snap & Think", description: "Get hints for a textbook problem", check: (p) => p.counters.photoHelps >= 1 },
  { id: "night-owl", icon: "🦉", title: "Night Owl", description: "Learn after 9 pm", check: (p) => p.counters.nightOwl >= 1 },
  { id: "early-bird", icon: "🐦", title: "Early Bird", description: "Learn before 8 am", check: (p) => p.counters.earlyBird >= 1 },
  { id: "teacher-star", icon: "⭐", title: "Teacher's Star", description: "Get a sticker from your teacher", check: (p) => p.counters.stickers >= 1 },
];

export const achievementById = (id: string) => ACHIEVEMENTS.find((a) => a.id === id);
