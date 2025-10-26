"""ML service for fraud detection model training and evaluation"""
import os
import warnings
import logging
import joblib
import numpy as np
import pandas as pd

from typing import List, Dict, Any, Optional, Tuple
from pathlib import Path
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import RobustScaler
from sklearn.metrics import (
    roc_auc_score, average_precision_score, roc_curve,
    f1_score, classification_report, recall_score, precision_score,
    confusion_matrix
)
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier
from sklearn.svm import SVC
from sklearn.neural_network import MLPClassifier
from imblearn.over_sampling import SMOTE, ADASYN, BorderlineSMOTE
from imblearn.pipeline import Pipeline as ImbPipeline

import lightgbm as lgb
import xgboost as xgb

warnings.filterwarnings("ignore")

logger = logging.getLogger(__name__)

# Set random state for reproducibility
RANDOM_STATE = 42
np.random.seed(RANDOM_STATE)

# Model storage directory
MODEL_DIR = Path("backend/models")
MODEL_DIR.mkdir(parents=True, exist_ok=True)


class ColumnScaler:
    """RobustScaler applied to chosen columns, leaves others untouched."""
    
    def __init__(self, cols: List[str]):
        self.cols = cols
        self.scaler = RobustScaler()
    
    def fit(self, X: pd.DataFrame, y=None):
        self.scaler.fit(X[self.cols])
        return self
    
    def transform(self, X: pd.DataFrame):
        X = X.copy()
        X[self.cols] = self.scaler.transform(X[self.cols])
        return X
    
    def fit_transform(self, X: pd.DataFrame, y=None):
        return self.fit(X, y).transform(X)


class MLService:
    """Service for machine learning operations"""
    
    def __init__(self):
        self.models_dir = MODEL_DIR
        self.data_path = None
        self.df = None
        self.X_train = None
        self.X_test = None
        self.y_train = None
        self.y_test = None
        self.preprocessor = None
    
    def load_data(self, data_path: str) -> Dict[str, Any]:
        """Load and prepare training data"""
        try:
            if not os.path.exists(data_path):
                raise FileNotFoundError(f"Data file not found: {data_path}")
            
            self.data_path = data_path
            self.df = pd.read_csv(data_path)
            
            # Prepare features
            if "Class" not in self.df.columns:
                raise ValueError("Dataset must contain 'Class' column")
            
            X = self.df.drop(columns=["Class"])
            y = self.df["Class"]
            
            # Train/test split
            self.X_train, self.X_test, self.y_train, self.y_test = train_test_split(
                X, y, test_size=0.2, random_state=RANDOM_STATE, stratify=y
            )
            
            # Setup preprocessor
            scale_cols = ["Time", "Amount"] if "Time" in X.columns else ["Amount"]
            self.preprocessor = ColumnScaler(scale_cols)
            
            return {
                "total_samples": len(self.df),
                "fraud_ratio": float(self.df["Class"].mean()),
                "train_samples": len(self.X_train),
                "test_samples": len(self.X_test),
                "features": list(X.columns)
            }
        except Exception as e:
            logger.error(f"Error loading data: {str(e)}")
            raise
    
    def create_model(self, model_name: str):
        """Create a model instance by name"""
        if model_name == "LightGBM":
            params = dict(
                objective="binary",
                metric="auc",
                boosting_type="gbdt",
                num_leaves=64,
                learning_rate=0.05,
                feature_fraction=0.9,
                bagging_fraction=0.8,
                bagging_freq=5,
                verbose=-1,
                random_state=RANDOM_STATE,
                class_weight="balanced",
                scale_pos_weight=(self.y_train==0).sum()/(self.y_train==1).sum()
            )
            return lgb.LGBMClassifier(**params)
        
        elif model_name == "XGBoost":
            params = dict(
                objective="binary:logistic",
                eval_metric="auc",
                max_depth=6,
                learning_rate=0.05,
                subsample=0.8,
                colsample_bytree=0.9,
                random_state=RANDOM_STATE,
                scale_pos_weight=(self.y_train==0).sum()/(self.y_train==1).sum(),
                use_label_encoder=False,
                verbosity=0
            )
            return xgb.XGBClassifier(**params)
        
        elif model_name == "RandomForest":
            return RandomForestClassifier(
                n_estimators=100,
                max_depth=10,
                min_samples_split=2,
                min_samples_leaf=1,
                class_weight="balanced",
                random_state=RANDOM_STATE,
                n_jobs=-1
            )
        
        elif model_name == "LogisticRegression":
            return LogisticRegression(
                C=0.1,
                class_weight="balanced",
                random_state=RANDOM_STATE,
                max_iter=1000,
                solver="liblinear"
            )
        
        elif model_name == "NeuralNetwork":
            return MLPClassifier(
                hidden_layer_sizes=(100, 50),
                activation="relu",
                solver="adam",
                alpha=0.01,
                batch_size=256,
                early_stopping=True,
                validation_fraction=0.1,
                n_iter_no_change=10,
                random_state=RANDOM_STATE,
                max_iter=200
            )
        
        else:
            raise ValueError(f"Unknown model: {model_name}")
    
    def train_and_evaluate(
        self,
        model_name: str,
        imbalance_method: str = "smote"
    ) -> Dict[str, Any]:
        """Train and evaluate a model"""
        try:
            if self.X_train is None or self.y_train is None:
                raise ValueError("Data not loaded. Call load_data first.")
            
            model = self.create_model(model_name)
            
            # Create pipeline based on imbalance method
            if imbalance_method == "smote":
                pipe = ImbPipeline(steps=[
                    ("scale", self.preprocessor),
                    ("smote", SMOTE(random_state=RANDOM_STATE, k_neighbors=5)),
                    ("clf", model)
                ])
            elif imbalance_method == "adasyn":
                pipe = ImbPipeline(steps=[
                    ("scale", self.preprocessor),
                    ("adasyn", ADASYN(random_state=RANDOM_STATE, n_neighbors=5)),
                    ("clf", model)
                ])
            elif imbalance_method == "borderline":
                pipe = ImbPipeline(steps=[
                    ("scale", self.preprocessor),
                    ("borderline", BorderlineSMOTE(random_state=RANDOM_STATE, k_neighbors=5)),
                    ("clf", model)
                ])
            else:  # none
                from sklearn.pipeline import Pipeline
                pipe = Pipeline(steps=[
                    ("scale", self.preprocessor),
                    ("clf", model)
                ])
            
            # Train the model
            pipe.fit(self.X_train, self.y_train)
            
            # Make predictions
            y_pred_prob = pipe.predict_proba(self.X_test)[:, 1]
            y_pred = pipe.predict(self.X_test)
            
            # Calculate metrics
            metrics = {
                "model_name": model_name,
                "imbalance_method": imbalance_method,
                "roc_auc": float(roc_auc_score(self.y_test, y_pred_prob)),
                "pr_auc": float(average_precision_score(self.y_test, y_pred_prob)),
                "recall": float(recall_score(self.y_test, y_pred)),
                "precision": float(precision_score(self.y_test, y_pred)),
                "f1": float(f1_score(self.y_test, y_pred)),
                "confusion_matrix": confusion_matrix(self.y_test, y_pred).tolist()
            }
            
            # Calculate recall at 5% FPR
            fpr, tpr, thr = roc_curve(self.y_test, y_pred_prob)
            try:
                indices = np.where(fpr <= 0.05)[0]
                if len(indices) > 0:
                    cut_idx = indices[-1]
                    rec_at_5fpr = tpr[cut_idx]
                else:
                    rec_at_5fpr = 0.0
            except:
                rec_at_5fpr = 0.0
            
            metrics["recall_at_5fpr"] = float(rec_at_5fpr)
            
            # Save the model
            model_path = self.models_dir / f"{model_name}_{imbalance_method}.joblib"
            joblib.dump(pipe, model_path)
            logger.info(f"Model saved to {model_path}")
            
            return metrics
            
        except Exception as e:
            logger.error(f"Error training {model_name}: {str(e)}")
            raise
    
    def predict(self, transaction: Dict[str, float], model_name: str = "LightGBM", 
                imbalance_method: str = "smote") -> Dict[str, Any]:
        """Predict fraud probability for a transaction"""
        try:
            # Convert transaction to DataFrame
            if isinstance(transaction, dict):
                df = pd.DataFrame([transaction])
            elif isinstance(transaction, list):
                df = pd.DataFrame(transaction)
            else:
                df = transaction
            
            # Load model
            model_path = self.models_dir / f"{model_name}_{imbalance_method}.joblib"
            
            if not model_path.exists():
                raise FileNotFoundError(f"Model not found: {model_path}")
            
            model = joblib.load(model_path)
            
            # Predict
            fraud_probability = float(model.predict_proba(df)[0, 1])
            
            return {
                "fraud_probability": fraud_probability,
                "prediction": "fraud" if fraud_probability >= 0.5 else "legitimate",
                "model_used": model_name,
                "threshold": 0.5
            }
            
        except Exception as e:
            logger.error(f"Error predicting: {str(e)}")
            raise
    
    def get_available_models(self) -> List[Dict[str, Any]]:
        """Get list of available trained models"""
        models = []
        model_names = ["LightGBM", "XGBoost", "RandomForest", "LogisticRegression", "NeuralNetwork"]
        imbalance_methods = ["smote", "adasyn", "borderline", "none"]
        
        for model_name in model_names:
            methods = []
            for method in imbalance_methods:
                model_path = self.models_dir / f"{model_name}_{method}.joblib"
                methods.append(method)
            
            models.append({
                "name": model_name,
                "imbalance_methods": methods,
                "is_trained": False,  # Simplified - check actual files
                "file_path": None
            })
        
        return models


# Singleton instance
ml_service = MLService()
