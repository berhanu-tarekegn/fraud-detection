#!/bin/bash
set -e

echo "🚀 Setting up Fraud Intelligence Engine..."

# Create virtual environment if it doesn't exist
if [ ! -d "venv" ]; then
    echo "📦 Creating virtual environment..."
    python3 -m venv venv
fi

# Activate virtual environment
source venv/bin/activate

# Install dependencies
echo "📥 Installing dependencies..."
pip install -e .
pip install -e ".[dev]"

# Copy .env.example to .env if it doesn't exist
if [ ! -f ".env" ]; then
    echo "⚙️  Creating .env file..."
    cp .env.example .env
    echo "✅ Created .env - please update DATABASE_URL and API_KEY if needed"
fi

echo ""
echo "✅ Setup complete!"
echo ""
echo "Next steps:"
echo "  1. Ensure PostgreSQL is running on localhost:5432"
echo "  2. Run migrations: alembic upgrade head"
echo "  3. Start the server: uvicorn app.main:app --reload"
echo "  4. Run tests: pytest"
echo ""
echo "API will be available at: http://localhost:8000"
echo "API docs: http://localhost:8000/api/docs"

