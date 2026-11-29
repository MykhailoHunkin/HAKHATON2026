"""Class-level analytics for the teacher views, derived from every student's event stream."""

from __future__ import annotations

from collections import Counter, defaultdict
from dataclasses import dataclass
from datetime import date, datetime, timedelta

from sqlalchemy.orm import Session

from app.models import User, utcnow
from app.services import tukey_progress as tp
from app.services import tukey_store as st
from app.tutoring.course import COURSE, labs

INACTIVE_DAYS = 5
STUCK_FAIL_STREAK = 3
STUCK_ANSWER_REQUESTS = 3
ATTACKS_NEEDS_ATTENTION = 2


@dataclass
class StudentRow:
    student: User
    progress: tp.StudentProgress
    status: str
    reason: str

    @property
    def id(self) -> int:
        return self.student.id


def _status(p: tp.StudentProgress, now: datetime) -> tuple[str, str]:
    attacks = sum(s.prompt_attacks for s in p.tasks.values())
    if attacks >= ATTACKS_NEEDS_ATTENTION:
        return "Needs attention", f"tried to change the tutor's rules {attacks}×"
    for s in p.active:
        if s.fail_streak >= STUCK_FAIL_STREAK:
            return "Needs attention", f"{s.fail_streak} failed runs in a row on “{s.task.title}”"
        if s.answer_requests >= STUCK_ANSWER_REQUESTS:
            return "Needs attention", f"asked for the answer {s.answer_requests}× on “{s.task.title}”"
    last = p.last_activity
    if last is None:
        return "Not started", "no activity yet"
    if now - last > timedelta(days=INACTIVE_DAYS):
        return "Inactive", f"last seen {(now - last).days} days ago"
    return "On track", ""


class ClassView:
    def __init__(self, db: Session, now: datetime | None = None) -> None:
        self.db = db
        self.now = now or utcnow()
        by_actor: dict[int, list] = defaultdict(list)
        for row in st.events(db):
            by_actor[row.actor_id].append(row)
        self.rows: list[StudentRow] = []
        for student in st.students(db):
            progress = tp.build(
                tp.from_rows(by_actor.get(student.id, [])),
                [*labs(), *st.generated_tasks(db, student.id)],
            )
            status, reason = _status(progress, self.now)
            self.rows.append(StudentRow(student, progress, status, reason))
        self.deadlines = st.deadlines(db)

    def row(self, student_id: int) -> StudentRow | None:
        return next((r for r in self.rows if r.id == student_id), None)

    def kpis(self) -> dict:
        n = len(self.rows)
        week = self.now - timedelta(days=7)
        completions = [s for r in self.rows for s in r.progress.completed if not s.task.generated]
        return {
            "students": n,
            "active_week": sum(1 for r in self.rows if r.progress.last_activity and r.progress.last_activity >= week),
            "avg_progress": round(sum(r.progress.course_progress for r in self.rows) / n) if n else 0,
            "completed": len(completions),
            "avg_hints": round(sum(s.hints_used for s in completions) / len(completions), 1) if completions else 0,
            "attention": sum(1 for r in self.rows if r.status == "Needs attention"),
        }

    def task_stats(self) -> list[dict]:
        out = []
        n = len(self.rows) or 1
        fails = self.failed_tests()
        for task in COURSE:
            states = [r.progress.tasks[task.id] for r in self.rows]
            done = [s for s in states if s.status == "completed"]
            started = [s for s in states if s.status in {"active", "completed"}]
            task_fails = [(name, c) for (tid, name), c in fails.most_common() if tid == task.id]
            out.append({
                "task": task,
                "completed": len(done),
                "started": len(started),
                "completion_pct": round(100 * len(done) / n),
                "avg_hints": round(sum(s.hints_used for s in done) / len(done), 1) if done else 0,
                "avg_runs": round(sum(s.runs for s in started) / len(started), 1) if started else 0,
                "hardest_test": task_fails[0][0] if task_fails else None,
                "hardest_fails": task_fails[0][1] if task_fails else 0,
                "deadline": self.deadlines.get(task.id),
            })
        return out

    def failed_tests(self) -> Counter:
        counter: Counter = Counter()
        for r in self.rows:
            for m in r.progress.mistakes:
                counter[(m.task_id, m.test)] += 1
        return counter

    def mistake_kinds(self) -> Counter:
        counter: Counter = Counter()
        for r in self.rows:
            counter.update(r.progress.mistake_kinds())
        return counter

    def stuck(self) -> list[StudentRow]:
        return [r for r in self.rows if r.status == "Needs attention"]

    def success_series(self, days: int = 14) -> list[dict]:
        today = self.now.date()
        totals: dict[date, list[int]] = {today - timedelta(days=i): [0, 0] for i in range(days)}
        for row in st.events(self.db, actions=(st.RUN,)):
            day = row.created_at.date()
            if day in totals:
                totals[day][1] += 1
                p = row.payload or {}
                if p.get("total") and p.get("passed") == p.get("total"):
                    totals[day][0] += 1
        return [
            {"day": d, "runs": t[1], "pct": round(100 * t[0] / t[1]) if t[1] else 0}
            for d, t in sorted(totals.items())
        ]

    def recent_activity(self, limit: int = 10) -> list[dict]:
        items = [
            {**item, "student": r.student.name, "student_id": r.id}
            for r in self.rows
            for item in r.progress.log[:limit]
        ]
        items.sort(key=lambda i: i["at"], reverse=True)
        return items[:limit]

    def summary_data(self) -> dict:
        fails = self.failed_tests()
        kinds = self.mistake_kinds()
        top = fails.most_common(1)
        top_task = next((t for t in COURSE if top and t.id == top[0][0][0]), None)
        task_fail_total = sum(c for (tid, _), c in fails.items() if top and tid == top[0][0][0])
        all_kinds = sum(kinds.values())
        stats = self.kpis()
        return {
            "task": top_task.title if top_task else "the course",
            "top_fail": top[0][0][1] if top else None,
            "top_fail_pct": round(100 * top[0][1] / task_fail_total) if top and task_fail_total else 0,
            "top_error": kinds.most_common(1)[0][0] if kinds else None,
            "top_error_pct": round(100 * kinds.most_common(1)[0][1] / all_kinds) if all_kinds else 0,
            "need_attention": [r.student.name for r in self.stuck()],
            "avg_hints": stats["avg_hints"],
            "completed": stats["completed"],
            "students": stats["students"],
            "mistake_types": dict(kinds.most_common(6)),
        }

    def csv(self) -> str:
        lines = ["name,email,level,xp,progress_pct,completed,hints,streak,last_activity,status"]
        for r in self.rows:
            p = r.progress
            last = p.last_activity.strftime("%Y-%m-%d %H:%M") if p.last_activity else ""
            name = r.student.name.replace('"', "'")
            lines.append(
                f'"{name}",{r.student.email},{p.level},{p.xp},{p.course_progress},'
                f"{len(p.completed)},{p.hints_used},{p.streak(self.now.date())},{last},{r.status}"
            )
        return "\n".join(lines) + "\n"
