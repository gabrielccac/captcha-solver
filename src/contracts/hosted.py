"""Wire models shared by hosted REST and the hosted MCP service."""

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator


class HealthResponse(BaseModel):
    status: Literal["ok"] = Field(description="Service is available.")
    service: Literal["meu-inss"] = Field(description="Hosted service name.")
    version: str = Field(description="Hosted service version.")


class WorkerUnavailableResponse(BaseModel):
    status: Literal["worker_unavailable"] = Field(description="The login worker has stopped.")


class ErrorResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    error: str = Field(description="Sanitized service error code.")


class CatalogEndpoint(BaseModel):
    path: str = Field(description="Allowed INSS path template.")
    query: dict[str, str] = Field(description="Catalog query parameters for this path.")
    response: Literal["json", "pdf"] = Field(description="Upstream response format.")
    description: str = Field(description="Usage and path substitution rules.")


class CatalogResponse(BaseModel):
    endpoints: list[CatalogEndpoint] = Field(description="Allowed read-only INSS endpoints.")


class HostedRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, hide_input_in_errors=True)


class AuthJobRequest(HostedRequest):
    cpf: str = Field(
        pattern=r"^(?:[0-9]{11}|[0-9]{3}\.[0-9]{3}\.[0-9]{3}-[0-9]{2})$",
        description="CPF as eleven ASCII digits, with optional standard punctuation.",
    )
    password: str = Field(
        min_length=1, max_length=256, repr=False,
        description="Gov.br password.", json_schema_extra={"writeOnly": True},
    )

    @field_validator("password", mode="wrap")
    @classmethod
    def validate_password(cls, value, handler):
        # Preserve the existing Python length check for escaped surrogate code points.
        if isinstance(value, str) and 1 <= len(value) <= 256:
            return value
        return handler(value)


class AuthJobStatusResponse(BaseModel):
    job_id: str = Field(description="Opaque login job identifier.")
    status: Literal["queued", "running", "succeeded", "failed"] = Field(description="Current job state.")
    created_at: float = Field(description="Job creation time in Unix seconds.")
    queue_position: int | None = Field(description="One-based wait position while queued.")
    session_id: str | None = Field(description="Opaque session identifier on success.")
    code: str | None = Field(description="Sanitized completion code, when available.")
    timing: dict[str, Any] | None = Field(description="Login diagnostics and timings, when available.")


class AuthJobQueuedResponse(AuthJobStatusResponse):
    """Current job state, including an existing job on idempotency replay."""


class TokenLifetime(BaseModel):
    issued_at: str | None = Field(description="UTC issue timestamp as ISO 8601.")
    expires_at: str | None = Field(description="UTC expiry timestamp as ISO 8601.")
    declared_lifetime_seconds: float | None = Field(description="Time from issue to expiry in seconds.")
    remaining_seconds: float | None = Field(description="Seconds until expiry, floored at zero.")


class TokenValidity(BaseModel):
    checked_at: str = Field(description="UTC time of the validity check as ISO 8601.")
    authorization: TokenLifetime = Field(description="Authorization token validity.")
    mi_token: TokenLifetime = Field(description="miToken validity.")
    session_remaining_seconds: float | None = Field(description="Minimum remaining lifetime across both tokens.")


class Benefit(BaseModel):
    benefit_number: str = Field(description="Benefit number as a digit string.")
    benefit_name: Any = Field(description="Upstream benefit description or name, or null.")
    benefit_type_code: Any = Field(description="Upstream benefit species code, or null.")
    benefit_status: Any = Field(description="Upstream benefit status, or null.")
    benefit_start_date: Any = Field(description="Upstream start date, or null.")
    decision_date: Any = Field(description="Upstream decision date, or null.")
    denial_date: Any = Field(description="Upstream denial date, or null.")


class MedicalReport(Benefit):
    availability: Literal["not_checked"] = Field(description="Availability marker before fetching the PDF.")


class SessionStatusResponse(BaseModel):
    session_id: str = Field(description="Opaque session identifier.")
    status: Literal["active", "renewal_needed"] = Field(description="Current API token validity state.")
    cpf_mask: str = Field(description="Masked CPF.")
    version: int = Field(description="Current credential bundle revision.")
    retained_until: float = Field(description="Session retention deadline in Unix seconds.")
    token_validity: TokenValidity = Field(description="Validity metadata for the API tokens.")
    benefits: list[Benefit] = Field(description="Benefits found in the session.")
    medical_reports: list[MedicalReport] = Field(description="Benefits eligible for medical reports.")


class SessionRenewResponse(SessionStatusResponse):
    renewal: dict[str, Any] | None = Field(description="Sanitized HTTP renewal diagnostics.")


class SessionCloseResponse(BaseModel):
    session_id: str = Field(description="Opaque identifier of the closed session.")
    status: Literal["closed"] = Field(description="Server-side session was deleted.")


class SessionCredentialsResponse(BaseModel):
    base_url: str = Field(description="Base URL for direct INSS API requests.")
    headers: dict[str, str] = Field(description="INSS API request headers, including credentials.")
    token_validity: TokenValidity = Field(description="Validity metadata for the exported API tokens.")


class ProxyRequest(HostedRequest):
    path: str = Field(max_length=250, description="Catalog path with literal {cpf} and allowed substitutions.")
    query: dict = Field(default_factory=dict, description="Optional query object subject to the catalog rules.")

    @field_validator("path", mode="wrap")
    @classmethod
    def validate_path(cls, value, handler):
        # Measure decoded Python strings as the catalog does.
        if isinstance(value, str) and len(value) <= 250:
            return value
        return handler(value)


class ProxyJsonResponse(BaseModel):
    upstream_status: Literal[200] = Field(description="HTTP status returned by INSS.")
    content_type: Literal["json"] = Field(description="Catalog response format.")
    data: Any = Field(description="Upstream JSON value after token redaction.")


class ProxyUpstreamErrorResponse(BaseModel):
    upstream_status: int = Field(description="Non-success HTTP status returned by INSS.")
    content_type: Literal["json", "pdf"] = Field(description="Catalog response format.")
    error: Literal["upstream_http_error"] = Field(description="Sanitized upstream HTTP error code.")
