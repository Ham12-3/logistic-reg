.PHONY: help install up down build test train lint clean dev-backend dev-frontend

# Default target
help:
	@echo "SLA Guard - Enterprise SLA Breach Prediction System"
	@echo ""
	@echo "Available commands:"
	@echo "  make install      - Install all dependencies"
	@echo "  make up           - Start all services with Docker Compose"
	@echo "  make down         - Stop all services"
	@echo "  make build        - Build Docker images"
	@echo "  make test         - Run backend tests"
	@echo "  make train        - Train ML models"
	@echo "  make lint         - Run linters"
	@echo "  make clean        - Clean up generated files"
	@echo "  make dev-backend  - Run backend in development mode"
	@echo "  make dev-frontend - Run frontend in development mode"
	@echo ""

# Install dependencies
install:
	@echo "Installing backend dependencies..."
	cd backend && pip install -r requirements.txt
	@echo "Installing frontend dependencies..."
	cd frontend && npm install
	@echo "Done!"

# Docker commands
up:
	docker compose up -d
	@echo "Services started!"
	@echo "Backend: http://localhost:8000"
	@echo "Frontend: http://localhost:3000"
	@echo "API Docs: http://localhost:8000/docs"

down:
	docker compose down

build:
	docker compose build

# Testing
test:
	cd backend && python -m pytest tests/ -v --tb=short

test-cov:
	cd backend && python -m pytest tests/ -v --cov=app --cov-report=html --cov-report=term

# Training
train:
	@echo "Training ML models..."
	cd backend && python train.py --samples 20000 --version v1
	@echo "Training complete!"

train-large:
	@echo "Training ML models with larger dataset..."
	cd backend && python train.py --samples 50000 --version v1 --save-data
	@echo "Training complete!"

# Linting
lint:
	@echo "Running backend linters..."
	cd backend && python -m ruff check app/
	@echo "Running frontend linters..."
	cd frontend && npm run lint

# Clean up
clean:
	@echo "Cleaning up..."
	rm -rf backend/__pycache__
	rm -rf backend/app/__pycache__
	rm -rf backend/tests/__pycache__
	rm -rf backend/.pytest_cache
	rm -rf backend/htmlcov
	rm -rf backend/.coverage
	rm -rf frontend/.next
	rm -rf frontend/node_modules/.cache
	@echo "Clean up complete!"

# Development servers
dev-backend:
	cd backend && uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

dev-frontend:
	cd frontend && npm run dev

# Quick start for development
dev:
	@echo "Starting development servers..."
	@echo "Run 'make dev-backend' in one terminal"
	@echo "Run 'make dev-frontend' in another terminal"

# Initialize database and train models
init:
	@echo "Initializing SLA Guard..."
	cd backend && python -c "from app.db import init_db; init_db()"
	$(MAKE) train
	@echo "Initialization complete!"

# Generate sample data in database
seed:
	@echo "Seeding database with sample tickets..."
	cd backend && python -c "\
from app.db.database import SessionLocal; \
from app.ml import SyntheticDataGenerator; \
from app.db.models import Ticket; \
from datetime import datetime; \
db = SessionLocal(); \
gen = SyntheticDataGenerator(seed=42); \
df = gen.generate_dataset(n_samples=100); \
for _, row in df.iterrows(): \
    ticket = Ticket( \
        customer_id=row['customer_id'], \
        category=row['category'], \
        customer_tier=row['customer_tier'], \
        text=row['text'], \
        status='open', \
        created_at=row['created_at'], \
    ); \
    db.add(ticket); \
db.commit(); \
print(f'Created 100 sample tickets'); \
db.close()"
	@echo "Database seeded!"
