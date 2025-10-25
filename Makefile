.PHONY: help build up down restart logs clean migrate test

help:
	@echo "FraudGuard Docker Commands"
	@echo "=========================="
	@echo "make build       - Build all Docker images"
	@echo "make up          - Start all services"
	@echo "make down        - Stop all services"
	@echo "make restart     - Restart all services"
	@echo "make logs        - View logs from all services"
	@echo "make logs-backend - View backend logs"
	@echo "make logs-frontend - View frontend logs"
	@echo "make logs-db     - View database logs"
	@echo "make clean       - Stop and remove all containers, networks, and volumes"
	@echo "make migrate     - Run database migrations"
	@echo "make shell-backend - Access backend container shell"
	@echo "make shell-db    - Access database shell"
	@echo "make backup-db   - Backup database to backup.sql"
	@echo "make restore-db  - Restore database from backup.sql"
	@echo "make ps          - Show running containers"

build:
	docker-compose build

up:
	docker-compose up -d

down:
	docker-compose down

restart:
	docker-compose restart

logs:
	docker-compose logs -f

logs-backend:
	docker-compose logs -f backend

logs-frontend:
	docker-compose logs -f frontend

logs-db:
	docker-compose logs -f postgres

clean:
	docker-compose down -v
	docker system prune -f

migrate:
	docker-compose exec backend alembic upgrade head

shell-backend:
	docker-compose exec backend /bin/bash

shell-db:
	docker-compose exec postgres psql -U postgres -d fraud_db

backup-db:
	docker-compose exec postgres pg_dump -U postgres fraud_db > backup.sql
	@echo "Database backed up to backup.sql"

restore-db:
	docker-compose exec -T postgres psql -U postgres fraud_db < backup.sql
	@echo "Database restored from backup.sql"

ps:
	docker-compose ps

dev-backend:
	cd backend && source venv/bin/activate && uvicorn app.main:app --reload

dev-frontend:
	cd frontend && npm run dev

