"""Mock Orchestrator Service for Testing"""
from fastapi import FastAPI
import uvicorn
from datetime import datetime
import random
import string

app = FastAPI()


@app.get("/health")
async def health():
    return {"status": "healthy"}


@app.post("/api/decisions")
async def create_decision(request: dict):
    decision_id = "".join(random.choices(string.ascii_lowercase + string.digits, k=16))
    risk_score = random.uniform(0.0, 1.0)
    decision = "approved" if risk_score < 0.5 else "declined"
    
    return {
        "transaction_id": request.get("transaction_id"),
        "decision": decision,
        "risk_score": risk_score,
        "decision_id": f"dec_{decision_id}",
        "timestamp": datetime.utcnow().isoformat() + "Z",
        "reasons": ["rule_engine_check", "ml_model_prediction"],
        "metadata": {"processed_by": "mock_orchestrator"}
    }


if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8001)
