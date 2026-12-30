# Autonomous IT Operations & Incident Management System

## Overview

This project simulates IT services to detect, investigate
and manage incidents using Python, FastAPI, PySpark,
GenAI, RAG, AI Agents and MCP.

## Current Stage

Stage 1 - Python

Core implementation and local testing completed.
Dataset evaluation and mentor review are pending.

## Implemented Features

### Stage 0 - Git and Basics

- Simulated payment and order services
- Structured JSON log generation
- Log validation
- Dependency mapping for eight services
- GitHub Actions CI
- Automated testing and code quality checks

### Stage 1 - Python

- Common event models and parsers
- JSON and plain text log processing
- Metrics, alerts and deployment parsing
- UTC normalization and clock correction
- Severity normalization
- Event fingerprinting
- Incident correlation with saved join reasons
- Possible first failing service identification
- Incident state machine
- Simulator repair actions
- Fixed and baseline-based health checks
- Simulated approval and recovery verification
- End-to-end incident lifecycle

## Requirements

- Python 3.12
- Git

## Setup

```bash
git clone https://github.com/tacharya-max/incident-platform.git
cd incident-platform
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Stage 1 features are currently available on the
feature/stage-1/issue-13-final-integration branch
until the changes are reviewed and merged.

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

## Run Concurrency Benchmark

```bash
python -m eval.concurrency_benchmark
```

## Architecture

```mermaid
flowchart TD
    A[Simulated Services] --> B[Raw Events]
    B --> C[Parsing and Validation]
    C --> D[Event Normalization]
    D --> E[Fingerprinting]
    E --> F[Incident Correlation]
    F --> G[Investigation]
    G --> H[Simulated Approval]
    H --> I[Simulator Repair]
    I --> J[Health Verification]
    J -->|Healthy| K[Recovered]
    J -->|Unhealthy| G
    J -->|Missing Evidence| L[Human Review]
```

## Documentation

- [Architecture](docs/architecture.md)
- [Design Decisions](docs/decisions/)
- [Stage 1 Validation](eval/results/stage_1_validation.md)

## Safety

- Only simulated services are used.
- No real production systems are modified.
- Secrets must not be committed to Git.
- Integrated repair requires simulated approval.
- Successful repair does not guarantee recovery.
- Missing or invalid health metrics prevent recovery.

## Current Limitations

- Incident state is stored in memory.
- Approval is simulated, not authenticated.
- Health baselines are manually configured.
- Full dataset evaluation is pending.
