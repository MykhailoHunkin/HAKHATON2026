# ⚒️ SkillForge

**Don't just get the answer. Forge the skill.**

SkillForge is an AI tutor for middle-school students that **never gives away the answer**. It explains any topic as a **logical chain** (each step follows from the previous one), picks the right depth automatically, guides students with a **1-2-3 hint ladder**, and gives the teacher a dashboard that shows **exactly where the class gets stuck**.

Hackathon track: **AI in Education: Raising the Bar**. Desktop web app.

## Features

### For students
| | |
|---|---|
| 🔗 **Logical-chain lessons** | Step-by-step lesson, one step per screen: hook → steps with explicit “because” links → big picture with a generated diagram, analogy, memory hook, key words. |
| 🤖 **Auto depth** | The AI reads how you asked (“I don't get fractions” vs. technical terms) and your history, picks 🫖 Newbie / 🙂 Regular / 🔥 Hardcore and explains why. If unsure, it runs a 2-question quick check. Manual choice always available. |
| 🤔 **“I didn't get it”** | Re-explains the current step in a simpler way. After two presses it offers to rebuild the whole lesson at an easier depth. |
| 💡 **Hint ladder 1-2-3** | Guiding question → points back to the right chain step → similar worked example. Never the answer. Each hint lowers the XP for that question. |
| 🙋 **“I'm stuck”** | After all 3 hints, the student can send the question to the teacher with the exact step. Teacher replies appear on the student's home screen. |
| 🎚️ **Adaptive practice** | Struggling on two questions in a row → “want it simpler?”. Zero hints and all correct → “try Hardcore?”. |
| 🎤 **Explain it out loud** | Open “explain in your own words” question, typed or by voice (Web Speech API), graded by AI with a Socratic follow-up. |
| 📷 **Photo help** | Upload a textbook problem: restated problem, key idea, hint ladder and a similar solved example — not the solution. |
| 📝 **Cheat sheet** | One printable page per topic: summary, chain, key words, common traps, memory hook. Teachers can turn it off for an assignment. |
| 📅 **Daily review** | 5 questions from fading skills (spaced repetition). |
| 🃏 **Skill cards** | Level 1–10, XP, rarity, accuracy, freshness that fades without review. |
| 🔥 **Streak + freezes** | Weekly calendar, 2 streak freezes per week so one missed day doesn't kill motivation. |
| 🏅 **Achievements** | 16 badges that reward effort and habits, not just scores (Never Gave Up, Back to It, Own Teacher…). |

### For teachers
| | |
|---|---|
| 🏫 **Class by code** | Students join with a code (`7B-FORGE`), no emails or passwords. |
| 📌 **Assignments** | Pick a topic and depth → AI generates the lesson and practice → teacher edits questions and correct answers → sends to the class. |
| 📍 **Where the class gets stuck** | Mistakes per chain step and most common wrong answers (shared misconceptions). |
| 🤖 **AI summary** | Headline, insights with numbers, and 3 concrete actions for the next lesson. |
| 📊 **Private ranking** | Per student: overall score, “better than N% of class”, per-topic percentile, 2-week change, hints per question, last activity, flags ⚠️ needs help · 🚀 ready for more · 😴 inactive. Students never see each other's scores. |
| ⭐ **Stickers** | Send a sticker with a note; it appears on the student's progress page. |
| 🙋 **Questions inbox** | Stuck requests with topic, step and hints used; reply inline. |

## Run it

Requirements: Node.js 20+.

```bash
npm install
npm run dev
```

Open http://localhost:3000.

### Demo mode vs live AI

Without an API key the app runs in **demo mode**: four prepared topics (Fractions, Photosynthesis, Recursion, Compound Interest) at all three depths, heuristic level detection and grading, a demo photo example and a template-based teacher summary. Everything else works the same.

For live AI on any topic:

```bash
cp .env.example .env.local
```

Put your Anthropic API key into `ANTHROPIC_API_KEY` in `.env.local` and restart. The key stays on the server. If a live call fails for a demo topic, the prepared lesson is used, so on-stage demos stay safe.

### Prototype limitations

There is no backend database: progress, the class, assignments and questions are stored in the browser's localStorage. The class of 25 students is simulated; the student who uses this browser is added to it as a real row (“this device”). Use **Switch to teacher / student view** in the sidebar to demo both roles on one computer.

## 3-minute demo script

1. **Welcome** → “I'm a student”, name, code `7B-FORGE`.
2. Type **“I don't get fractions”** with 🤖 Auto → the AI picks Newbie and explains why.
3. Go through the steps, press **🤔 I didn't get it** once.
4. **Big picture** → diagram, analogy, memory hook → **Check yourself**.
5. Answer wrong → open hints 1-2-3 → **🙋 I'm stuck** → send.
6. Finish practice, explain by voice or text → level up + achievement toast.
7. **Switch to teacher view** → “Where the class gets stuck” → **Generate summary** → open your student row → send ⭐.
8. **Assignments** → create “Photosynthesis”, edit a question, send.
9. **Questions** → reply to the stuck student.
10. **Switch to student view** → reply and assignment are on the home screen.

## Tech

- Next.js 15 (App Router) + TypeScript + Tailwind CSS 4
- Claude via `@anthropic-ai/sdk` with structured JSON outputs (`src/lib/claude.ts`, schemas in `src/lib/schema.ts`), with server-side refusal fallback
- Prompts: `src/lib/prompt.ts`
- Recharts, Mermaid
- Stores: `src/lib/progress.ts` (student), `src/lib/classroom.ts` (class), analytics in `src/lib/teacher.ts`

## Project structure

```
src/
  app/
    welcome/                Role choice and class code
    page.tsx                Student home
    learn/                  Auto depth, quick check, lesson player
    cards/  progress/  review/  photo/  cheatsheet/
    teacher/                Dashboard, assignments, questions
    api/                    explain, level, reexplain, grade, photo, teacher-summary, status
  components/               AppShell, Sidebar, LessonPlayer, Practice, SkillCard, WeekStreak, VoiceButton, ...
  lib/                      prompts, schemas, Claude client, stores, achievements, demo lessons
```
