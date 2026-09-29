# Template maintenance guidance

This repository maintains a Copier template. Rules in this file apply to template
maintenance; generated projects have their own business-development guidance.

## Copier Native First

Before adding or changing template behavior, check whether Copier already provides
the required mechanism. Prefer native questions, validators, choices, `when`,
tasks, migrations, lifecycle messages, environment options, exclusions, and update
metadata over custom Python or shell frameworks. Do not introduce complex Copier
configuration merely to use a feature: choose the simplest clear, testable design.

Keep `copier.yml`, `template/`, documentation, and integration tests consistent.
Preserve `.copier-answers.yml` provenance and upgrades from released tags. Treat
tasks and migrations as trusted code, and never weaken validation, architecture
contracts, or update checks to make a failing change pass.

Use `task check` for complete template verification. Exercise both a fresh copy and
an update from the previous immutable release tag before publishing a new release.
Do not edit business repositories while maintaining this template.
