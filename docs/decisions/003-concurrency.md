# ADR 003 - Concurrency

## Problem

Event processing should remain efficient without
unnecessary complexity.

## Options

- Sequential processing
- Asyncio
- Multiprocessing

## Decision

Keep sequential processing for Stage 1.

## Reason

Sequential fingerprinting processed 100000 messages
in approximately 0.56 seconds.

Asyncio performed better for simulated I/O waiting.
Multiprocessing performed better for CPU processing.

## Limitation

Real production throughput has not been measured.
