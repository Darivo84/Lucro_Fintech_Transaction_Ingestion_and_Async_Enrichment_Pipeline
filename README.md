# FinTech Transaction Processing Pipeline

A production-ready Django service for ingesting, processing, and analyzing financial transactions with asynchronous enrichment.

## Features

- **RESTful API**: JSON endpoints for transaction ingestion and reporting
- **Asynchronous Processing**: Celery workers with Redis for background task processing
- **Transaction Categorization**: Pluggable rule-based categorization system
- **BI Reporting**: Comprehensive transaction analytics and summaries
- **Containerized**: Docker Compose setup for local development
- **Production-Ready**: Error handling, logging, and monitoring included

## System Requirements

- Docker 20.10+
- Docker Compose 2.0+
- Python 3.11+

## Quick Start

1. **Clone and setup environment:**
   ```bash
   git clone https://github.com/Darivo84/Lucro_Fintech_Transaction_Ingestion_and_Async_Enrichment_Pipeline
   cd fintech-pipeline
   cp .env.example .env
   ```

2. **Build and start services:**
   ```bash
   docker-compose up --build -d
   ```

3. **Run database migrations:**
   ```bash
   docker-compose exec web python manage.py migrate
   ```

4. **Create a superuser (optional, for admin access):**
   ```bash
   docker-compose exec web python manage.py createsuperuser
   ```

5. **Run the simulation (optional):**
   ```bash
   docker-compose exec web python manage.py simulate_integration
   ```

6. **Access the application:**
   - API: http://localhost:8000
   - Admin: http://localhost:8000/admin

## API Endpoints

### 1. Transaction Ingestion
- `POST /api/integrations/transactions/` - Ingest a batch of transactions
  - Request body: JSON array of transaction objects
  - Returns: Batch ID and transaction count

### 2. Account Summary
- `GET /api/reports/account/{account_id}/summary?start_date=YYYY-MM-DD&end_date=YYYY-MM-DD`
  - Returns: Transaction metrics, top categories, and status breakdown

## Development Commands

- **Run tests:**
  ```bash
  docker-compose exec web python manage.py test
  ```

- **View logs:**
  ```bash
  docker-compose logs -f
  ```

- **Run simulation:**
  ```bash
  docker-compose exec web python manage.py simulate_integration
  ```

## Architecture

For detailed architecture and design decisions, please refer to [SOLUTION.md](SOLUTION.md).