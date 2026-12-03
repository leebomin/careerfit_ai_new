# backend/routers/jobs.py

from fastapi import APIRouter

import csv
from pathlib import Path

router = APIRouter()



# 공고 데이터: Git에 포함된 data/jobs.csv를 서버 시작 시 한 번 읽는다
# (careerfit.db는 .gitignore 대상이라 배포·CI 환경에 없으므로 CSV를 사용)
JOBS_CSV = Path(__file__).parent.parent / "data" / "jobs.csv"


def _split_skills(value: str) -> list:
    return [s.strip() for s in value.split(",") if s.strip()]


def _load_jobs() -> list:
    with open(JOBS_CSV, encoding="utf-8-sig") as f:  # 파일에 BOM이 있음
        return [
            {
                **row,
                "id": int(row["id"]),
                "required_skills": _split_skills(row["required_skills"]),
                "preferred_skills": _split_skills(row["preferred_skills"]),
            }
            for row in csv.DictReader(f)
        ]


JOBS = _load_jobs()



@router.get("/jobs", tags=["Jobs"])

def get_jobs():

    """

    취업 공고 목록을 반환하는 엔드포인트.

    data/jobs.csv의 공고를 반환한다.

    """

    return {

        "count": len(JOBS),

        "jobs": JOBS

    }



@router.get("/jobs/{job_id}", tags=["Jobs"])

def get_job_by_id(job_id: int):

    """

    특정 공고의 상세 정보를 반환한다.

    """

    for job in JOBS:

        if job["id"] == job_id:

            return job

    # 찾지 못한 경우

    from fastapi import HTTPException

    raise HTTPException(status_code=404, detail=f"공고 ID {job_id}를 찾을 수 없습니다.")

# 작동 확인: uvicorn main:app --reload --port 8000