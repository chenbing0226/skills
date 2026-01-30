# Incident Triage

## First 5 minutes

- Confirm impact: scope, severity, affected systems.
- Identify recent deploys, feature flags, or config changes.
- Gather logs, metrics, and traces for the failing path.

## Stabilize

- Apply safe mitigations (rate limit, feature rollback).
- Document current hypotheses and evidence.
- Notify stakeholders and update status channel.

## Diagnose

- Reproduce locally or in staging if possible.
- Inspect time-series signals around the failure window.
- Record root cause candidates for follow-up.
