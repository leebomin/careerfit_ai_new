# backend/tests/test_api.py
# 실행: backend 폴더에서 `python -m pytest`
# LLM·ChromaDB는 가짜 함수로 바꿔서, API 키 없이도 응답 구조만 검증한다.

import pytest
from fastapi.testclient import TestClient

import main
from routers import analyze
from services import llm_service
from services.llm_service import build_sources

client = TestClient(main.app)

FAKE_DOCS = [
    {
        "metadata": {"company": "카카오", "title": "데이터 분석가", "required_skills": "Python, SQL", "job_type": "취업"},
        "distance": 0.12,
    }
]


def test_health():
    res = client.get("/health")
    assert res.status_code == 200
    assert res.json()["status"] == "ok"


def test_jobs_list():
    body = client.get("/jobs").json()
    assert body["count"] == len(body["jobs"]) == 21  # data/jobs.csv 행 수
    job = body["jobs"][0]
    assert isinstance(job["id"], int)
    assert isinstance(job["required_skills"], list)
    assert all(isinstance(j["preferred_skills"], list) for j in body["jobs"])


def test_job_by_id():
    assert client.get("/jobs/21").json()["id"] == 21


def test_job_not_found():
    assert client.get("/jobs/9999").status_code == 404


def test_analyze_schema(monkeypatch):
    monkeypatch.setattr(analyze, "search_documents", lambda query, n_results=3: FAKE_DOCS)
    monkeypatch.setattr(
        analyze, "get_llm_response",
        lambda query, context_docs: {"answer": "분석 결과", "sources": build_sources(context_docs)},
    )

    res = client.post("/analyze", json={"major": "통계학", "skills": ["Python", "SQL"], "job_type": "데이터 분석가"})

    assert res.status_code == 200
    body = res.json()
    assert set(body) == {"answer", "sources"}  # /analyze 응답 스키마 고정
    assert body["sources"][0]["company"] == "카카오"


@pytest.mark.parametrize("raw_error, status", [
    ("429 RESOURCE_EXHAUSTED quota", 503),
    ("secret-internal-detail https://internal.example", 502),
])
def test_analyze_llm_failure(monkeypatch, raw_error, status):
    monkeypatch.setattr(analyze, "search_documents", lambda query, n_results=3: FAKE_DOCS)
    monkeypatch.setattr(llm_service, "MOCK_MODE", False)

    def boom(prompt):
        raise RuntimeError(raw_error)

    monkeypatch.setattr(llm_service, "call_llm", boom)

    res = client.post("/analyze", json={"major": "통계학", "skills": ["Python"], "job_type": "데이터 분석가"})

    assert res.status_code == status
    assert raw_error not in res.json()["detail"]  # 원본 오류는 화면에 노출되지 않는다


def test_analyze_missing_field():
    assert client.post("/analyze", json={"major": "통계학"}).status_code == 422


def test_rag_documents_have_required_skills():
    # 출처 카드 '필수 스킬'은 RAG metadata의 required_skills에서 온다
    import json
    from services.rag_service import RAG_JSON
    docs = json.load(open(RAG_JSON, encoding="utf-8"))
    assert all("required_skills" in d["metadata"] for d in docs)


def test_build_sources_defaults():
    assert build_sources([{}]) == [
        {"company": "", "title": "", "required_skills": "", "job_type": "", "distance": 0}
    ]
