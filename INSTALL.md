# ASURA Installation Guide

## System Requirements

### Ubuntu/Debian
```bash
sudo apt-get update
sudo apt-get install -y python3-dev python3-pip build-essential
```

### macOS
```bash
brew install python@3.11
# Development headers are included with Homebrew Python
```

### Fedora/RHEL
```bash
sudo dnf install python3-devel gcc gcc-c++
```

## Installation Steps

1. **Install system dependencies** (see above for your OS)

2. **Install Poetry** (if not already installed)
```bash
curl -sSL https://install.python-poetry.org | python3 -
```

3. **Clone and setup**
```bash
cd /home/finn/futureready/asura

# Install Python dependencies
poetry install

# Copy environment template
cp .env.example .env

# Edit .env with your configuration
nano .env

# Initialize database
poetry run asura init
```

## Quick Start (Mock Mode)

If you don't have API keys, you can run in mock mode immediately:

```bash
# Set in .env:
USE_MOCK_PROVIDERS=true
LLM_API_KEY=sk-mock-key-for-testing

# Then start
poetry run asura chat
```

## Troubleshooting

### NumPy Build Error

If you see `Cannot compile Python.h` error:
- **Cause**: Missing Python development headers
- **Solution**: Install python3-dev (Ubuntu) or python3-devel (Fedora)

### LLM API Error

If you see "LLM API key is required":
- Set `LLM_API_KEY` in `.env` file
- Or use mock mode: `USE_MOCK_PROVIDERS=true`

### Weather Data Unavailable

If weather data is not loading:
- Set `USE_MOCK_PROVIDERS=true` for testing
- Or add `CAIYUN_API_TOKEN` to `.env`

## Verification

Test your installation:

```bash
# Check system status
poetry run asura status

# Test CLI
poetry run asura chat

# Test API
poetry run asura serve
# In another terminal:
curl http://localhost:8000/health
```

## Development Setup

For development with auto-reload:

```bash
# API server with reload
poetry run asura serve --reload

# Install dev dependencies
poetry install --with dev

# Run tests
poetry run pytest

# Run evaluation
poetry run python -m asura.evaluation.runner
```

## Docker Setup (Optional)

A Dockerfile can be created if needed for deployment:

```dockerfile
FROM python:3.11-slim

RUN apt-get update && apt-get install -y \
    build-essential \
    python3-dev \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY . .

RUN pip install poetry && poetry install --no-dev

CMD ["poetry", "run", "asura", "serve"]
```
