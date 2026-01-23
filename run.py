#!/usr/bin/env python3
"""
SLA Guard - Build and Development Task Runner

Cross-platform replacement for Makefile.
Usage: python run.py <command>

Commands:
    install         Install all dependencies
    train           Train ML models (20k samples)
    train-large     Train ML models (50k samples, saves data)
    dev-backend     Start backend development server
    dev-frontend    Start frontend development server
    test            Run backend tests
    test-cov        Run tests with coverage report
    lint            Run linters
    clean           Clean generated files
    init            Initialize database and train models
    seed            Seed database with sample tickets
    up              Start Docker Compose services
    down            Stop Docker Compose services
    build           Build Docker images
    help            Show this help message
"""

import os
import subprocess
import sys
import shutil
from pathlib import Path

# Project paths
ROOT_DIR = Path(__file__).parent.absolute()
BACKEND_DIR = ROOT_DIR / "backend"
FRONTEND_DIR = ROOT_DIR / "frontend"


def run_command(cmd: list[str], cwd: Path = ROOT_DIR, check: bool = True) -> int:
    """Run a shell command and return the exit code."""
    print(f"\n{'='*60}")
    print(f"Running: {' '.join(cmd)}")
    print(f"Directory: {cwd}")
    print(f"{'='*60}\n")

    result = subprocess.run(cmd, cwd=cwd, shell=True if os.name == 'nt' else False)

    if check and result.returncode != 0:
        print(f"\nCommand failed with exit code {result.returncode}")
        sys.exit(result.returncode)

    return result.returncode


def cmd_help():
    """Show help message."""
    print(__doc__)


def cmd_install():
    """Install all dependencies."""
    print("Installing backend dependencies...")
    run_command([sys.executable, "-m", "pip", "install", "-r", "requirements.txt"], cwd=BACKEND_DIR)

    print("\nInstalling frontend dependencies...")
    run_command(["npm", "install"], cwd=FRONTEND_DIR)

    print("\nAll dependencies installed!")


def cmd_train():
    """Train ML models with default settings."""
    print("Training ML models (20,000 samples)...")
    run_command([sys.executable, "train.py", "--samples", "20000", "--version", "v1"], cwd=BACKEND_DIR)
    print("\nTraining complete!")


def cmd_train_large():
    """Train ML models with larger dataset."""
    print("Training ML models (50,000 samples)...")
    run_command([
        sys.executable, "train.py",
        "--samples", "50000",
        "--version", "v1",
        "--save-data"
    ], cwd=BACKEND_DIR)
    print("\nTraining complete!")


def cmd_dev_backend():
    """Start backend development server."""
    print("Starting backend server at http://localhost:8000")
    print("API docs available at http://localhost:8000/docs")
    run_command([
        sys.executable, "-m", "uvicorn",
        "app.main:app",
        "--reload",
        "--host", "0.0.0.0",
        "--port", "8000"
    ], cwd=BACKEND_DIR)


def cmd_dev_frontend():
    """Start frontend development server."""
    print("Starting frontend server at http://localhost:3000")
    run_command(["npm", "run", "dev"], cwd=FRONTEND_DIR)


def cmd_test():
    """Run backend tests."""
    print("Running backend tests...")
    run_command([sys.executable, "-m", "pytest", "tests/", "-v", "--tb=short"], cwd=BACKEND_DIR)


def cmd_test_cov():
    """Run tests with coverage report."""
    print("Running tests with coverage...")
    run_command([
        sys.executable, "-m", "pytest", "tests/", "-v",
        "--cov=app", "--cov-report=html", "--cov-report=term"
    ], cwd=BACKEND_DIR)
    print(f"\nCoverage report saved to: {BACKEND_DIR / 'htmlcov' / 'index.html'}")


def cmd_lint():
    """Run linters."""
    print("Running backend linters...")
    run_command([sys.executable, "-m", "ruff", "check", "app/"], cwd=BACKEND_DIR, check=False)

    print("\nRunning frontend linters...")
    run_command(["npm", "run", "lint"], cwd=FRONTEND_DIR, check=False)


def cmd_clean():
    """Clean generated files."""
    print("Cleaning up generated files...")

    # Python cache
    patterns_to_remove = [
        BACKEND_DIR / "__pycache__",
        BACKEND_DIR / "app" / "__pycache__",
        BACKEND_DIR / "tests" / "__pycache__",
        BACKEND_DIR / ".pytest_cache",
        BACKEND_DIR / "htmlcov",
        BACKEND_DIR / ".coverage",
        FRONTEND_DIR / ".next",
    ]

    # Recursively find and remove __pycache__ directories
    for pycache in BACKEND_DIR.rglob("__pycache__"):
        if pycache.is_dir():
            shutil.rmtree(pycache, ignore_errors=True)
            print(f"Removed: {pycache}")

    for path in patterns_to_remove:
        if path.exists():
            if path.is_dir():
                shutil.rmtree(path, ignore_errors=True)
            else:
                path.unlink()
            print(f"Removed: {path}")

    print("\nClean up complete!")


def cmd_init():
    """Initialize database and train models."""
    print("Initializing SLA Guard...")

    # Initialize database
    init_code = """
from app.db import init_db
from app.db.database import SessionLocal
from app.services.routing_service import RoutingService

init_db()
print("Database initialized")

db = SessionLocal()
routing_service = RoutingService(db)
routing_service.initialize_default_teams()
print("Default teams created")
db.close()
"""
    run_command([sys.executable, "-c", init_code], cwd=BACKEND_DIR)

    # Train models
    cmd_train()

    print("\nInitialization complete!")


def cmd_seed():
    """Seed database with sample tickets."""
    print("Seeding database with sample tickets...")

    seed_code = """
from app.db.database import SessionLocal
from app.ml import SyntheticDataGenerator
from app.db.models import Ticket
from app.db import init_db

init_db()
db = SessionLocal()

gen = SyntheticDataGenerator(seed=42)
df = gen.generate_dataset(n_samples=100)

count = 0
for _, row in df.iterrows():
    ticket = Ticket(
        customer_id=row['customer_id'],
        category=row['category'],
        customer_tier=row['customer_tier'],
        text=row['text'],
        status='open',
        created_at=row['created_at'],
    )
    db.add(ticket)
    count += 1

db.commit()
print(f"Created {count} sample tickets")
db.close()
"""
    run_command([sys.executable, "-c", seed_code], cwd=BACKEND_DIR)
    print("\nDatabase seeded!")


def cmd_up():
    """Start Docker Compose services."""
    print("Starting Docker Compose services...")
    run_command(["docker", "compose", "up", "-d"], cwd=ROOT_DIR)
    print("\nServices started!")
    print("  Backend:  http://localhost:8000")
    print("  Frontend: http://localhost:3000")
    print("  API Docs: http://localhost:8000/docs")


def cmd_down():
    """Stop Docker Compose services."""
    print("Stopping Docker Compose services...")
    run_command(["docker", "compose", "down"], cwd=ROOT_DIR)


def cmd_build():
    """Build Docker images."""
    print("Building Docker images...")
    run_command(["docker", "compose", "build"], cwd=ROOT_DIR)


# Command registry
COMMANDS = {
    "help": cmd_help,
    "install": cmd_install,
    "train": cmd_train,
    "train-large": cmd_train_large,
    "dev-backend": cmd_dev_backend,
    "dev-frontend": cmd_dev_frontend,
    "test": cmd_test,
    "test-cov": cmd_test_cov,
    "lint": cmd_lint,
    "clean": cmd_clean,
    "init": cmd_init,
    "seed": cmd_seed,
    "up": cmd_up,
    "down": cmd_down,
    "build": cmd_build,
}


def main():
    """Main entry point."""
    if len(sys.argv) < 2:
        cmd_help()
        sys.exit(0)

    command = sys.argv[1].lower()

    if command not in COMMANDS:
        print(f"Unknown command: {command}")
        print(f"Available commands: {', '.join(COMMANDS.keys())}")
        sys.exit(1)

    COMMANDS[command]()


if __name__ == "__main__":
    main()
