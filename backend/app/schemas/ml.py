"""ML schemas for fraud detection models"""
from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field


class ModelMetrics(BaseModel):
    """Model evaluation metrics"""
    model_name: str
    imbalance_method: str
    roc_auc: float = Field(..., ge=0, le=1)
    pr_auc: float = Field(..., ge=0, le=1)
    recall: float = Field(..., ge=0, le=1)
    precision: float = Field(..., ge=0, le=1)
    f1: float = Field(..., ge=0, le=1)
    recall_at_5fpr: float = Field(..., ge=0, le=1)
    confusion_matrix: Optional[List[List[int]]] = None


class ModelComparisonRequest(BaseModel):
    """Request to compare multiple models"""
    imbalance_methods: List[str] = ["smote", "adasyn", "borderline", "none"]
    models: List[str] = ["LightGBM", "XGBoost", "RandomForest", "LogisticRegression", "NeuralNetwork"]
    test_size: float = Field(0.2, ge=0.1, le=0.5)


class ModelComparisonResponse(BaseModel):
    """Response with model comparison results"""
    results: List[ModelMetrics]
    best_models: Dict[str, Dict[str, Any]]
    summary: Dict[str, Any]
    message: str


class TrainingStatus(BaseModel):
    """Training status response"""
    status: str  # "running", "completed", "failed"
    progress: Optional[float] = None
    message: Optional[str] = None
    current_model: Optional[str] = None
    current_method: Optional[str] = None


class PredictionRequest(BaseModel):
    """Request for fraud prediction"""
    transaction: Dict[str, float]  # Time, V1-V28, Amount
    model_name: str = "LightGBM"
    imbalance_method: str = "smote"


class PredictionResponse(BaseModel):
    """Response with fraud prediction"""
    fraud_probability: float = Field(..., ge=0, le=1)
    prediction: str  # "fraud" or "legitimate"
    model_used: str
    threshold: float = 0.5


class ModelInfo(BaseModel):
    """Information about available models"""
    name: str
    imbalance_methods: List[str]
    is_trained: bool = False
    file_path: Optional[str] = None


class AvailableModelsResponse(BaseModel):
    """Response with available models information"""
    models: List[ModelInfo]
    total_trained: int
