# Chatbot Integration with Gemini 2.0 Flash

## Overview
Successfully integrated a floating AI chatbot into the Fraud Intelligence Engine using Google's Gemini 2.0 Flash model. The chatbot provides intelligent assistance for SQL queries, feature mapping, and fraud detection rules generation.

## Features

### 1. **Three Task Types**
- **SQL Templates**: Generate PostgreSQL queries for fraud detection in lending platforms
- **Feature Mapping**: Map external provider APIs to internal schema fields
- **Rule JSON**: Generate JSON Logic rules for fraud detection

### 2. **Database-Aware SQL Generation**
The chatbot now includes your complete lending platform database schema:
- **Customer**: Basic customer information and loan status
- **CustomerBusiness**: Business details and financial metrics
- **CustomerLoan**: Loan details and credit scoring
- **LoanPayment**: Payment history and repayment status
- **CustomerAddress**: Geographic information

### 3. **Floating UI**
- Bottom-right corner floating button
- Expandable chat window (396x600px)
- Task type selector
- Quick prompts for common queries
- Message history with smooth scrolling

## Backend Implementation

### Files Created/Modified

#### 1. Backend Service (`backend/app/services/chatbot_service.py`)
```python
class ChatbotService:
    def __init__(self, api_key: str):
        genai.configure(api_key=api_key)
        self.model = genai.GenerativeModel('gemini-2.0-flash-exp')
```

Features:
- System prompts for each task type
- Includes complete database schema
- Message history support
- Context injection

#### 2. API Router (`backend/app/routers/chatbot.py`)
```python
@router.post("/chat", response_model=ChatResponse)
async def chat_endpoint(request: ChatRequest, chatbot: ChatbotService)
```

Endpoint: `POST /api/chatbot/chat`

#### 3. Schemas (`backend/app/schemas/chatbot.py`)
- `ChatMessage`: Individual message structure
- `ChatRequest`: Request with messages and task type
- `ChatResponse`: Response with generated content

#### 4. Dependencies (`backend/pyproject.toml`)
Added: `google-generativeai>=0.3.0`

### Configuration (`backend/app/core/config.py`)
```python
GEMINI_API_KEY: Optional[str] = os.getenv("GEMINI_API_KEY")
```

Set via environment variable: `GEMINI_API_KEY=your_api_key`

## Frontend Implementation

### Files Created/Modified

#### 1. Chatbot Component (`frontend/src/components/Chatbot.tsx`)
Features:
- Floating button that expands to chat window
- Three task type selector (SQL/Feature Mapping/Rule JSON)
- Quick prompt buttons for common queries
- Message history display with user/assistant distinction
- Loading states during AI generation
- Auto-scrolling to latest message

#### 2. API Client (`frontend/src/lib/api.ts`)
```typescript
export const chatWithBot = async (data: {
  messages: Array<{ role: 'user' | 'assistant'; content: string }>;
  task_type: 'sql_template' | 'feature_mapping' | 'rule_json';
  context?: string;
})
```

#### 3. Layout Integration (`frontend/src/components/Layout.tsx`)
```tsx
import Chatbot from '@/components/Chatbot';

// In render:
<Chatbot />
```

## Database Schema Integration

The chatbot now has knowledge of your complete lending platform schema:

### Example: SQL Generation
User: "Show me high-risk loans with low credit scores"

Chatbot generates:
```sql
-- Find high-risk loans with suspicious patterns
SELECT 
    cl.id,
    c.full_name,
    c.NID,
    cb.annual_income,
    cl.approved_amount,
    cl.credit_score,
    cl.status,
    cl.total_paid_amount,
    cl.monthly_repayment_amount
FROM CustomerLoan cl
JOIN Customer c ON cl.customer_id = c.id
LEFT JOIN CustomerBusiness cb ON c.id = cb.customer_id
WHERE 
    cl.credit_score < 500  -- Low credit score
    AND cl.status IN ('active', 'pending')
    AND (
        cl.approved_amount > cb.annual_income * 0.5  -- Loan exceeds 50% of annual income
        OR cl.total_paid_amount < cl.approved_amount * 0.1  -- Less than 10% paid
    )
ORDER BY cl.credit_score ASC, cl.approved_amount DESC;
```

### Example: Rule JSON Generation
User: "Create a rule for suspicious loan patterns"

Chatbot generates:
```json
{
  "and": [
    { "<": [{ "var": "credit_score" }, 500] },
    { ">": [{ "var": "approved_amount" }, 100000] },
    { "in": [{ "var": "loanstatus" }, ["pending", "active"]] }
  ],
  "explanation": "Flags loans where credit score is below 500 AND approved amount exceeds 100,000 AND loan is pending or active"
}
```

### Example: Feature Mapping
User: "Map external credit bureau data to customer fields"

Chatbot generates:
```json
{
  "field_mappings": {
    "externalId": "Customer.NID",
    "fullName": "Customer.full_name",
    "creditScore": "CustomerLoan.credit_score",
    "monthlyIncome": "CustomerBusiness.annual_income / 12",
    "businessRegistration": "CustomerBusiness.business_registered_date"
  },
  "transformations": {
    "income_transformation": "Divide annual_income by 12 to get monthly",
    "validation": "Ensure credit_score is between 300 and 850"
  }
}
```

## Usage

### 1. Open Chatbot
Click the floating chat button in the bottom-right corner

### 2. Select Task Type
Choose from:
- **SQL Templates**: For database queries
- **Feature Mapping**: For data provider integration
- **Rule JSON**: For fraud detection rules

### 3. Use Quick Prompts
Or type your own question, e.g.:
- "Find all customers with multiple active loans"
- "Generate a rule for detecting default risks"
- "Map mobile money provider fields to our schema"

### 4. Review Response
The AI generates context-aware, schema-accurate responses

## Environment Setup

Add to `.env` or docker-compose:
```bash
GEMINI_API_KEY=your_gemini_api_key_here
```

Get your API key from: https://makersuite.google.com/app/apikey

## Testing

Test the chatbot endpoint:
```bash
curl -X POST http://localhost:8000/api/chatbot/chat \
  -H "x-api-key: 1863402205ef0cba93cef8ea2c472d1ee5ac316248488cc40d7977f5adff6d9d" \
  -H "Content-Type: application/json" \
  -d '{
    "messages": [{"role": "user", "content": "Show me high-risk loans"}],
    "task_type": "sql_template"
  }'
```

## Integration Status

✅ Backend service created  
✅ API router registered  
✅ Frontend component created  
✅ UI integrated into layout  
✅ Database schema embedded in prompts  
✅ Gemini 2.0 Flash configured  

**Ready to use!** 🎉

The chatbot is now available on the frontend and will generate database-accurate SQL queries, feature mappings, and fraud detection rules specific to your lending platform.

