from pydantic import BaseModel, Field, model_validator


class GenerateRequest(BaseModel):
    tenant_id: str = Field(..., min_length=1)
    prompt: str = Field(..., min_length=1)
    input_tokens: int = Field(default=100, ge=0)
    cached_input_tokens: int = Field(default=0, ge=0)
    output_tokens: int = Field(default=50, ge=0)
    reasoning_tokens: int = Field(default=0, ge=0)

    @model_validator(mode="after")
    def validate_cached_tokens(self):
        if self.cached_input_tokens > self.input_tokens:
            raise ValueError("cached_input_tokens cannot exceed input_tokens")
        return self


class GenerateResponse(BaseModel):
    event_id: int
    tenant_id: str
    idempotency_key: str
    replayed: bool
    output_text: str
    tokens_billed: dict
    cost_microcents: int
    cost_usd: float


class UsageRollupResponse(BaseModel):
    tenant_id: str
    plan_id: str
    billing_status: str
    api_calls: dict
    tokens: dict
    total_cost_microcents: int
    total_cost_usd: float


class CheckoutRequest(BaseModel):
    tenant_id: str
    success_url: str = "http://localhost:8000/docs"
    cancel_url: str = "http://localhost:8000/docs"
