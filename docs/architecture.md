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


## Stage 1 - Event Ingestion

All incoming events are converted into a common Event model.

Supported inputs:
- JSON logs
- Plain text logs
- Metrics
- Alerts
- Deployments

### Processing Flow

Input File -> Event Reader -> Parser -> Event Model

Invalid records are saved separately with their line
number and rejection reason.

### Design Decisions

- Use dataclasses to keep the event model lightweight.
- Use common parsing functions to avoid duplicate logic.
- Use generators to process large files without loading
  the entire file into memory.
- Preserve invalid records for debugging.
- Keep timestamp normalization, severity mapping and
  fingerprinting separate from parsing.

### Testing

- 96 unit tests passed.
- Integration test: 9 input records, 8 valid events
  and 1 rejected event.
- Ruff linting and formatting checks passed.


## Stage 1 - Timestamp Normalization

- Convert event and received timestamps to UTC.
- Preserve the original event timestamp.
- Reject timestamps without timezone information.
- Calculate the difference between event and received time.
- Flag suspicious future timestamps using a configurable
  tolerance of 60 seconds.
- Support clock correction using a known service offset.

### Design Decision

Do not automatically correct timestamps based on arrival
delay because network delays and late events can produce
incorrect assumptions about clock skew.

### Testing

- Added 14 timestamp-specific tests.
- All 110 tests passed.
- Ruff linting and formatting checks passed.

## Stage 1 - Severity Mapping

- Convert different severity values into a common format.
- Support DEBUG, INFO, WARNING, ERROR and CRITICAL.
- Handle lowercase values, aliases and extra spaces.
- Reject unknown severity values.
- Normalize severity automatically in the Event model.
- Reuse the same validation logic in the log validator.

### Design Decision

Use a simple dictionary for severity mapping to keep
the code easy to understand and maintain.

### Testing

- Added 19 severity-specific tests.
- All 129 tests passed.
- Ruff linting and formatting checks passed.

## Stage 1 - Event Fingerprinting

- Normalize messages using regular expressions.
- Replace changing numbers, UUIDs and timestamps.
- Preserve structured error codes.
- Generate stable fingerprints using SHA-256.
- Include service, environment and event type.
- Generate fingerprints automatically in the Event model.
- Preserve individual event IDs for tracking.

### Design Decision

Use regex and SHA-256 to keep fingerprint generation
simple without adding external dependencies.

### Limitations

- Meaningful numbers may also be normalized.
- Matching fingerprints do not confirm the same incident.
- Comparison with Drain3 and dataset evaluation are pending.

### Testing

- Added 14 fingerprinting tests.
- All 143 tests passed.
- Ruff linting and formatting checks passed.

## Stage 1 - Incident Correlation Engine

### Implementation

- Group related events using fingerprint, trace ID, service, time window and service dependencies.
- Use a configurable five-minute fixed correlation window.
- Select the strongest matching rule when multiple incidents match.
- Store the reason for joining each event.
- Prevent duplicate event IDs and cross-environment grouping.
- Exclude normal logs from incident creation.
- Identify a possible first failing service using error signals and service dependencies.

### Design Decisions

- Used simple rule-based correlation without external libraries.
- Sorted events by event time and ID to handle unordered input.
- Used the existing dependency map instead of maintaining duplicate configurations.
- Return an unknown first failing service when multiple candidates exist.

### Limitations

- Dependency matching does not confirm the root cause.
- Independent failures within the same time window may be grouped incorrectly.
- Equal-priority matches select the first eligible incident.
- Growing-window comparison and dataset-level accuracy evaluation are pending.

### Validation

- Tested correlation rules, duplicate events, time boundaries, environment isolation and unordered events.
- Successfully grouped 63 synthetic related events into one incident.
- Verified code quality using Ruff and pytest.

## Stage 1 - Incident State Machine

### Implementation

- Defined eight incident lifecycle states.
- Implemented allowed status transitions.
- Rejected invalid transitions and empty reasons.
- Recorded status change history with UTC timestamps.
- Supported human escalation and investigation retry.
- Prevented direct public status assignment.

### Design Decisions

- Used StrEnum to maintain consistent incident statuses.
- Used a dictionary and sets to keep transition rules simple.
- Kept transition rules separate from the incident model.
- Used immutable records for status change history.

### Limitations

- Status history is currently stored in memory.
- Actual approval and health check verification will
  be implemented in later stages.

### Validation

- 19 incident state machine tests passed.
- All 185 project tests passed.
- Ruff linting and formatting checks passed.

## Stage 1 - Simulator Repair Actions

### Implementation

- Implemented simulated service state with input validation.
- Implemented restart, rollback, add capacity and clear queue.
- Recorded before and after states for each repair action.
- Included UTC timestamps in action results.
- Handled invalid inputs and unavailable rollback versions.

### Design Decisions

- Used dataclasses to represent service state and action results.
- Used separate functions for each repair action.
- Used a common helper to avoid duplicate result creation.
- Kept all repair actions limited to simulated services.

### Limitations

- Service state is currently stored in memory.
- Repair actions do not confirm service recovery.
- Approval enforcement and health verification are pending.

### Validation

- 29 repair action tests passed.
- All 214 project tests passed.