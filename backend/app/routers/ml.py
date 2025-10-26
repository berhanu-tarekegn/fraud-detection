"""ML API endpoints for fraud detection models"""
import os
import logging
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File, Header
from fastapi.responses import JSONResponse

from app.core.security import verify_api_key
from app.schemas.ml import (
    ModelComparisonRequest,
    ModelComparisonResponse,
    ModelMetrics,
    PredictionRequest,
    PredictionResponse,
    AvailableModelsResponse,
    ModelInfo,
    TrainingStatus,
)
from app.services.ml_service import ml_service

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/ml", tags=["machine-learning"])


async def verify_auth_or_gateway(
    x_api_key: Optional[str] = Header(None),
    x_user_id: Optional[str] = Header(None)
) -> str:
    """Verify API key OR allow requests from API Gateway (with X-User-ID)"""
    # If coming through API Gateway, allow if X-User-ID header exists
    if x_user_id:
        logger.info(f"Request from API Gateway, user: {x_user_id}")
        return "gateway"
    
    # Otherwise, require API key
    if not x_api_key:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required"
        )
    
    try:
        # Verify API key
        from app.core.config import settings
        if x_api_key == settings.API_KEY:
            return x_api_key
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Invalid API key"
        )
    except Exception as e:
        logger.error(f"Auth verification error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Authentication failed"
        )


@router.post("/upload-data", response_model=dict)
async def upload_training_data(
    file: UploadFile = File(...),
    _: str = Depends(verify_auth_or_gateway)
):
    """Upload CSV data file for training"""
    try:
        # Create uploads directory
        upload_dir = "backend/data"
        os.makedirs(upload_dir, exist_ok=True)
        
        # Save uploaded file
        file_path = os.path.join(upload_dir, file.filename)
        with open(file_path, "wb") as f:
            content = await file.read()
            f.write(content)
        
        # Load data into service
        data_info = ml_service.load_data(file_path)
        
        return {
            "message": "Data uploaded successfully",
            "file_path": file_path,
            "data_info": data_info
        }
        
    except Exception as e:
        logger.error(f"Error uploading data: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Error uploading data: {str(e)}"
        )


@router.post("/train-model", response_model=ModelMetrics)
async def train_model(
    model_name: str,
    imbalance_method: str = "smote",
    _: str = Depends(verify_auth_or_gateway)
):
    """Train a single model with specified parameters"""
    try:
        if ml_service.X_train is None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No data loaded. Please upload data first."
            )
        
        metrics = ml_service.train_and_evaluate(model_name, imbalance_method)
        return ModelMetrics(**metrics)
        
    except Exception as e:
        logger.error(f"Error training model: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error training model: {str(e)}"
        )


@router.post("/compare-models", response_model=ModelComparisonResponse)
async def compare_models(
    request: ModelComparisonRequest,
    _: str = Depends(verify_auth_or_gateway)
):
    """Train and compare multiple models with different imbalance handling methods"""
    try:
        if ml_service.X_train is None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No data loaded. Please upload data first."
            )
        
        results = []
        
        for model_name in request.models:
            for method in request.imbalance_methods:
                try:
                    metrics = ml_service.train_and_evaluate(model_name, method)
                    results.append(ModelMetrics(**metrics))
                except Exception as e:
                    logger.warning(f"Error training {model_name} with {method}: {str(e)}")
                    continue
        
        if not results:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="No models were successfully trained."
            )
        
        # Find best models for each metric
        best_models = {}
        for metric_name in ["roc_auc", "pr_auc", "recall_at_5fpr", "f1"]:
            best_result = max(results, key=lambda x: getattr(x, metric_name))
            best_models[metric_name] = {
                "model": best_result.model_name,
                "method": best_result.imbalance_method,
                "value": getattr(best_result, metric_name)
            }
        
        # Create summary pivot table data
        summary = {}
        for result in results:
            key = f"{result.model_name}_{result.imbalance_method}"
            summary[key] = {
                "roc_auc": result.roc_auc,
                "pr_auc": result.pr_auc,
                "recall_at_5fpr": result.recall_at_5fpr,
                "f1": result.f1
            }
        
        return ModelComparisonResponse(
            results=results,
            best_models=best_models,
            summary=summary,
            message=f"Successfully trained and compared {len(results)} model configurations"
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error comparing models: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error comparing models: {str(e)}"
        )


@router.post("/predict", response_model=PredictionResponse)
async def predict_fraud(
    request: PredictionRequest,
    _: str = Depends(verify_auth_or_gateway)
):
    """Predict fraud probability for a transaction"""
    try:
        result = ml_service.predict(
            request.transaction,
            request.model_name,
            request.imbalance_method
        )
        
        return PredictionResponse(
            fraud_probability=result["fraud_probability"],
            prediction=result["prediction"],
            model_used=result["model_used"],
            threshold=result["threshold"]
        )
        
    except FileNotFoundError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Model not found. Please train the model first."
        )
    except Exception as e:
        logger.error(f"Error making prediction: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error making prediction: {str(e)}"
        )


@router.get("/models", response_model=AvailableModelsResponse)
async def get_available_models(
    _: str = Depends(verify_auth_or_gateway)
):
    """Get list of available trained models"""
    try:
        models = ml_service.get_available_models()
        
        # Check which models are actually trained
        for model in models:
            trained_methods = []
            for method in model["imbalance_methods"]:
                model_path = ml_service.models_dir / f"{model['name']}_{method}.joblib"
                if model_path.exists():
                    trained_methods.append(method)
            
            model["imbalance_methods"] = trained_methods
            model["is_trained"] = len(trained_methods) > 0
        
        total_trained = sum(1 for m in models if m["is_trained"])
        
        return AvailableModelsResponse(
            models=[ModelInfo(**m) for m in models],
            total_trained=total_trained
        )
        
    except Exception as e:
        logger.error(f"Error getting available models: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error getting available models: {str(e)}"
        )


@router.get("/health")
async def ml_health(
    _: str = Depends(verify_auth_or_gateway)
):
    """Check ML service health"""
    try:
        has_data = ml_service.X_train is not None
        available_models = len(list(ml_service.models_dir.glob("*.joblib")))
        
        return {
            "status": "healthy",
            "data_loaded": has_data,
            "trained_models": available_models,
            "data_samples": len(ml_service.X_train) if has_data else 0,
            "models_directory": str(ml_service.models_dir)
        }
        
    except Exception as e:
        return {
            "status": "unhealthy",
            "error": str(e)
        }
