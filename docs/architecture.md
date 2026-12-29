# System Architecture

## Overview

The Incident Platform simulates eight IT services to detect,
investigate and manage incidents.

## Service Dependencies

| Service | Dependencies |
|---|---|
| Gateway | Orders, Users, Search |
| Orders | Payments, Stock, Email |
| Payments | Database |
| Stock | Database |
| Users | Database |
| Email | Database |
| Search | Database |
| Database | None |

## Current Workflow

```mermaid
flowchart LR
    A[Simulated Services] --> B[JSON Logs]
    B --> C[Log Validation]
    C --> D[Valid Logs]
```

## Design Decisions

- Use simulated services instead of real production services.
- Generate structured JSON logs.
- Use UTC timestamps across all services.
- Validate logs before processing.
- Maintain service dependencies in a separate JSON file.

## Future Implementation

Incident correlation, FastAPI, PySpark, GenAI, RAG,
AI Agents and MCP will be added in later stages.
