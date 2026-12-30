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

### Stage 1 - Correlation Window Comparison

Two correlation window approaches were implemented and tested.

| Approach | Input Events | Incidents |
|----------|--------------|-----------|
| Fixed    | 5            | 3         |
| Growing  | 5            | 1         |

Configuration:
- Default window: 5 minutes
- Default mode: fixed
- Maximum growing window duration: 30 minutes

Design decision:
- Fixed window provides predictable incident boundaries.
- Growing window handles continuous related failures.
- Maximum duration prevents unlimited incident growth.
- Both approaches remain configurable.
- Fixed mode remains the default until dataset evaluation.

Limitations:
- Growing windows may group independent failures.
- The comparison uses a small synthetic example.
- Dataset-level grouping accuracy is not yet measured.

Validation:
- 14 new correlation tests passed.
- All 37 correlation tests passed.
- All 264 project tests passed.
- Ruff linting and formatting checks passed.

### Stage 1 - Fingerprinting Comparison

Compared Regex and Drain3 using 10 sample logs.

| Approach | Patterns |
|----------|----------|
| Original Regex | 6 |
| Drain3 | 6 |
| Improved Regex | 7 |

Both initial approaches grouped different HTTP status codes
into the same pattern.

Improved Regex preserves HTTP status codes while normalizing
dynamic values such as user IDs.

Design decision:
- Continue using Regex and SHA256.
- Avoid unnecessary external dependencies.
- Keep fingerprint generation deterministic and stateless.

Validation:
- Expected 7 patterns achieved.
- All 21 fingerprint tests passed.
- All 271 project tests passed.

Limitations:
- Comparison performed on 10 sample logs.
- Not all possible log formats are supported.
- Dataset-level accuracy evaluation is pending.
- HTTP status normalization changes existing fingerprints.

### Stage 1 - Health Check Comparison

Implemented fixed-threshold and baseline-based health checks.

Comparison scenario:
- Current error rate: 4%
- Current response time: 800 ms
- Normal error rate: 0.5%
- Normal response time: 100 ms

| Approach | Result |
|----------|--------|
| Fixed threshold | Healthy |
| Baseline based | Unhealthy |

Design decisions:
- Keep both approaches configurable.
- Validate metrics before checking health.
- Do not assume successful repair means recovery.
- Verify service health separately after repair.

Validation:
- 51 health check tests passed.
- All 322 project tests passed.

Limitations:
- Baselines are manually configured.
- Historical baseline calculation is pending.
- Fresh metric verification is required before incident recovery.

### Stage 1 - Concurrency Comparison

Compared sequential processing, asyncio and multiprocessing.

| Workload | Approach | Execution Time |
|----------|----------|----------------|
| I/O - 100 logs | Sequential | 5.0322s |
| I/O - 100 logs | Asyncio | 0.0553s |
| CPU - 100000 logs | Sequential | 0.5621s |
| CPU - 100000 logs | Multiprocessing | 0.1938s |

Results:
- Asyncio achieved approximately 91x speedup.
- Multiprocessing achieved approximately 2.9x speedup.
- Sequential and multiprocessing fingerprints matched.

Design decision:
- Keep sequential processing for Stage 1.
- Consider asyncio for asynchronous I/O operations.
- Consider multiprocessing for CPU-heavy workloads.
- Avoid unnecessary concurrency complexity.

Limitations:
- Network waiting was simulated using asyncio.sleep.
- Results are from a single local benchmark.
- Real production throughput has not been measured.

Reproduce:
python -m eval.concurrency_benchmark
