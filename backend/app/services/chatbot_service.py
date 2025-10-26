"""Chatbot service using Gemini 2.0 Flash"""
import google.generativeai as genai
from typing import List, Dict, Optional
from loguru import logger
from app.schemas.chatbot import ChatMessage


class ChatbotService:
    """Service for interacting with Gemini 2.0 Flash model"""
    
    def __init__(self, api_key: str):
        """
        Initialize chatbot service with Gemini API.
        
        Args:
            api_key: Google Gemini API key
        """
        genai.configure(api_key=api_key)
        self.model = genai.GenerativeModel('gemini-2.0-flash-exp')
        self.system_prompts = {
            "sql_template": """You are a SQL expert assistant for a lending platform. 
            Generate SQL queries for fraud detection and data analysis using the following database schema.
            
            Database Schema (PostgreSQL):
            
            Table: Customer
            - id (VARCHAR)
            - age (INTEGER)
            - birth_date (TIMESTAMP)
            - loanstatus (VARCHAR)
            - full_name (VARCHAR)
            - gender (VARCHAR)
            - NID (VARCHAR)
            - loan_product_id (VARCHAR)
            - phone (VARCHAR)
            - tin_number (VARCHAR)
            
            Table: CustomerBusiness
            - id (VARCHAR)
            - customer_id (VARCHAR) - Foreign key to Customer.id
            - business_name (VARCHAR)
            - business_registered_date (TIMESTAMP)
            - annual_income (DOUBLE PRECISION)
            - annual_profit (DOUBLE PRECISION)
            - current_capital (DOUBLE PRECISION)
            - initial_capital (DOUBLE PRECISION)
            - license_number (VARCHAR)
            - tin (VARCHAR)
            
            Table: CustomerLoan
            - id (VARCHAR)
            - customer_id (VARCHAR) - Foreign key to Customer.id
            - approved_amount (DOUBLE PRECISION)
            - disbursement_date (TIMESTAMP)
            - duration (VARCHAR)
            - loan_approval_date (TIMESTAMP)
            - maturity_date (TIMESTAMP)
            - monthly_repayment_amount (DOUBLE PRECISION)
            - principal (DOUBLE PRECISION)
            - status (VARCHAR)
            - total_paid_amount (DOUBLE PRECISION)
            - credit_score (DOUBLE PRECISION)
            
            Table: LoanPayment
            - id (VARCHAR)
            - loan_id (VARCHAR) - Foreign key to CustomerLoan.id
            - payment_id (VARCHAR)
            - repayment_date (TIMESTAMP)
            - paid_amount (DOUBLE PRECISION)
            - principal_amount (DOUBLE PRECISION)
            - repayment_status (BOOLEAN)
            
            Table: CustomerAddress
            - id (VARCHAR)
            - customer_id (VARCHAR) - Foreign key to Customer.id
            - city (VARCHAR)
            - region (VARCHAR)
            - subcity_zone (VARCHAR)
            - woreda (VARCHAR)
            
            IMPORTANT: Always use the exact table and column names provided above. 
            Focus on queries for fraud detection in lending, including:
            - Suspicious loan patterns
            - Default risk analysis
            - Repayment behavior analysis
            - Customer verification
            - Business validation
            - Credit risk assessment
            
            Always provide clean, optimized PostgreSQL SQL with comments explaining the logic.""",
            
            "feature_mapping": """You are a data engineering expert helping with feature mapping for fraud detection in lending platforms.
            Generate feature mappings between external data provider APIs and internal lending platform features.
            
            Internal schema fields include:
            - Customer: age, birth_date, loanstatus, full_name, gender, NID, loan_product_id, phone, tin_number
            - CustomerBusiness: annual_income, annual_profit, business_name, license_number, tin, current_capital, initial_capital
            - CustomerLoan: approved_amount, monthly_repayment_amount, principal, status, credit_score
            - LoanPayment: paid_amount, repayment_status, principal_amount
            - CustomerAddress: city, region, subcity_zone, woreda
            
            Consider data types, transformations, validation rules, and risk indicators.
            Format output as JSON with clear field mappings and transformation logic.""",
            
            "rule_json": """You are a fraud detection rules expert for lending platforms. 
            Generate JSON Logic rules for detecting fraudulent loan applications, suspicious repayment patterns, or high-risk customers.
            
            Available data fields for rule conditions:
            - Customer: age, loanstatus, gender, phone, NID
            - CustomerBusiness: annual_income, annual_profit, business_registered_date
            - CustomerLoan: approved_amount, monthly_repayment_amount, principal, status, credit_score, total_paid_amount
            - LoanPayment: repayment_status, paid_amount, principal_amount
            - CustomerAddress: city, region
            
            Rules should follow JSON Logic format with proper conditions, operators (and, or, <, >, ==, etc.), and thresholds.
            Focus on patterns like:
            - Suspicious income-to-loan ratios
            - Default risk indicators
            - Repayment anomalies
            - Business validation issues
            - Geographic risk patterns
            
            Always include explanations for the logic and risk scoring.""",
        }
    
    def get_system_prompt(self, task_type: str) -> str:
        """Get system prompt for task type."""
        return self.system_prompts.get(task_type, "You are a helpful assistant.")
    
    async def generate_response(
        self,
        messages: List[ChatMessage],
        task_type: str,
        context: Optional[str] = None
    ) -> Dict[str, any]:
        """
        Generate chat response using Gemini model.
        
        Args:
            messages: Conversation history
            task_type: Type of task (sql_template, feature_mapping, rule_json)
            context: Additional context for the task
            
        Returns:
            Response with message and metadata
        """
        try:
            # Build prompt
            system_prompt = self.get_system_prompt(task_type)
            
            # Format conversation history
            chat_history = []
            for msg in messages:
                role = "user" if msg.role == "user" else "model"
                chat_history.append({
                    "role": role,
                    "parts": [msg.content]
                })
            
            # Start chat with system prompt and history
            chat = self.model.start_chat(history=[{
                "role": "user",
                "parts": [system_prompt]
            }] + chat_history[:-1] if len(chat_history) > 1 else [{
                "role": "user",
                "parts": [system_prompt]
            }])
            
            # Add context if provided
            user_message = messages[-1].content
            if context:
                user_message = f"Context: {context}\n\nUser request: {user_message}"
            
            # Get response
            response = chat.send_message(user_message)
            
            return {
                "message": response.text,
                "token_usage": {
                    "prompt_tokens": response.usage_metadata.prompt_token_count if hasattr(response, 'usage_metadata') else 0,
                    "completion_tokens": response.usage_metadata.candidates_token_count if hasattr(response, 'usage_metadata') else 0,
                }
            }
            
        except Exception as e:
            logger.error(f"Chatbot error: {str(e)}")
            raise Exception(f"Failed to generate response: {str(e)}")

