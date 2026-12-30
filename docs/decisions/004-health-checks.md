# ADR 004 - Health Verification

## Problem

A successful repair does not guarantee recovery.

## Options

- Fixed health thresholds
- Baseline-based health thresholds

## Decision

Support both approaches.
Use fixed thresholds in the current recovery flow.

## Reason

Fixed thresholds are simple to configure.
Baseline checks detect deviations from normal behavior.

## Limitation

Baselines are manually supplied.
Trusted metric collection and historical baseline
calculation are pending.
