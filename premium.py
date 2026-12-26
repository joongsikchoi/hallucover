"""AI 배상책임보험 보험료 계산 규칙. 화면(gui.py)과 테스트가 함께 쓴다.

기준: 2025년 표준형, 보상한도 1억/1억, 자기부담금 500만원
"""

BASE_PREMIUM = {
    "1억 이하": 215_200, "1.5억 이하": 241_700, "2억 이하": 248_300, "3억 이하": 284_200,
    "4억 이하": 346_800, "5억 이하": 391_300, "5억 초과": 555_900,
}
JOB_WEIGHT = {"변호사": 1.3, "변리사": 1.2, "법무사": 1.1, "기타": 1.0}
TASK_WEIGHT = {
    "판례·법령 검색 후 소장·준비서면에 직접 인용": 1.4,
    "법률의견서 작성": 1.3,
    "계약서 조항 작성": 1.2,
    "계약서 검토 및 리스크 포인트 추출": 1.0,
    "판례·판결문 요약 및 리서치": 0.8,
    "문서 초안 작성 (전면 재검토 전제)": 0.7,
    "의뢰인 상담 내용 정리": 0.6,
    "자료 정리·번역·기일 관리": 0.5,
}
AI_RISK = {"L1 저위험 (+0%)": 0.00, "L2 중위험 (+10%)": 0.10, "L3 고위험 (+20%)": 0.20}
SKILL_DISCOUNT = {"1~2년": 0.00, "3~4년 (-10%)": 0.10, "5~9년 (-15%)": 0.15, "10~14년 (-20%)": 0.20, "15년 이상 (-30%)": 0.30}

# 갱신 요율: (이름, [(선택지, 가산율)])
RENEWAL_FACTORS = {
    "과거 클레임 이력": [("무사고", 0.00), ("부분 보상 이력", 0.15), ("면책 이력", 0.30)],
    "준칙 준수율": [("90% 이상", 0.00), ("70~90%", 0.10), ("70% 미만", 0.20)],
    "사용 AI 모델": [("LegalBench 고득점", 0.00), ("범용 유료 모델", 0.08), ("무료·저성능 모델", 0.15)],
    "고위험 업무 비중": [("30% 미만", 0.00), ("30~60%", 0.08), ("60% 초과", 0.15)],
    "전문 경력·AI 숙련": [("3년 이상", 0.00), ("1~3년", 0.05), ("1년 미만", 0.10)],
    "월평균 AI 사용 빈도": [("적정", 0.00), ("고빈도", 0.05), ("초고빈도", 0.10)],
    "사건 난이도": [("일반 업무", 0.00), ("전문 업무", 0.15)],
    "피해 예상액": [("5천만 원 미만", 0.00), ("5천만~1억 원", 0.10), ("1억 원 초과", 0.20)],
    "관리 조직 규모": [("1인 단독", 0.00), ("2~4인", -0.05), ("5~10인", -0.10)],
    "AI 솔루션 인증": [("미인증", 0.00), ("인증 모델", -0.05)],
}


def task_weight(tasks):
    """선택한 업무의 평균 가중치에 고위험 집중도 보정을 곱한다. 업무가 없으면 None."""
    if not tasks:
        return None
    w = [TASK_WEIGHT[t] for t in tasks]
    ratio = sum(x >= 1.0 for x in w) / len(w)
    corr = 1.2 if ratio > 0.7 else 1.0 if ratio >= 0.4 else 0.9
    avg = sum(w) / len(w)
    return {"avg": avg, "corr": corr, "final": round(avg * corr, 4)}


def initial_premium(base, job, task, ai, skill, investigating=False):
    """초기 보험료. 100원 단위로 반올림한다."""
    raw = base * job * task * (1 + ai) * (1 - skill) * (1.1 if investigating else 1.0)
    return round(raw / 100) * 100


def claim_verdict(track_a, compliance, zone):
    """보상 판정.

    track_a: 자동 로그가 있으면 True. compliance: 준칙별 준수 여부 목록.
    zone: 오류가 난 구간. "ai"(AI 원문), "mixed"(혼합), "human"(전문직이 고친 부분)
    """
    if not any(compliance):
        return "면책"
    if track_a:
        if zone == "human":
            return "면책"
        return "전액 보상" if zone == "ai" and all(compliance) else "부분 보상"
    return "부분 보상 (상한)" if all(compliance) else "감액"


def renewal_premium(base, factors):
    """갱신 배수와 보험료."""
    mult = 1.0 + sum(factors)
    return mult, round(base * mult / 100) * 100
