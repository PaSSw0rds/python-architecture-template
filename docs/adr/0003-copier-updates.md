# ADR 0003: Git-versioned Copier updates

Status: accepted

Publish immutable Git tags. Generated projects retain `.copier-answers.yml` and update from a reviewed tag with `--trust`. A trusted Copier task runs `uv lock` after copy and update. Validation rejects unresolved merge state and conflict markers.

