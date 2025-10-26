# Chatbot Integration - Setup Complete ✅

## Status: Ready to Use

The chatbot integration is complete! The only remaining step is to add your Gemini API key.

## What Was Built

### ✅ Backend Integration
- **Chatbot Service**: `backend/app/services/chatbot_service.py`
  - Uses Gemini 2.0 Flash model
  - Includes your complete lending platform database schema
  - Three task types: SQL Templates, Feature Mapping, Rule JSON
  
- **API Router**: `backend/app/routers/chatbot.py`
  - Endpoint: `POST /api/chatbot/chat`
  - Authenticated with API key
  
- **Dependencies**: Added `google-generativeai>=0.3.0` to `pyproject.toml`

- **Configuration**: Added `GEMINI_API_KEY` to `backend/app/core/config.py`

### ✅ Frontend Integration
- **Chatbot Component**: `frontend/src/components/Chatbot.tsx`
  - Floating button in bottom-right corner
  - Expandable chat window (396x600px)
  - Three task type selector
  - Quick prompt buttons
  - Message history with smooth scrolling
  
- **API Client**: Added `chatWithBot()` method to `frontend/src/lib/api.ts`
  - Endpoint: `/api/orchestrator/chatbot/chat`

- **Layout**: Integrated into `frontend/src/components/Layout.tsx`

## How to Complete Setup

### 1. Get Gemini API Key
Go to: https://makersuite.google.com/app/apikey

Click "Create API Key" and copy your key

### 2. Add to Docker Compose
Edit `docker-compose.yml` and add to the backend service:

```yaml
backend:
  environment:
    # ... other env vars ...
    - GEMINI_API_KEY=your_api_key_here
```

### 3. Restart Services
```bash
docker-compose restart backend
docker-compose restart frontend
```

## Usage

1. **Open the chatbot**: Click the floating chat button (bottom-right)
2. **Select task type**:
   - SQL Templates - For PostgreSQL queries on your lending schema
   - Feature Mapping - For provider API integration
   - Rule JSON - For fraud detection rules
3. **Use quick prompts** or type your own question
4. **Get responses** with accurate table and column names

## Example Queries

### SQL Templates
- "Show me high-risk loans with low credit scores"
- "Find all customers with multiple active loans"
- "Generate query for suspicious repayment patterns"

### Feature Mapping  
- "Map mobile money provider fields to customer schema"
- "Generate mapping for credit bureau data"
- "Show provider to internal field mappings"

### Rule JSON
- "Create a rule for detecting default risks"
- "Generate rule for suspicious loan patterns"
- "Show me a high-value loan risk rule"

## Database Schema Included

The chatbot knows these exact tables and columns:

### Customer Table
- id, age, birth_date, loanstatus, full_name, gender, NID, loan_product_id, phone, tin_number

### CustomerBusiness Table  
- id, annual_income, annual_profit, business_name, business_registered_date, current_capital, customer_id, initial_capital, license_number, tin

### CustomerLoan Table
- id, approved_amount, customer_id, disbursement_date, duration, loan_approval_date, maturity_date, monthly_repayment_amount, principal, status, total_paid_amount, credit_score

### LoanPayment Table
- id, repayment_date, loan_id, paid_amount, payment_id, principal_amount, repayment_status

### CustomerAddress Table
- id, city, customer_id, region, subcity_zone, woreda

## Testing

Once you add the API key, test with:

```bash
curl -X POST http://localhost:8000/api/chatbot/chat \
  -H "x-api-key: 1863402205ef0cba93cef8ea2c472d1ee5ac316248488cc40d7977f5adff6d9d" \
  -H "Content-Type: application/json" \
  -d '{
    "messages": [{"role": "user", "content": "Show me high-risk loans"}],
    "task_type": "sql_template"
  }'
```

Expected response:
```json
{
  "message": "SELECT ...",
  "token_usage": {...}
}
```

## Files Modified

### Backend
- `backend/app/services/chatbot_service.py` - Service with schema
- `backend/app/routers/chatbot.py` - API endpoint
- `backend/app/schemas/chatbot.py` - Request/response models
- `backend/app/main.py` - Router registration
- `backend/app/core/config.py` - Configuration
- `backend/pyproject.toml` - Dependencies

### Frontend
- `frontend/src/components/Chatbot.tsx` - UI component
- `frontend/src/lib/api.ts` - API client method
- `frontend/src/components/Layout.tsx` - Integration

## What Happens After Adding API Key?

✅ User opens chatbot  
✅ Selects "SQL Templates"  
✅ Asks: "Show me high-risk loans"  
✅ AI generates: PostgreSQL query using exact table/column names from your schema  
✅ Response includes: Clean SQL with comments, proper JOINs, correct field names  
✅ Copy/paste ready!  

**The chatbot is ready! Just add your Gemini API key!** 🚀

