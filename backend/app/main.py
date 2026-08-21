from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv

from app.schemas import (
    HealthResponse,
    PithRecommendRequest,
    PithRecommendResponse,
    ShowerFeedbackRequest,
    ShowerFeedbackResponse,
    ShowerPlanRequest,
    ShowerPlanResponse,
)
from app.services.openai_service import (
    create_openai_pith_recommendations,
    create_openai_shower_feedback,
    create_openai_shower_plan,
)
from app.services.recommendation_service import (
    create_pith_recommendations,
    create_shower_plan,
    create_shower_feedback,
)


load_dotenv()

app = FastAPI(
    title="Shower Care Backend",
    description="FastAPI backend for Zero-UI personalized shower care.",
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health", response_model=HealthResponse)
def health_check() -> HealthResponse:
    return HealthResponse(status="ok")


@app.post("/api/shower-feedback", response_model=ShowerFeedbackResponse)
def shower_feedback(payload: ShowerFeedbackRequest) -> ShowerFeedbackResponse:
    feedback = create_openai_shower_feedback(
        measured_seconds=payload.measured_seconds,
        recommended_seconds=payload.recommended_seconds,
        concerns=payload.concerns,
        plan_reason=payload.plan_reason,
    )

    if feedback:
        print("[ShowerCare] shower feedback source=openai")
    else:
        print("[ShowerCare] shower feedback source=fallback")
        feedback = create_shower_feedback(
            measured_seconds=payload.measured_seconds,
            recommended_seconds=payload.recommended_seconds,
            concerns=payload.concerns,
            plan_reason=payload.plan_reason,
        )

    return ShowerFeedbackResponse(feedback=feedback)


@app.post("/api/shower-plan", response_model=ShowerPlanResponse)
def shower_plan(payload: ShowerPlanRequest) -> ShowerPlanResponse:
    plan = create_openai_shower_plan(payload.concerns)

    if plan:
        print("[ShowerCare] shower plan source=openai")
        recommended_seconds, reason = plan
    else:
        print("[ShowerCare] shower plan source=fallback")
        recommended_seconds, reason = create_shower_plan(payload.concerns)

    return ShowerPlanResponse(
        recommended_seconds=recommended_seconds,
        reason=reason,
    )


@app.post("/api/pith-recommend", response_model=PithRecommendResponse)
def pith_recommend(payload: PithRecommendRequest) -> PithRecommendResponse:
    recommendations = create_openai_pith_recommendations(
        skin_condition=payload.skin_condition
    )

    if recommendations:
        print("[ShowerCare] pith recommendation source=openai")
    else:
        print("[ShowerCare] pith recommendation source=fallback")
        recommendations = create_pith_recommendations(
            skin_condition=payload.skin_condition
        )

    return PithRecommendResponse(recommendations=recommendations)
