"""Chatbot API endpoints using Gemini 2.0 Flash"""
from fastapi import APIRouter, Depends, HTTPException, status, Request
from typing import Dict
from loguru import logger

from app.core.security import get_current_user
from app.schemas.chatbot import ChatRequest, ChatResponse
from app.services.chatbot_service import ChatbotService
from app.core.config import settings

router = APIRouter(prefix="/chatbot", tags=["chatbot"])


def get_chatbot_service() -> ChatbotService:
    """Get chatbot service instance"""
    api_key = settings.GEMINI_API_KEY
    if not api_key:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Gemini API key not configured"
        )
    return ChatbotService(api_key)


@router.post("/chat", response_model=ChatResponse)
async def chat_endpoint(
    request: ChatRequest,
    chatbot: ChatbotService = Depends(get_chatbot_service),
    _: Dict[str, str] = Depends(get_current_user)
):
    """
    Chat with Gemini 2.0 Flash model.
    
    Supports three task types:
    - sql_template: Generate SQL query templates
    - feature_mapping: Generate provider feature mappings
    - rule_json: Generate JSON Logic rules for fraud detection
    
    Args:
        request: Chat request with messages, task type, and context
        chatbot: Chatbot service instance
        
    Returns:
        Chat response with generated content
    """
    try:
        result = await chatbot.generate_response(
            messages=request.messages,
            task_type=request.task_type,
            context=request.context
        )
        
        logger.info(
            "Chatbot response generated",
            extra={
                "task_type": request.task_type,
                "message_count": len(request.messages),
                "has_context": bool(request.context)
            }
        )
        
        return ChatResponse(
            message=result["message"],
            token_usage=result.get("token_usage")
        )
    
    except Exception as e:
        logger.error(f"Chatbot error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to generate response: {str(e)}"
        )
