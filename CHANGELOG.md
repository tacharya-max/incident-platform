# Changelog

## [Unreleased] - Stage 1

### Added

- Common event models and parsers
- Generator-based event reading
- Invalid event quarantine
- UTC timestamp normalization
- Clock skew detection and correction
- Text and numeric severity mapping
- Regex and SHA256 fingerprinting
- Fixed and growing correlation windows
- Incident state machine and status history
- Simulator repair actions
- Fixed and baseline-based health checks
- Simulated approval and recovery verification
- End-to-end incident lifecycle tests
- Concurrency benchmark
- Stage 1 validation report

### Improved

- HTTP status code preservation in fingerprints
- Invalid input and edge case handling
- Event ordering independence
- Recovery verification after repair

### Validation

- 344 automated tests passed locally
- Ruff linting and formatting checks passed
- Four technical approach comparisons completed

## [Unreleased] - Stage 0

### Added

- Initial project structure and repository setup
- Simulated payment and order services
- Structured JSON log generation with UTC timestamps
- Log validation with nine unit tests
- Dependency map for eight services
- GitHub Actions CI workflow
- Ruff linting and formatting checks
- Project README and architecture documentation
- Environment configuration template
