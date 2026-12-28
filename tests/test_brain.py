import pytest

from skywrights import book
from skywrights.rules import FIX, PASS, look

PAGE = "---\ntype: gotcha\ntitle: {title}\ndescription: {description}\nfiles: src/util.py\nsources: PR 14\n---\nText.\n"
TRAP = PAGE.format(title="Browser tests hang", description="Read before you add or change a browser test.")
INDEX = "# What this repo knows\n\n- [Hang](gotchas/hang.md): before a browser test.\n"


def answer(project, files):
    project.commit("work", files)
    return look(project.repo, "main", "work")


def test_a_good_page_with_its_index_line_needs_no_plan_and_the_reviewer_reads_it(project):
    found = answer(
        project,
        {"skywrights/brain/index.md": INDEX, "skywrights/brain/gotchas/hang.md": TRAP, "src/util.py": "x = 2\n"},
    )
    assert (found.word, found.fix, found.needs) == (PASS, [], [])
    assert [places for question, places in found.ask if "brain pages are read" in question] == [
        ["skywrights/brain/gotchas/hang.md"]
    ]


def test_a_page_without_a_source_an_index_line_or_a_real_file_is_to_fix(project):
    page = TRAP.replace("sources: PR 14\n", "").replace("src/util.py", "src/gone.py") + "[more](../areas/x.md)\n"
    found = answer(project, {"skywrights/brain/gotchas/hang.md": page})
    assert found.word == FIX
    text = "\n".join(found.fix)
    assert "no sources" in text
    assert "no line in skywrights/brain/index.md" in text
    assert "about src/gone.py" in text
    assert "links to ../areas/x.md" in text


def test_the_example_link_in_a_fresh_index_is_no_problem(project):
    project.write({"skywrights/commands.md": "Test: pytest\n"})
    project.git("add", "-A")
    project.git("commit", "-q", "-m", "commands")
    project.git("switch", "-q", "main")
    project.git("merge", "-q", "work")
    project.git("switch", "-q", "work")
    from skywrights.init import init

    init(project.repo, lambda said: None)
    found = answer(project, {})
    assert not [item for item in found.fix if "links to" in item]


def test_a_long_page_is_to_fix(project):
    long = TRAP + "line\n" * 90
    found = answer(project, {"skywrights/brain/index.md": INDEX, "skywrights/brain/gotchas/hang.md": long})
    assert any("longer than 80 lines" in item for item in found.fix)


def test_code_that_a_page_describes_changed_and_the_page_did_not(project):
    project.on_main("brain", {"skywrights/brain/index.md": INDEX, "skywrights/brain/gotchas/hang.md": TRAP})
    project.git("merge", "-q", "main")
    found = answer(project, {"src/util.py": "def one():\n    return 2\n"})
    assert (
        "The code these brain pages describe changed, and the pages didn't. Is each still true?",
        ["skywrights/brain/gotchas/hang.md"],
    ) in found.ask


def test_an_edited_source_is_a_question(project):
    project.on_main("raw", {"skywrights/brain/raw/prd.md": "Old.\n"})
    project.git("merge", "-q", "main")
    found = answer(project, {"skywrights/brain/raw/prd.md": "New.\n"})
    assert any("Sources in the brain were edited" in question for question, _ in found.ask)


def test_search_finds_a_page_of_the_brain(project):
    project.write({"skywrights/brain/gotchas/hang.md": TRAP, "skywrights/brain/index.md": "browser test hang\n"})
    found = [place for place, _ in book.search("browser test", root=project.folder)]
    assert found[0] == "skywrights/brain/gotchas/hang.md"
    assert book.top(project.folder / "src") == project.folder
    assert "skywrights/brain/index.md" not in found


def test_an_eval_file_needs_no_plan_but_must_be_json_with_a_task_and_a_date(project):
    good = '{"task": "export", "date": "2026-12-24", "tokens": null}'
    found = answer(project, {"skywrights/evals/2026-12-24-export.json": good, "src/util.py": "x = 2\n"})
    assert (found.word, found.fix, found.needs) == (PASS, [], [])
    found = answer(project, {"skywrights/evals/2026-12-25-bad.json": '{"task": "x"'})
    assert any("isn't a change record" in item for item in found.fix)


RECORD = {
    "task": "settings-screen",
    "date": "2026-12-28",
    "base_commit": "a1b2c3d",
    "skywrights": "1.3.0",
    "branch": "ai/settings-screen",
    "pr": 12,
    "run": "https://github.com/me/it/actions/runs/123",
    "runner": "ai-teammate",
    "minutes": 31.5,
    "tokens": 640000,
    "cost": 2.1,
    "turns": 24,
    "rounds": 1,
    "book": ["plan"],
}


def test_a_change_record_with_every_field_or_with_nulls_passes(project):
    import json

    unknown = dict.fromkeys(RECORD, None) | {"task": "x", "date": "2026-12-28"}
    files = {
        "skywrights/records/2026-12-28-settings-screen.json": json.dumps(RECORD),
        "skywrights/records/2026-12-28-x.json": json.dumps(unknown),
        "skywrights/evals/2026-12-24-old.json": '{"task": "old", "date": "2026-12-24", "sent_back": 2}',
    }
    found = answer(project, files)
    assert (found.word, found.fix, found.needs) == (PASS, [], [])


@pytest.mark.parametrize(
    ("field", "value", "said"),
    [
        ("base_commit", "main", "a commit"),
        ("base_commit", "A1B2C3D", "a commit"),
        ("skywrights", "latest", "a version"),
        ("pr", "12", "a whole number, 1 or more"),
        ("pr", 0, "a whole number, 1 or more"),
        ("tokens", -1, "a whole number, 0 or more"),
        ("turns", 2.5, "a whole number, 0 or more"),
        ("rounds", -1, "a whole number, 0 or more"),
        ("cost", True, "a number, 0 or more"),
        ("minutes", "31", "a number, 0 or more"),
        ("branch", "", "text"),
    ],
)
def test_a_malformed_field_gets_a_clear_message(project, field, value, said):
    import json

    path = "skywrights/records/2026-12-28-bad.json"
    found = answer(project, {path: json.dumps(RECORD | {field: value})})
    assert found.word == FIX
    [item] = found.fix
    assert item.startswith(f"{path}: `{field}` is {json.dumps(value)}, but it must be {said}")
    assert item.endswith("or null when nobody knows it")


def test_a_record_that_is_not_an_object_is_to_fix(project):
    found = answer(project, {"skywrights/records/2026-12-28-list.json": '["task", "date"]'})
    assert any("isn't a change record" in item for item in found.fix)


def test_record_writes_what_a_program_knows_and_null_for_the_rest(project):
    import datetime
    import json

    from skywrights import __version__
    from skywrights.cli import record
    from skywrights.repo import Problem

    base = project.git("rev-parse", "main")
    project.commit("work", {"src/util.py": "x = 2\n"})
    day = datetime.date(2026, 12, 28)
    path = record("settings-screen", project.repo, day, env={})
    found = json.loads((project.folder / path).read_text())
    assert path == "skywrights/records/2026-12-28-settings-screen.json"
    assert (found["base_commit"], found["skywrights"], found["branch"]) == (base, __version__, "work")
    assert (
        found["run"] is found["pr"] is found["tokens"] is found["cost"] is found["minutes"] is found["rounds"] is None
    )
    assert answer(project, {}).fix == []
    with pytest.raises(Problem, match="already there"):
        record("settings-screen", project.repo, day, env={})
    with pytest.raises(Problem, match="only letters"):
        record("../x", project.repo, day, env={})
    job = {"GITHUB_SERVER_URL": "https://github.com", "GITHUB_REPOSITORY": "me/it", "GITHUB_RUN_ID": "9"}
    found = json.loads((project.folder / record("other", project.repo, day, env=job)).read_text())
    assert found["run"] == "https://github.com/me/it/actions/runs/9"
