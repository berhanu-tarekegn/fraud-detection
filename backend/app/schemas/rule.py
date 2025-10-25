"""Rule schemas"""
from typing import Any, Dict, List, Literal, Optional
from uuid import UUID
from datetime import datetime
from pydantic import BaseModel, Field, field_validator


# DSL Schema Components
class ColumnDef(BaseModel):
    """Column definition in rule schema"""
    name: str
    type: Literal["string", "int", "float", "bool", "datetime"]
    source: str  # e.g., "context.customer_id" or "apps.age_years"
    required: bool = False


class RuleSchema(BaseModel):
    """Rule data schema definition"""
    primary_key: List[str]
    columns: List[ColumnDef]


class Pattern(BaseModel):
    """Pattern definition in rule library"""
    id: str
    kind: Literal["atomic", "combination", "feature"]
    expr: Dict[str, Any]  # JsonLogic expression
    severity: int = Field(ge=0, le=100)
    reason: str


class Patterns(BaseModel):
    """Patterns section of DSL"""
    library: List[Pattern]
    formula: Dict[str, Any]  # JsonLogic formula referencing pattern IDs


class ExternalFeature(BaseModel):
    """External feature provider call"""
    provider: str
    cache_ttl_sec: int = 900
    payload: Dict[str, str]  # Template with {field} placeholders


class External(BaseModel):
    """External enrichment configuration"""
    features: List[ExternalFeature] = []


class Thresholds(BaseModel):
    """Scoring thresholds"""
    allow: int = 0
    step_up: int = 60
    hold: int = 75
    block: int = 85
    
    @field_validator('step_up', 'hold', 'block')
    @classmethod
    def validate_monotonic(cls, v, info):
        """Ensure thresholds are monotonic"""
        if info.field_name == 'step_up' and 'allow' in info.data:
            if v < info.data['allow']:
                raise ValueError("step_up must be >= allow")
        elif info.field_name == 'hold' and 'step_up' in info.data:
            if v < info.data['step_up']:
                raise ValueError("hold must be >= step_up")
        elif info.field_name == 'block' and 'hold' in info.data:
            if v < info.data['hold']:
                raise ValueError("block must be >= hold")
        return v


class Scoring(BaseModel):
    """Scoring configuration"""
    mode: Literal["max", "weighted_sum"] = "max"
    weights: Dict[str, float] = {}
    thresholds: Thresholds


class TableConfig(BaseModel):
    """Per-rule table configuration"""
    include: List[str]


class RuleDSL(BaseModel):
    """Complete Rule DSL"""
    schema: RuleSchema
    patterns: Patterns
    external: External = External()
    scoring: Scoring
    table: TableConfig


# API Request/Response Schemas
class RuleCreate(BaseModel):
    """Create rule request"""
    name: str
    owner: str
    tenant_scope: List[str] = ["*"]
    dsl: RuleDSL


class RuleCreateResponse(BaseModel):
    """Create rule response"""
    rule_id: UUID
    version: int


class RulePublishResponse(BaseModel):
    """Publish rule response"""
    rule_id: UUID
    version: int
    table_created: bool


class RuleGet(BaseModel):
    """Get rule response"""
    rule_id: UUID
    name: str
    owner: str
    tenant_scope: List[str]
    status: str
    version: int
    dsl: RuleDSL
    jsonlogic: Dict[str, Any] | None = None
    created_at: datetime
    updated_at: datetime


class EvaluateRequest(BaseModel):
    """Evaluate rule request"""
    context: Dict[str, Any]
    features: Dict[str, Any] = {}
    persist: bool = False


class EvaluateResponse(BaseModel):
    """Evaluate rule response"""
    match: bool
    score: int
    decision: Literal["allow", "step_up", "hold", "block"]
    reasons: List[str]
    evidence: Dict[str, Any]
    meta: Dict[str, Any] = {}


class RuleUpdate(BaseModel):
    """Update rule request"""
    name: Optional[str] = None
    owner: Optional[str] = None
    tenant_scope: Optional[List[str]] = None
    dsl: Optional[RuleDSL] = None


class RuleListResponse(BaseModel):
    """Rule list item response"""
    rule_id: UUID
    name: str
    owner: str
    status: str
    version: int
    created_at: datetime
    updated_at: datetime


class BulkDeleteRequest(BaseModel):
    """Bulk delete request"""
    names: List[str]  # Can be IDs or names


class BulkDeleteResponse(BaseModel):
    """Bulk delete response"""
    deleted_count: int
    errors: List[str] = []


class RulePauseResponse(BaseModel):
    """Rule pause/resume response"""
    rule_id: UUID
    status: str

