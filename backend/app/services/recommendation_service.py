DEFAULT_RECOMMENDED_SECONDS = 480
GENTLE_RECOMMENDED_SECONDS = 420
GENTLE_CONCERNS = {"dry", "tight", "sensitive", "itchy"}
CONCERN_LABELS = {
    "dry": "건조함",
    "tight": "당김",
    "sensitive": "민감함",
    "redness": "붉음",
    "acne": "트러블",
    "dullness": "칙칙함",
}


def create_shower_plan(concerns: list[str]) -> tuple[int, str]:
    normalized_concerns = {
        concern.strip().lower()
        for concern in concerns
        if isinstance(concern, str) and concern.strip()
    }

    if normalized_concerns & GENTLE_CONCERNS:
        return (
            GENTLE_RECOMMENDED_SECONDS,
            "건조함이나 민감함을 고려해 너무 길지 않은 7분 샤워 시간을 제안해요.",
        )

    return (
        DEFAULT_RECOMMENDED_SECONDS,
        "일상적인 샤워 루틴을 기준으로 8분을 권장해요.",
    )


def _summarize_concerns(concerns: list[str] | None) -> str:
    if not concerns:
        return ""

    labels = []
    for concern in concerns:
        if not isinstance(concern, str):
            continue
        label = CONCERN_LABELS.get(concern.strip().lower())
        if label and label not in labels:
            labels.append(label)

    if not labels:
        return ""

    return ", ".join(labels[:2])


def create_shower_feedback(
    measured_seconds: int,
    recommended_seconds: int,
    concerns: list[str] | None = None,
    plan_reason: str | None = None,
) -> str:
    difference = measured_seconds - recommended_seconds
    concern_summary = _summarize_concerns(concerns)
    concern_phrase = (
        f" {concern_summary} 고민을 고려하면"
        if concern_summary
        else ""
    )
    plan_phrase = (
        " 샤워 전 추천 루틴의 의도를 이어가며"
        if isinstance(plan_reason, str) and plan_reason.strip()
        else ""
    )

    if difference <= -60:
        return (
            f"권장 시간보다 {abs(difference)}초 짧게 산뜻하게 마무리했어요."
            f"{concern_phrase}{plan_phrase} 시간보다 편안한 루틴감을 우선해도 괜찮아요."
        )
    if difference <= -31:
        return (
            f"권장 시간보다 {abs(difference)}초 정도 일찍 마무리했어요."
            f"{concern_phrase}{plan_phrase} 현재 루틴이 편안했다면 무리해서 시간을 늘리기보다 흐름을 유지해도 좋아요."
        )
    if difference <= 30:
        return (
            "권장 시간에 가까운 균형 잡힌 샤워였어요."
            f"{concern_phrase}{plan_phrase} 지금처럼 부담이 적은 패턴을 이어가도 좋아요."
        )
    if difference <= 90:
        return (
            f"권장 시간보다 {difference}초 길게 샤워했어요."
            f"{concern_phrase}{plan_phrase} 다음 루틴에서는 마무리 순서를 미리 정해 시간을 조금 줄여보세요."
        )

    return (
        "권장 시간보다 꽤 긴 샤워였어요."
        f"{concern_phrase}{plan_phrase} 따뜻한 물에 오래 머문 뒤에는 물기를 부드럽게 닦고 보습으로 마무리해 주세요."
    )


def create_pith_recommendations(skin_condition: str) -> list[str]:
    normalized_condition = skin_condition.strip().lower()

    dryness_hint = any(
        keyword in normalized_condition
        for keyword in ["dry", "dryness", "tight", "건조", "당김"]
    )
    sensitivity_hint = any(
        keyword in normalized_condition
        for keyword in ["sensitive", "red", "redness", "itchy", "민감", "붉", "가려"]
    )

    hydrator_reason = (
        "아우라 하이드레이터는 샤워 후 부족해지기 쉬운 수분을 빠르게 채워 건조함과 당김을 부드럽게 완화하는 데 도움을 줍니다."
        if dryness_hint
        else "아우라 하이드레이터는 샤워 후 피부의 수분감을 더하고 보습막을 형성해 편안한 마무리를 도와줍니다."
    )

    cleanser_reason = (
        "실크 클렌저는 피부 장벽을 고려한 부드러운 세정으로 샤워 후 예민해진 피부 부담을 줄여줍니다."
        if sensitivity_hint
        else "실크 클렌저는 필요한 수분감은 남기면서 노폐물을 부드럽게 씻어내 매일 쓰기 좋은 세정 루틴을 만들어줍니다."
    )

    serum_reason = (
        "카밍 세럼은 민감함과 붉어짐이 신경 쓰이는 피부를 차분하게 진정시키는 케어로 잘 어울립니다."
        if sensitivity_hint
        else "카밍 세럼은 따뜻한 물에 노출된 피부를 편안하게 진정시키고 산뜻한 컨디션을 유지하도록 도와줍니다."
    )

    return [hydrator_reason, cleanser_reason, serum_reason]
