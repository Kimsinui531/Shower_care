from pydantic import BaseModel, Field, constr


class HealthResponse(BaseModel):
    status: str


class ShowerFeedbackRequest(BaseModel):
    measured_seconds: int = Field(..., ge=0)
    recommended_seconds: int = Field(..., gt=0)
    concerns: list[str] = Field(default_factory=list)
    plan_reason: str | None = None


class ShowerFeedbackResponse(BaseModel):
    feedback: str


class ShowerPlanRequest(BaseModel):
    concerns: list[str] = Field(default_factory=list)


class ShowerPlanResponse(BaseModel):
    recommended_seconds: int
    reason: str


class PithRecommendRequest(BaseModel):
    skin_condition: constr(strip_whitespace=True, min_length=1)


class PithRecommendResponse(BaseModel):
    recommendations: list[str] = Field(..., min_length=3, max_length=3)
