// 프론트엔드 공통 API 설정 파일

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || "http://localhost:8000";

/**
 * 전역 API 호출 헬퍼 함수
 */
async function request(endpoint, options = {}) {
    const url = `${API_BASE_URL}${endpoint}`;
    
    const headers = {
        "Content-Type": "application/json",
        ...options.headers,
    };

    const config = {
        // LLM 응답이 멈춰도 로딩이 끝나도록 90초 제한
        signal: AbortSignal.timeout(90000),
        ...options,
        headers,
    };

    let response;
    try {
        response = await fetch(url, config);
    } catch (err) {
        if (err.name === "TimeoutError") {
            throw new Error("응답이 너무 오래 걸립니다. 잠시 후 다시 시도하세요.", { cause: err });
        }
        throw new Error("FastAPI 서버에 연결할 수 없습니다. 서버가 실행 중인지 확인하세요.", { cause: err });
    }

    if (!response.ok) {
        // FastAPI HTTPException은 {"detail": "..."} 형태로 온다
        const body = await response.json().catch(() => ({}));
        const detail = typeof body.detail === "string" ? body.detail : "";
        throw new Error(detail || `서버 오류: ${response.status}`);
    }
    
    return response.json();
}

// 명세서에 명시된 필수 API 호출 연동 함수 목록
export const api = {
    checkHealth: () => request("/health"),
    getJobs: () => request("/jobs"),
    analyzeCareer: (payload) => request("/analyze", {
        method: "POST",
        body: JSON.stringify(payload)
    })
};