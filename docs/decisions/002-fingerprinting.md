# ADR 002 - Event Fingerprinting

## Problem

Dynamic IDs and numbers create different messages
for the same problem.

## Options

- Regex-based normalization
- Drain3 template mining

## Decision

Use improved Regex normalization with SHA256.

## Reason

Improved Regex produced seven expected patterns
from ten sample logs without an external dependency.

## Limitation

The comparison uses a small synthetic sample.
More log formats require further evaluation.
