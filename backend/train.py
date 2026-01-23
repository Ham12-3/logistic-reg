#!/usr/bin/env python3
"""Standalone training script for SLA Guard ML models."""
import argparse
import sys
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent))

from app.core.logging import setup_logging, get_logger
from app.ml import SyntheticDataGenerator, ModelTrainer


def main():
    """Run the training pipeline."""
    parser = argparse.ArgumentParser(
        description="Train SLA Guard ML models"
    )
    parser.add_argument(
        "--samples",
        type=int,
        default=20000,
        help="Number of training samples to generate (default: 20000)",
    )
    parser.add_argument(
        "--version",
        type=str,
        default="v1",
        help="Model version string (default: v1)",
    )
    parser.add_argument(
        "--seed",
        type=int,
        default=42,
        help="Random seed for reproducibility (default: 42)",
    )
    parser.add_argument(
        "--output-dir",
        type=str,
        default="models",
        help="Directory to save models (default: models)",
    )
    parser.add_argument(
        "--save-data",
        action="store_true",
        help="Save generated training data to CSV",
    )
    args = parser.parse_args()

    # Setup logging
    setup_logging(debug=True)
    logger = get_logger(__name__)

    logger.info(
        "training_started",
        samples=args.samples,
        version=args.version,
        seed=args.seed,
    )

    # Generate synthetic data
    print(f"\n{'='*60}")
    print("SLA Guard Model Training")
    print(f"{'='*60}")
    print(f"\nGenerating {args.samples:,} synthetic training samples...")

    generator = SyntheticDataGenerator(seed=args.seed)
    df = generator.generate_dataset(n_samples=args.samples)

    print(f"Generated dataset shape: {df.shape}")
    print(f"\nLabel distribution:")
    print(f"  - breach_sla: {df['breach_sla'].mean():.2%} positive")
    print(f"  - needs_escalation: {df['needs_escalation'].mean():.2%} positive")

    # Save data if requested
    if args.save_data:
        data_path = Path(args.output_dir) / "training_data.csv"
        data_path.parent.mkdir(parents=True, exist_ok=True)
        generator.save_dataset(df, str(data_path))
        print(f"\nTraining data saved to: {data_path}")

    # Train models
    print(f"\n{'='*60}")
    print("Training Models...")
    print(f"{'='*60}")

    trainer = ModelTrainer(model_path=Path(args.output_dir))
    result = trainer.train(df, version=args.version)

    # Print results
    print(f"\n{'='*60}")
    print("Training Results")
    print(f"{'='*60}")

    print(f"\nBreach Model (version: {args.version}):")
    print(f"  ROC AUC:    {result.breach_metrics.roc_auc:.4f}")
    print(f"  Precision:  {result.breach_metrics.precision:.4f}")
    print(f"  Recall:     {result.breach_metrics.recall:.4f}")
    print(f"  F1 Score:   {result.breach_metrics.f1_score:.4f}")
    print(f"  Confusion Matrix:")
    cm = result.breach_metrics.confusion_matrix
    print(f"    TN: {cm[0][0]:5d}  FP: {cm[0][1]:5d}")
    print(f"    FN: {cm[1][0]:5d}  TP: {cm[1][1]:5d}")

    print(f"\nEscalation Model (version: {args.version}):")
    print(f"  ROC AUC:    {result.escalation_metrics.roc_auc:.4f}")
    print(f"  Precision:  {result.escalation_metrics.precision:.4f}")
    print(f"  Recall:     {result.escalation_metrics.recall:.4f}")
    print(f"  F1 Score:   {result.escalation_metrics.f1_score:.4f}")
    print(f"  Confusion Matrix:")
    cm = result.escalation_metrics.confusion_matrix
    print(f"    TN: {cm[0][0]:5d}  FP: {cm[0][1]:5d}")
    print(f"    FN: {cm[1][0]:5d}  TP: {cm[1][1]:5d}")

    print(f"\nTraining completed in {result.training_duration_seconds:.2f} seconds")
    print(f"\nModels saved to: {args.output_dir}/")
    print(f"  - breach_model_{args.version}.joblib")
    print(f"  - escalation_model_{args.version}.joblib")

    logger.info(
        "training_completed",
        version=args.version,
        breach_roc_auc=result.breach_metrics.roc_auc,
        escalation_roc_auc=result.escalation_metrics.roc_auc,
        duration_seconds=result.training_duration_seconds,
    )


if __name__ == "__main__":
    main()
