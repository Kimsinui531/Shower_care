import json
import os


OPENAI_TIMEOUT_SECONDS = 8.0
ALLOWED_SHOWER_PLAN_SECONDS = set(range(300, 601, 30))
ALLOWED_CONCERNS = {"dry", "tight", "sensitive", "redness", "acne", "dullness"}
CONCERN_LABELS = {
    "dry": "건조함",
    "tight": "당김",
    "sensitive": "민감함",
    "redness": "붉음/홍조 고민",
    "acne": "트러블/여드름 고민",
    "dullness": "칙칙함 고민",
}


def _has_openai_key() -> bool:
    return bool(os.getenv("OPENAI_API_KEY", "").strip())


def _get_model() -> str:
    return os.getenv("OPENAI_MODEL", "gpt-5.6-luna").strip() or "gpt-5.6-luna"


def _create_client():
    if not _has_openai_key():
        return None

    try:
        from openai import OpenAI
    except Exception:
        return None

    return OpenAI(timeout=OPENAI_TIMEOUT_SECONDS)


def _normalize_concerns(concerns: list[str] | None) -> list[str]:
    if not concerns:
        return []

    normalized = []
    for concern in concerns:
        if not isinstance(concern, str):
            continue
        value = concern.strip().lower()
        if value in ALLOWED_CONCERNS and value not in normalized:
            normalized.append(value)
    return normalized


def _has_korean(text: str) -> bool:
    return any("가" <= character <= "힣" for character in text)


def _is_valid_recommended_seconds(value: object) -> bool:
    return isinstance(value, int) and value in ALLOWED_SHOWER_PLAN_SECONDS


def _is_valid_short_korean_text(value: object, max_length: int = 180) -> bool:
    return (
        isinstance(value, str)
        and bool(value.strip())
        and len(value.strip()) <= max_length
        and _has_korean(value)
    )


def create_openai_shower_plan(concerns: list[str]) -> tuple[int, str] | None:
    client = _create_client()
    if client is None:
        return None

    normalized_concerns = _normalize_concerns(concerns)
    concern_description = (
        ", ".join(
            f"{concern} = {CONCERN_LABELS[concern]}"
            for concern in normalized_concerns
        )
        if normalized_concerns
        else "선택된 피부 고민 없음"
    )

    prompt = f"""
Shower Care 앱에서 사용할 개인화 샤워 계획을 한국어로 작성해 주세요.

사용자 피부 고민:
{concern_description}

가능한 피부 고민 의미:
- dry = 건조함
- tight = 당김
- sensitive = 민감함
- redness = 붉음/홍조 고민
- acne = 트러블/여드름 고민
- dullness = 칙칙함 고민

출력 규칙:
- 이 서비스는 의료 처방이나 진단 서비스가 아닙니다.
- 의학적 진단, 피부 질환 진단, 치료 효과 주장을 하지 마세요.
- 반드시 한국어로 작성하세요.
- 부드러운 wellness guidance 톤을 사용하세요.
- 사용자의 피부 고민을 자연스럽게 반영하세요.
- 과장된 표현을 피하세요.
- recommended_seconds는 300초부터 600초 사이의 30초 단위 정수만 사용하세요.
- reason은 모바일 UI에 표시할 1~2문장으로 작성하세요.
""".strip()

    schema = {
        "type": "object",
        "additionalProperties": False,
        "properties": {
            "recommended_seconds": {
                "type": "integer",
                "enum": sorted(ALLOWED_SHOWER_PLAN_SECONDS),
            },
            "reason": {"type": "string", "minLength": 1},
        },
        "required": ["recommended_seconds", "reason"],
    }

    try:
        response = client.responses.create(
            model=_get_model(),
            input=prompt,
            text={
                "format": {
                    "type": "json_schema",
                    "name": "shower_plan",
                    "schema": schema,
                    "strict": True,
                }
            },
        )
        parsed = json.loads((response.output_text or "").strip())
    except Exception:
        return None

    recommended_seconds = parsed.get("recommended_seconds")
    reason = parsed.get("reason")

    if not _is_valid_recommended_seconds(recommended_seconds):
        return None
    if not _is_valid_short_korean_text(reason):
        return None

    return recommended_seconds, reason.strip()


def create_openai_shower_feedback(
    measured_seconds: int,
    recommended_seconds: int,
    concerns: list[str] | None = None,
    plan_reason: str | None = None,
) -> str | None:
    client = _create_client()
    if client is None:
        return None

    difference = measured_seconds - recommended_seconds
    if difference <= -60:
        timing_context = "권장 시간보다 상당히 짧음"
        guidance_focus = "짧게 끝난 사실을 인정하되, 무조건 더 오래 씻으라고 하지 말고 편안한 루틴 유지와 필요한 케어를 안내"
    elif difference <= -31:
        timing_context = "권장 시간보다 약간 짧음"
        guidance_focus = "권장보다 조금 일찍 끝난 사실을 자연스럽게 알려주고, 피부 고민을 반영해 현재 루틴의 편안함과 지속 가능성을 중심으로 안내"
    elif difference <= 30:
        timing_context = "권장 시간과 비슷함"
        guidance_focus = "권장 루틴에 잘 맞춘 점과 현재 패턴을 유지해볼 수 있다는 방향"
    elif difference <= 90:
        timing_context = "권장 시간보다 약간 김"
        guidance_focus = "조금 길어진 흐름을 부드럽게 짚고 다음 루틴에서 부담 없이 조절하는 방향"
    else:
        timing_context = "권장 시간보다 많이 김"
        guidance_focus = "권장보다 꽤 길어진 점을 명확히 반영하고 피부 고민에 맞춰 시간을 줄이는 구체적 행동 제안"

    normalized_concerns = _normalize_concerns(concerns)
    concern_context = (
        ", ".join(f"{concern} = {CONCERN_LABELS[concern]}" for concern in normalized_concerns)
        if normalized_concerns
        else "선택된 피부 고민 없음"
    )
    clean_plan_reason = plan_reason.strip() if isinstance(plan_reason, str) and plan_reason.strip() else "전달된 shower-plan 이유 없음"

    prompt = f"""
Shower Care 모바일 앱의 샤워 결과 카드에 표시할 개인화 한국어 피드백을 작성해 주세요.

입력:
- 실제 샤워 시간: {measured_seconds}초
- 권장 샤워 시간: {recommended_seconds}초
- 차이: {difference}초
- 비교: {timing_context}
- 피부 고민: {concern_context}
- 샤워 전 AI 추천 이유: {clean_plan_reason}
- 이번 피드백의 핵심 방향: {guidance_focus}

피드백 작성 전에 내부적으로 반드시 고려할 정보:
1. 사용자의 피부 고민 조합
2. 권장 샤워 시간
3. 실제 샤워 시간
4. 실제 시간과 권장 시간의 차이
5. 샤워 전 AI 추천 이유

상황 이해:
- 차이가 -60초 이하이면 권장 시간보다 상당히 짧은 샤워입니다.
- 차이가 -59~-31초이면 권장 시간보다 약간 짧은 샤워입니다.
- 차이가 -30~30초이면 권장 시간과 거의 비슷한 샤워입니다.
- 차이가 31~90초이면 권장 시간보다 약간 긴 샤워입니다.
- 차이가 91초 이상이면 권장 시간보다 많이 긴 샤워입니다.

내용 방향:
- 최종 문장에는 시간 비교 결과가 드러나야 합니다.
- 최종 문장에는 피부 고민 또는 샤워 전 AI 추천 이유가 자연스럽게 드러나야 합니다.
- 여러 피부 고민이 있으면 가장 관련성이 높은 1~2개를 골라 자연스럽게 반영하세요.
- 권장보다 짧더라도 무조건 더 오래 씻으라고 지시하지 마세요.
- 권장과 비슷하면 유지 가능한 루틴이라는 관점으로 안내하세요.
- 권장보다 길면 피부 고민에 맞춰 다음 루틴에서 조절할 수 있는 행동을 제안하세요.
- 시간 숫자를 초 또는 분 단위로 자연스럽게 언급하되, 사용자가 체감할 수 있게 표현하세요.
- 샤워 전 추천 이유와 샤워 후 결과가 이어진다는 느낌이 나야 합니다.

출력 규칙:
- 반드시 한국어
- 2~3문장
- 대략 70~160자
- 모바일 UI에 바로 보여줄 수 있게 짧고 자연스럽게
- 부드러운 웰니스 톤
- 사용자를 압박하거나 판단하지 않음
- 의학적 진단, 피부 질환 판단, 치료 효과 주장 금지
- 모든 결과를 같은 문장 템플릿으로 만들지 않음
- 첫 문장을 "오늘", "오늘은", "오늘 샤워는"으로 시작하지 않음
- 항상 "권장 시간보다"로 시작하지 않음
- 항상 "다음에는 조금 일찍" 또는 "조금 줄여보세요"로 끝내지 않음
- 입력 상태가 다르면 시간 평가, 피부 고민 반영, 다음 행동 제안의 내용도 달라져야 함
- 표현만 바꾸지 말고 조언의 초점 자체를 입력에 맞춰 다르게 작성
- 사실을 만들어내지 않음
""".strip()

    try:
        response = client.responses.create(
            model=_get_model(),
            input=prompt,
        )
        feedback = (response.output_text or "").strip()
    except Exception:
        return None

    if not _is_valid_short_korean_text(feedback, max_length=220):
        return None

    return feedback


def create_openai_pith_recommendations(skin_condition: str) -> list[str] | None:
    client = _create_client()
    if client is None:
        return None

    prompt = f"""
Shower Care 앱의 Pith 제품 추천 이유를 한국어로 작성해 주세요.

사용자 피부 상태:
{skin_condition}

제품 순서는 반드시 유지하세요.
1. 아우라 하이드레이터: 샤워 후 수분 공급 및 보습 관리
2. 실크 클렌저: 부드러운 세정, 피부 장벽을 고려한 세정
3. 카밍 세럼: 민감함과 붉어짐을 편안하게 진정시키는 관리

출력 조건:
- recommendations 배열은 정확히 3개
- 각 항목은 한국어 string
- 각 항목은 1~2문장
- 선택된 피부 상태를 자연스럽게 반영
- 과장 광고, 질병 치료 주장, 의학적 진단 금지
""".strip()

    schema = {
        "type": "object",
        "additionalProperties": False,
        "properties": {
            "recommendations": {
                "type": "array",
                "minItems": 3,
                "maxItems": 3,
                "items": {"type": "string", "minLength": 1},
            }
        },
        "required": ["recommendations"],
    }

    try:
        response = client.responses.create(
            model=_get_model(),
            input=prompt,
            text={
                "format": {
                    "type": "json_schema",
                    "name": "pith_recommendations",
                    "schema": schema,
                    "strict": True,
                }
            },
        )
        output_text = (response.output_text or "").strip()
        parsed = json.loads(output_text)
    except Exception:
        return None

    recommendations = parsed.get("recommendations")
    if not isinstance(recommendations, list) or len(recommendations) != 3:
        return None

    cleaned = [
        recommendation.strip()
        for recommendation in recommendations
        if isinstance(recommendation, str) and recommendation.strip()
    ]

    if len(cleaned) != 3:
        return None

    return cleaned
