import pytest
from fastapi.testclient import TestClient

from app.core.config import Settings, get_settings
from app.core.db import get_db
from app.llm.openai_compatible import EchoTutorProvider, ScriptedProvider
from app.main import app
from app.models import ChatSession, User
from app.routers.tukey import tutor_provider
from app.services.tukey import KEPT_NOTE
from app.services.tukey_demo import NAMES, seed_demo_class
from app.tutoring.course import COURSE, LESSONS, all_tasks
from app.tutoring.lab_data import LAB_ID, LAB_STUBS
from app.tutoring.solutions import LAB_REFERENCE_SOLUTIONS, REFERENCE_SOLUTIONS

pytestmark = pytest.mark.integration

STATE = {"provider": EchoTutorProvider()}


@pytest.fixture()
def client(db):
    settings = Settings(
        app_env="test",
        llm_provider="mock",
        guard_threshold=0.5,
        auto_create_tables=False,
        # UI-тесты проверяют сами страницы, а не вход: логин-вол выключен здесь
        # и проверяется отдельно в tests/integration/test_auth.py.
        auth_enabled=False,
    )
    STATE["provider"] = EchoTutorProvider()
    app.dependency_overrides[get_db] = lambda: db
    app.dependency_overrides[get_settings] = lambda: settings
    app.dependency_overrides[tutor_provider] = lambda: STATE["provider"]
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


@pytest.fixture()
def demo(db) -> list[User]:
    seed_demo_class(db)
    return db.query(User).filter(User.role == "student").order_by(User.id).all()


def _curated_text() -> str:
    parts = []
    for task in all_tasks():
        parts += [*task.hints, task.starter_code]
        parts += [t.code for t in task.tests]
    for lesson in LESSONS:
        parts += [lesson.intro, lesson.example["code"], *(s["text"] for s in lesson.steps)]
    # Simulators are public by design: the browser runner needs them to import `machine`.
    parts += list(LAB_STUBS.values())
    return "\n".join(parts)


def _reference_lines() -> list[str]:
    curated = _curated_text()
    lines = []
    for body in {**REFERENCE_SOLUTIONS, **LAB_REFERENCE_SOLUTIONS}.values():
        for raw in body.splitlines():
            line = raw.strip()
            if len(line) > 14 and not line.startswith("def ") and line not in curated:
                lines.append(line)
    # A fragment of a public line is not a leak: the lab tests import the same names the
    # reference uses, and long imports are wrapped in the test source.
    return [line for line in lines if line not in curated]


def _assert_no_reference(html: str, where: str) -> None:
    leaked = [line for line in _reference_lines() if line in html]
    assert not leaked, f"{where} leaks {leaked}"


def test_welcome_and_classic_dashboard(client) -> None:
    page = client.get("/")
    assert page.status_code == 200 and "Binas OS" in page.text
    assert "Welcome back" in page.text
    assert "I'm a student" in page.text
    assert "Create account" in page.text
    assert client.get("/classic").status_code == 200


def test_demo_seed_button_is_idempotent(client, db) -> None:
    assert client.post("/demo/seed", follow_redirects=False).status_code == 303
    client.post("/demo/seed", follow_redirects=False)
    assert db.query(User).filter(User.role == "student").count() == len(NAMES)


def test_student_pages_render_and_never_show_reference(client, demo) -> None:
    sid = demo[1].id
    pages = [f"/learn/{sid}", f"/learn/{sid}/tasks", f"/learn/{sid}/tasks?filter=completed&q=loop",
             f"/learn/{sid}/materials", f"/learn/{sid}/profile", f"/learn/{sid}/profile/insight"]
    pages += [f"/learn/{sid}/tasks/{t.id}?tab={tab}" for t in COURSE for tab in ("chat", "solution")]
    pages += [f"/learn/{sid}/tasks/{LAB_ID}?tab={tab}" for tab in ("chat", "description", "tests", "hints", "solution")]
    pages += [f"/learn/{sid}/materials/{m.id}" for m in LESSONS]
    for url in pages:
        response = client.get(url)
        assert response.status_code == 200, url
        _assert_no_reference(response.text, url)


def test_student_sidebar_keeps_tasks_and_materials_visible(client, student) -> None:
    """The links must be both rendered and not hidden by CSS."""
    page = client.get(f"/learn/{student.id}").text
    for path in ("/tasks", "/materials", "/profile"):
        assert f'href="/learn/{student.id}{path}"' in page

    css = client.get("/static/css/tukey.css").text
    # A rule like this hid the two links while the HTML still contained them.
    for marker in ("/tasks", "/materials"):
        assert f'a[href*="{marker}"]' not in css, f"CSS hides the {marker} nav link"


def test_teacher_pages_render(client, demo) -> None:
    for url in ("/teach", "/teach?status=Needs%20attention", "/teach/students?q=an", f"/teach/students/{demo[0].id}",
                "/teach/tasks", "/teach/materials", "/teach/analytics", "/teach/analytics?task=loops", "/teach/summary"):
        response = client.get(url)
        assert response.status_code == 200, url
        _assert_no_reference(response.text, url)
    csv = client.get("/teach/export.csv")
    assert csv.headers["content-type"].startswith("text/csv")
    assert len(csv.text.strip().splitlines()) == len(NAMES) + 1


def test_teacher_home_has_scrollable_students_without_recent_activity(client, demo) -> None:
    home = client.get("/teach").text
    assert 'class="main teacher-home-main"' in home
    assert 'class="card teacher-students-card"' in home
    assert 'class="table-wrap"' in home
    assert 'tabindex="0" aria-label="Students table"' in home
    assert "Recent activity" not in home
    assert "Class statistics" in home

    css = client.get("/static/css/tukey.css").text
    assert ".teacher-students-card .table-wrap" in css
    assert "max-height: min(45vh, 420px)" in css
    assert "scrollbar-width: none" in css
    assert ".teacher-students-card .table-wrap::-webkit-scrollbar" in css


def test_teacher_analytics_has_brief_and_metrics(client, demo) -> None:
    page = client.get("/teach/analytics").text
    assert "CLASS INTELLIGENCE" in page
    assert "Turn class data into a plan" in page
    assert "Where tests fail" in page
    assert "Mistake patterns" in page
    assert "Students to check in with" in page
    assert 'id="questions"' in page
    assert "recorded mistakes across all tasks" in page


def test_teacher_analytics_handles_empty_class(client) -> None:
    page = client.get("/teach/analytics").text
    assert "No mistakes yet" in page
    assert "No failed runs for this task yet." in page


def test_general_chat_formats_assistant_and_has_working_prompt_buttons(client, student, db) -> None:
    empty = client.get(f"/learn/{student.id}").text
    assert 'type="button" data-chat-prompt="Explain Python loops with a simple example."' in empty
    assert "button.dataset.chatPrompt" in empty

    STATE["provider"] = ScriptedProvider(["**Loops** repeat instructions.\n\n- Read the condition\n- Repeat the body"])
    turn = client.post(f"/learn/{student.id}/chat/send", data={"content": "**My question**"})
    assert turn.status_code == 200
    assert "<strong>Loops</strong>" in turn.text
    assert "<li>Read the condition</li>" in turn.text
    assert "**My question**" in turn.text

    session = db.query(ChatSession).filter(ChatSession.student_id == student.id).first()
    history = client.get(f"/learn/{student.id}?session_id={session.id}").text
    assert "<strong>Loops</strong>" in history
    assert "<li>Read the condition</li>" in history


def test_task_page_greets_and_chat_actions(client, student) -> None:
    page = client.get(f"/learn/{student.id}/tasks/loops")
    assert "read the task" in page.text
    hint = client.post(f"/learn/{student.id}/tasks/loops/chat", data={"action": "hint", "code": "def sum_to(n):\n    pass\n"})
    assert hint.status_code == 200
    assert "Hint 1/3:" in hint.text and 'id="hints-panel" hx-swap-oob="true"' in hint.text
    example = client.post(f"/learn/{student.id}/tasks/loops/chat", data={"action": "example"})
    assert "Worked example on a different problem" in example.text
    diagram = client.post(f"/learn/{student.id}/tasks/loops/chat", data={"action": "diagram"})
    assert 'class="flow"' in diagram.text
    ask = client.post(f"/learn/{student.id}/tasks/loops/chat", data={"text": "give me the answer"})
    # A bare refusal is what we are moving away from: the student must get a real walkthrough.
    assert "walk you through the whole thing, step by step" in ask.text
    assert "The plan, in order" in ask.text
    _assert_no_reference(ask.text, "answer request")
    assert client.post(f"/learn/{student.id}/tasks/loops/chat", data={"text": "  "}).status_code == 422


def test_live_leak_through_ui_is_replaced(client, student) -> None:
    leak = f"```python\n{REFERENCE_SOLUTIONS['search']}```"
    STATE["provider"] = ScriptedProvider([leak, leak])
    response = client.post(f"/learn/{student.id}/tasks/search/chat", data={"text": "please"})
    assert KEPT_NOTE.split(" - ")[0].replace("*", "") in response.text.replace("<em>", "").replace("</em>", "")
    _assert_no_reference(response.text, "live leak")


def test_runs_code_and_completion(client, student) -> None:
    task = COURSE[0]
    payload = {"code": "x = 1", "ok": True,
               "tests": [{"name": t.name, "passed": True} for t in task.tests]}
    response = client.post(f"/learn/{student.id}/tasks/{task.id}/runs", json=payload)
    assert response.status_code == 200
    assert 'data-completed-now="true"' in response.text
    assert client.post(f"/learn/{student.id}/tasks/{task.id}/code", data={"code": "y = 2"}).json() == {"saved": True}
    page = client.get(f"/learn/{student.id}/tasks/{task.id}?tab=solution")
    assert "y = 2" in page.text and "Completed" in page.text


def test_practice_question_reply_deadline_announce(client, student, teacher) -> None:
    created = client.post(f"/learn/{student.id}/practice", data={"task_id": "loops"}, follow_redirects=False)
    assert created.status_code == 303
    assert "count_vowels" in client.get(created.headers["location"]).text
    assert "Drafts" in client.get(f"/learn/{student.id}/tasks?filter=drafts").text

    client.post(f"/learn/{student.id}/tasks/loops/question", data={"body": "Why range?"})
    analytics = client.get("/teach/analytics").text
    assert "Why range?" in analytics
    qid = int(analytics.split("/teach/questions/")[1].split("/")[0])
    client.post(f"/teach/questions/{qid}/reply", data={"body": "See lesson 2"})
    assert "See lesson 2" in client.get(f"/learn/{student.id}/tasks/loops?tab=resources").text
    assert client.post("/teach/questions/9999/reply", data={"body": "x"}).status_code == 404

    assert client.post("/teach/tasks/loops/deadline", data={"due": "2026-13-40"}).status_code == 422
    assert client.post("/teach/tasks/nope/deadline", data={"due": ""}).status_code == 404
    client.post("/teach/tasks/loops/deadline", data={"due": "2026-12-24"})
    assert "due 2026-12-24" in client.get(f"/learn/{student.id}/tasks").text
    client.post("/teach/announce", data={"body": "Exam on Friday"})
    assert "Exam on Friday" in client.get(f"/learn/{student.id}").text


def test_not_found(client, student, teacher) -> None:
    assert client.get("/learn/999").status_code == 404
    assert client.get(f"/learn/{teacher.id}").status_code == 404
    assert client.get(f"/learn/{student.id}/tasks/nope").status_code == 404
    assert client.get(f"/learn/{student.id}/materials/nope").status_code == 404
