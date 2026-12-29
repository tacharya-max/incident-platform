# Autonomous IT Operations & Incident Management System

## Overview

This project simulates IT services to detect, investigate
and manage incidents using Python, FastAPI, PySpark,
GenAI, RAG, AI Agents and MCP.

## Current Stage

Stage 0 - Git & Basics

## Completed Features

- Simulated payment and order services
- Structured JSON log generation
- Log validation
- Dependency mapping for eight services
- Automated unit testing
- GitHub Actions CI
- Code quality and formatting checks

## Requirements

- Python 3.12
- Git

## Setup

```bash
git clone https://github.com/tacharya-max/incident-platform.git
cd incident-platform
git switch feature/1-simulator
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Generate Logs

```bash
python -m simulator.generate_logs
```

## Run Tests

```bash
python -m pytest -v
```

## Code Quality Checks

```bash
ruff check .
ruff format --check .
```

## Architecture

```mermaid
flowchart LR
    A[Simulated Services] --> B[JSON Logs]
    B --> C[Log Validation]
    C --> D[Valid Logs]
```

Detailed architecture: [Architecture](docs/architecture.md)

## Safety

- Only simulated services are used.
- No real production systems are modified.
- Secrets must not be committed to Git.
- Future repair actions require human approval.
