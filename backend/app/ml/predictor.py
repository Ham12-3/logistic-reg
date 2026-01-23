"""ML model predictor for inference."""
from pathlib import Path
from typing import Any, Optional

import numpy as np
import pandas as pd

from app.core.config import settings
from app.core.logging import get_logger
from app.schemas.prediction import FeatureDriver, PredictionResponse
from app.services.routing_service import RoutingService

logger = get_logger(__name__)


class ModelPredictor:
    """Predictor for SLA breach and escalation models."""

    def __init__(self, model_path: Optional[Path] = None):
        """Initialize the predictor.

        Args:
            model_path: Path to load models from.
        """
        self.model_path = model_path or settings.models_dir
        self.breach_model_data: Optional[dict] = None
        self.escalation_model_data: Optional[dict] = None
        self._loaded_version: Optional[str] = None

    def load_models(self, version: Optional[str] = None) -> bool:
        """Load models from disk.

        Args:
            version: Model version to load.

        Returns:
            True if models loaded successfully.
        """
        import joblib

        version = version or settings.model_version
        breach_path = self.model_path / f"breach_model_{version}.joblib"
        escalation_path = self.model_path / f"escalation_model_{version}.joblib"

        try:
            if breach_path.exists() and escalation_path.exists():
                self.breach_model_data = joblib.load(breach_path)
                self.escalation_model_data = joblib.load(escalation_path)
                self._loaded_version = version
                logger.info("models_loaded", version=version)
                return True
            else:
                logger.warning(
                    "models_not_found",
                    breach_path=str(breach_path),
                    escalation_path=str(escalation_path),
                )
                return False
        except Exception as e:
            logger.error("model_load_error", error=str(e))
            return False

    @property
    def is_loaded(self) -> bool:
        """Check if models are loaded."""
        return self.breach_model_data is not None and self.escalation_model_data is not None

    @property
    def loaded_version(self) -> Optional[str]:
        """Get the loaded model version."""
        return self._loaded_version

    def _prepare_features(self, features: dict) -> pd.DataFrame:
        """Prepare features for prediction.

        Args:
            features: Dictionary of feature values.

        Returns:
            DataFrame with features ready for prediction.
        """
        return pd.DataFrame([features])

    def _get_top_drivers(
        self,
        model_data: dict,
        features: pd.DataFrame,
        top_n: int = 5,
    ) -> list[FeatureDriver]:
        """Get top feature drivers from model coefficients.

        Args:
            model_data: Model data dictionary.
            features: Input features DataFrame.
            top_n: Number of top drivers to return.

        Returns:
            List of FeatureDriver objects.
        """
        try:
            pipeline = model_data["pipeline"]
            feature_names = model_data["feature_names"]

            # Get coefficients from the logistic regression
            clf = pipeline.named_steps["classifier"]
            coefficients = clf.coef_[0]

            # Transform features to get actual values
            preprocessor = pipeline.named_steps["preprocessor"]
            X_transformed = preprocessor.transform(features)

            if hasattr(X_transformed, "toarray"):
                X_transformed = X_transformed.toarray()

            # Calculate feature contributions (coefficient * value)
            contributions = coefficients * X_transformed[0]

            # Get top positive and negative contributors
            indices = np.argsort(np.abs(contributions))[::-1][:top_n * 2]

            drivers = []
            for idx in indices:
                if len(drivers) >= top_n:
                    break

                coef = coefficients[idx]
                contrib = contributions[idx]

                # Skip near-zero contributions
                if abs(contrib) < 0.01:
                    continue

                feature_name = feature_names[idx] if idx < len(feature_names) else f"feature_{idx}"

                # Create human-readable description
                if feature_name.startswith("text_"):
                    word = feature_name[5:]
                    description = f"Ticket contains '{word}'"
                elif feature_name.startswith("category_"):
                    cat = feature_name.split("_", 1)[1]
                    description = f"Category is '{cat}'"
                elif feature_name.startswith("customer_tier_"):
                    tier = feature_name.split("_", 2)[2]
                    description = f"Customer tier is '{tier}'"
                elif feature_name == "time_open_minutes":
                    description = "Time ticket has been open"
                elif feature_name == "ticket_count_30d":
                    description = "Customer ticket volume (30 days)"
                elif feature_name == "last_breach_flag":
                    description = "Previous ticket breached SLA"
                elif feature_name == "avg_resolution_time_minutes":
                    description = "Customer's average resolution time"
                else:
                    description = feature_name.replace("_", " ").title()

                drivers.append(
                    FeatureDriver(
                        feature_name=feature_name,
                        coefficient=round(float(coef), 4),
                        contribution="positive" if contrib > 0 else "negative",
                        description=description,
                    )
                )

            return drivers

        except Exception as e:
            logger.error("feature_driver_error", error=str(e))
            return []

    def predict(
        self,
        features: dict,
        routing_service: Optional[RoutingService] = None,
        ticket_id: Optional[int] = None,
    ) -> PredictionResponse:
        """Make predictions for a ticket.

        Args:
            features: Dictionary of feature values.
            routing_service: Optional routing service for team recommendation.
            ticket_id: Optional ticket ID.

        Returns:
            PredictionResponse with predictions and recommendations.

        Raises:
            RuntimeError: If models are not loaded.
        """
        if not self.is_loaded:
            raise RuntimeError("Models not loaded. Call load_models() first.")

        df = self._prepare_features(features)

        # Get breach probability
        breach_model = self.breach_model_data["model"]
        breach_proba = breach_model.predict_proba(df)[0][1]

        # Get escalation probability
        escalation_model = self.escalation_model_data["model"]
        escalation_proba = escalation_model.predict_proba(df)[0][1]

        # Get recommended priority
        max_prob = max(breach_proba, escalation_proba)
        if max_prob >= 0.80:
            recommended_priority = "P1"
        elif max_prob >= 0.60:
            recommended_priority = "P2"
        elif max_prob >= 0.40:
            recommended_priority = "P3"
        else:
            recommended_priority = "P4"

        # Get recommended team
        if routing_service:
            recommended_team = routing_service.recommend_team(features["category"])
        else:
            recommended_team = settings.category_team_mapping.get(
                features["category"].lower(), "tier1_support"
            )

        # Get top drivers (combine from both models)
        breach_drivers = self._get_top_drivers(self.breach_model_data, df, top_n=3)
        escalation_drivers = self._get_top_drivers(self.escalation_model_data, df, top_n=2)

        # Combine and deduplicate drivers
        seen_features = set()
        top_drivers = []
        for driver in breach_drivers + escalation_drivers:
            if driver.feature_name not in seen_features:
                seen_features.add(driver.feature_name)
                top_drivers.append(driver)
            if len(top_drivers) >= 5:
                break

        logger.info(
            "prediction_made",
            ticket_id=ticket_id,
            breach_probability=round(breach_proba, 4),
            escalation_probability=round(escalation_proba, 4),
            recommended_priority=recommended_priority,
            recommended_team=recommended_team,
        )

        return PredictionResponse(
            ticket_id=ticket_id,
            breach_probability=round(float(breach_proba), 4),
            escalation_probability=round(float(escalation_proba), 4),
            recommended_priority=recommended_priority,
            recommended_team=recommended_team,
            top_drivers=top_drivers,
            model_version=self._loaded_version or settings.model_version,
        )
