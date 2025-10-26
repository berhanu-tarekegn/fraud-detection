"""Chatbot API schemas"""
from pydantic import BaseModel, Field
from typing import Optional, List, Literal


class ChatMessage(BaseModel):
    """Individual chat message"""
    role: Literal["user", "assistant"] = Field(..., description="Message role")
    content: str = Field(..., description="Message content")


class ChatRequest(BaseModel):
    """Chat completion request"""
    messages: List[ChatMessage] = Field(..., description="Conversation history")
    task_type: Literal["sql_template", "feature_mapping", "rule_json"] = Field(
        ..., 
        description="Type of task: sql_template for SQL queries, feature_mapping for provider features, rule_json for fraud rules"
    )
    context: Optional[str] = Field(None, description="Additional context for the task")


class ChatResponse(BaseModel):
    """Chat completion response"""
    message: str = Field(..., description="Assistant's response")
    token_usage: Optional[dict] = Field(None, description="Token usage information")
