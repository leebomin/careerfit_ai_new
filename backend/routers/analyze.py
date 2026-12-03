# backend/routers/analyze.py (RAG 연결 최종 버전)

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import List
from services.rag_service import search_documents
from services.llm_service import get_llm_response, LLMServiceError

router = APIRouter()

class AnalyzeRequest(BaseModel):
    major: str
    skills: List[str]
    job_type: str

class AnalyzeResponse(BaseModel):
    answer: str
    sources: List[dict]

@router.post("/analyze", response_model=AnalyzeResponse, tags=["Analyze"])
def analyze_career(request: AnalyzeRequest):
    """RAG 기반 역량 분석: ChromaDB 검색 → Gemini 답변 → sources 반환"""
    query = f"전공: {request.major}, 보유 스킬: {', '.join(request.skills)}, 관심 직무: {request.job_type}"
    context_docs = search_documents(query, n_results=3)
    try:
        result = get_llm_response(query=query, context_docs=context_docs)
    except LLMServiceError as e:
        raise HTTPException(status_code=e.status_code, detail=e.message) from e
    return AnalyzeResponse(answer=result["answer"], sources=result["sources"])