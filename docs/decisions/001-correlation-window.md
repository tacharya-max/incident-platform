# ADR 001 - Correlation Window

## Problem

Related alerts must be grouped without joining
unrelated incidents.

## Options

- Fixed time window
- Growing time window

## Decision

Use a fixed five-minute window by default.
Keep the growing window configurable.

## Reason

Fixed windows are simple and predictable.
Growing windows help with longer incidents but
may group unrelated failures.

## Limitation

The best window requires dataset-level evaluation.
