"""ML model training pipeline."""
import time
from pathlib import Path
from typing import Any, Optional

import joblib
import numpy as np
import pandas as pd
from sklearn.calibration import CalibratedClassifierCV
from sklearn.compose import ColumnTransformer
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from app.core.config import settings
from app.core.logging import get_logger
from app.schemas.prediction import TrainingMetrics, TrainingResponse

logger = get_logger(__name__)


class ModelTrainer:
    """Train ML models for SLA breach and escalation prediction."""

    CATEGORICAL_FEATURES = ["category", "customer_tier"]
    NUMERIC_FEATURES = [
        "time_open_minutes",
        "ticket_count_30d",
        "last_breach_flag",
        "avg_resolution_time_minutes",
    ]
    TEXT_FEATURE = "text"

    def __init__(self, model_path: Optional[Path] = None):
        """Initialize the trainer.

        Args:
            model_path: Path to save models (defaults to settings.models_dir).
        """
        self.model_path = model_path or settings.models_dir
        self.model_path.mkdir(parents=True, exist_ok=True)

    def _create_preprocessor(self) -> ColumnTransformer:
        """Create the feature preprocessing pipeline.

        Returns:
            ColumnTransformer for preprocessing features.
        """
        return ColumnTransformer(
            transformers=[
                (
                    "text",
                    TfidfVectorizer(
                        max_features=500,
                        ngram_range=(1, 2),
                        stop_words="english",
                        min_df=2,
                    ),
                    self.TEXT_FEATURE,
                ),
                (
                    "cat",
                    OneHotEncoder(handle_unknown="ignore", sparse_output=False),
                    self.CATEGORICAL_FEATURES,
                ),
                ("num", StandardScaler(), self.NUMERIC_FEATURES),
            ],
            remainder="drop",
        )

    def _create_pipeline(self) -> Pipeline:
        """Create the full ML pipeline.

        Returns:
            sklearn Pipeline with preprocessing and model.
        """
        return Pipeline(
            [
                ("preprocessor", self._create_preprocessor()),
                (
                    "classifier",
                    LogisticRegression(
                        class_weight="balanced",
                        max_iter=1000,
                        random_state=42,
                        solver="lbfgs",
                    ),
                ),
            ]
        )

    def _calibrate_model(
        self, pipeline: Pipeline, X: pd.DataFrame, y: pd.Series
    ) -> CalibratedClassifierCV:
        """Calibrate the model for meaningful probabilities.

        Args:
            pipeline: Trained sklearn pipeline.
            X: Feature DataFrame.
            y: Target series.

        Returns:
            Calibrated classifier.
        """
        calibrated = CalibratedClassifierCV(pipeline, method="isotonic", cv=3)
        calibrated.fit(X, y)
        return calibrated

    def _evaluate_model(
        self,
        model: Any,
        X_test: pd.DataFrame,
        y_test: pd.Series,
        model_type: str,
    ) -> TrainingMetrics:
        """Evaluate model performance.

        Args:
            model: Trained model.
            X_test: Test features.
            y_test: Test labels.
            model_type: Type of model (breach/escalation).

        Returns:
            TrainingMetrics with evaluation results.
        """
        y_pred = model.predict(X_test)
        y_proba = model.predict_proba(X_test)[:, 1]

        cm = confusion_matrix(y_test, y_pred)

        metrics = TrainingMetrics(
            model_type=model_type,
            roc_auc=roc_auc_score(y_test, y_proba),
            precision=precision_score(y_test, y_pred, zero_division=0),
            recall=recall_score(y_test, y_pred, zero_division=0),
            f1_score=f1_score(y_test, y_pred, zero_division=0),
            confusion_matrix=cm.tolist(),
            training_samples=len(y_test) * 4,  # Approximate (80/20 split)
            test_samples=len(y_test),
        )

        logger.info(
            "model_evaluation",
            model_type=model_type,
            roc_auc=metrics.roc_auc,
            precision=metrics.precision,
            recall=metrics.recall,
            f1_score=metrics.f1_score,
        )

        return metrics

    def _get_feature_names(self, preprocessor: ColumnTransformer) -> list[str]:
        """Get feature names from the preprocessor.

        Args:
            preprocessor: Fitted ColumnTransformer.

        Returns:
            List of feature names.
        """
        feature_names = []

        # Text features (TF-IDF)
        tfidf = preprocessor.named_transformers_["text"]
        feature_names.extend([f"text_{f}" for f in tfidf.get_feature_names_out()])

        # Categorical features (OneHot)
        ohe = preprocessor.named_transformers_["cat"]
        feature_names.extend(ohe.get_feature_names_out(self.CATEGORICAL_FEATURES).tolist())

        # Numeric features
        feature_names.extend(self.NUMERIC_FEATURES)

        return feature_names

    def train(
        self,
        df: pd.DataFrame,
        version: str = "v1",
        test_size: float = 0.2,
    ) -> TrainingResponse:
        """Train both breach and escalation models.

        Args:
            df: Training DataFrame with features and labels.
            version: Model version string.
            test_size: Fraction of data to use for testing.

        Returns:
            TrainingResponse with metrics and status.
        """
        start_time = time.time()

        logger.info("training_started", n_samples=len(df), version=version)

        # Prepare features
        X = df[
            self.CATEGORICAL_FEATURES + self.NUMERIC_FEATURES + [self.TEXT_FEATURE]
        ]

        # Train breach model
        logger.info("training_breach_model")
        y_breach = df["breach_sla"]
        X_train_b, X_test_b, y_train_b, y_test_b = train_test_split(
            X, y_breach, test_size=test_size, random_state=42, stratify=y_breach
        )

        breach_pipeline = self._create_pipeline()
        breach_pipeline.fit(X_train_b, y_train_b)
        breach_model = self._calibrate_model(breach_pipeline, X_train_b, y_train_b)
        breach_metrics = self._evaluate_model(
            breach_model, X_test_b, y_test_b, "breach"
        )

        # Store feature names for interpretation
        breach_feature_names = self._get_feature_names(
            breach_pipeline.named_steps["preprocessor"]
        )

        # Train escalation model
        logger.info("training_escalation_model")
        y_escalation = df["needs_escalation"]
        X_train_e, X_test_e, y_train_e, y_test_e = train_test_split(
            X, y_escalation, test_size=test_size, random_state=42, stratify=y_escalation
        )

        escalation_pipeline = self._create_pipeline()
        escalation_pipeline.fit(X_train_e, y_train_e)
        escalation_model = self._calibrate_model(
            escalation_pipeline, X_train_e, y_train_e
        )
        escalation_metrics = self._evaluate_model(
            escalation_model, X_test_e, y_test_e, "escalation"
        )

        escalation_feature_names = self._get_feature_names(
            escalation_pipeline.named_steps["preprocessor"]
        )

        # Save models with metadata
        breach_model_data = {
            "model": breach_model,
            "pipeline": breach_pipeline,
            "feature_names": breach_feature_names,
            "version": version,
            "metrics": breach_metrics.model_dump(),
        }

        escalation_model_data = {
            "model": escalation_model,
            "pipeline": escalation_pipeline,
            "feature_names": escalation_feature_names,
            "version": version,
            "metrics": escalation_metrics.model_dump(),
        }

        breach_path = self.model_path / f"breach_model_{version}.joblib"
        escalation_path = self.model_path / f"escalation_model_{version}.joblib"

        joblib.dump(breach_model_data, breach_path)
        joblib.dump(escalation_model_data, escalation_path)

        logger.info(
            "models_saved",
            breach_path=str(breach_path),
            escalation_path=str(escalation_path),
        )

        duration = time.time() - start_time

        return TrainingResponse(
            success=True,
            model_version=version,
            breach_metrics=breach_metrics,
            escalation_metrics=escalation_metrics,
            training_duration_seconds=duration,
            message=f"Successfully trained models version {version}",
        )

    def load_model(self, model_type: str, version: Optional[str] = None) -> dict:
        """Load a saved model.

        Args:
            model_type: Type of model (breach/escalation).
            version: Model version (defaults to settings.model_version).

        Returns:
            Dictionary with model and metadata.

        Raises:
            FileNotFoundError: If model file doesn't exist.
        """
        version = version or settings.model_version
        filename = f"{model_type}_model_{version}.joblib"
        filepath = self.model_path / filename

        if not filepath.exists():
            raise FileNotFoundError(f"Model not found: {filepath}")

        return joblib.load(filepath)
