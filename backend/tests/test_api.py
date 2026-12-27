import json

import pytest

from app.services.answers import read_transcript, split_citations
from benchmarks import answer_benchmark


def ask(client, message, **extra):
    return client.post("/api/v1/chat", json={"message": message, **extra}).json()


def test_catalog_is_loaded(client):
    assert client.get("/api/v1/health").json()["courses"] >= 100


def test_named_course_is_first_source(client):
    body = ask(client, "what do I need before I can take 3902?")
    assert body["sources"][0]["code"] == "CSE 3902"
    assert "2421 or 3430" in body["answer"]
    assert body["cited"] == [1]


def test_specialization_comes_from_the_official_page(client):
    body = ask(client, "which electives count toward the AI specialization")
    assert body["sources"][0]["code"] == "spec-ai"
    assert "CSE 5526" in body["answer"] and "CSE 5522" not in body["answer"]


def test_off_topic_question_is_refused(client):
    body = ask(client, "How do I get a parking permit?")
    assert body["sources"] == [] and "couldn't find" in body["answer"]


def test_question_about_a_target_course_not_the_finished_ones(client):
    body = ask(client, "I finished CSE 2221 and 2231, can I take CSE 5523 next?")
    assert body["eligibility"]["course"] == "CSE 5523"
    assert body["eligibility"]["status"] == "not_eligible"


def test_follow_up_uses_the_previous_question(client):
    history = [{"role": "user", "content": "tell me about CSE 5433"}, {"role": "assistant", "content": "..."}]
    assert ask(client, "when is it offered?", history=history)["sources"][0]["code"] == "CSE 5433"


@pytest.mark.parametrize("filters, allowed", [
    ({"min_level": 5900, "max_level": 5999}, lambda s: s["code"].startswith("CSE 59")),
    ({"specialization": "Artificial Intelligence"}, lambda s: s["code"] in
     {f"CSE {n}" for n in (3521, 5523, 5524, 5525, 5526, 5243, 5914)}),
])
def test_filters_apply_to_chat(client, filters, allowed):
    sources = ask(client, "a class about machine learning", filters=filters)["sources"]
    courses = [s for s in sources if s["kind"] == "course"]
    assert courses and all(allowed(s) for s in courses)


def test_read_transcript(client):
    roles = read_transcript("I'm taking 2321 now, finished 2221 and Math 1151, but not 2231. Can I take 2331?")
    assert roles == {"target": ["CSE 2331"], "completed": ["CSE 2221", "MATH 1151"],
                     "in_progress": ["CSE 2321"], "not_taken": ["CSE 2231"]}


def test_eligibility_endpoint(client):
    url = "/api/v1/eligibility"
    ok = client.post(url, json={"course": "3901", "completed": ["2231", "cse 2321", "CSE-2421"], "major": "CSE"})
    assert ok.json()["status"] == "eligible"
    assert client.post(url, json={"course": "CSE 9999"}).status_code == 404
    assert client.post(url, json={"course": "banana"}).status_code == 422


def test_course_endpoints(client):
    assert client.get("/api/v1/courses/cse-3902").json()["credit_hours"] == 4
    assert all(c["code"][4] == "2" for c in client.get("/api/v1/courses?level=2000").json())


def events(client, message):
    text = client.post("/api/v1/chat/stream", json={"message": message}).text
    return [json.loads(line[6:]) for line in text.splitlines() if line.startswith("data: ")]


def test_llm_answer_streams_with_citations(client, fake_llm):
    got = events(client, "what do I need before 3902?")
    assert [e["type"] for e in got] == ["sources", "token", "token", "done"]
    assert got[-1]["mode"] == "llm" and got[-1]["cited"] == [1]


def test_llm_is_given_the_verdict_and_sources(client, fake_llm):
    ask(client, "I finished 2221, can I take 2331?")
    prompt = fake_llm["requests"][0]["messages"][-1]["content"]
    assert "Eligibility check (decided by code):\nNot yet." in prompt and "[1] CSE 2331" in prompt


def test_llm_is_not_called_for_off_topic_questions(client, fake_llm):
    ask(client, "How do I get a parking permit?")
    assert fake_llm["requests"] == []


def test_invented_citation_numbers_are_dropped(client, fake_llm):
    fake_llm["tokens"] = ["See [1] and [99]."]
    assert ask(client, "what do I need before 3902?")["cited"] == [1]


@pytest.mark.parametrize("tokens, expected", [
    (["Take it [1, 2]."], "Take it [1][2]."),
    (["Take it [", "1", ", 2", "]", " now"], "Take it [1][2] now"),
    (["No [1, Eligibility check]."], "No [1]."),
    (["Both [1; 2] and [3]"], "Both [1][2] and [3]"),
    (["See [the page](https://osu.edu) [note"], "See [the page](https://osu.edu) [note"),
])
def test_split_citations(tokens, expected):
    assert "".join(split_citations(tokens)) == expected


def test_combined_citations_are_listed_as_sources(client, fake_llm):
    fake_llm["tokens"] = ["Take 2231 first [1", ", 2]."]
    body = ask(client, "I finished 2221, can I take 2331?")
    assert body["cited"] == [1, 2] and "[1][2]" in body["answer"]


@pytest.mark.parametrize("behavior", ["error", "slow", "dies"])
def test_llm_failure_falls_back_to_catalog_text(client, fake_llm, behavior):
    fake_llm["behavior"] = behavior
    body = ask(client, "what do I need before 3902?")
    assert body["mode"] == "catalog" and body["notice"] and body["llm_error"]
    assert "2421 or 3430" in body["answer"]


@pytest.mark.parametrize("behavior, requests, error", [("busy", 2, None), ("error", 1, "InternalServerError")])
def test_benchmark_retries_only_when_rate_limited(client, fake_llm, monkeypatch, behavior, requests, error):
    monkeypatch.setattr(answer_benchmark, "RATE_LIMIT_WAITS", (0,))
    fake_llm["behavior"] = behavior
    assert answer_benchmark.ask("what do I need before 3902?")[-1]["llm_error"] == error
    assert len(fake_llm["requests"]) == requests
