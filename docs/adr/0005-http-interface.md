# ADR 0005: Optional FastAPI HTTP interface

Status: Accepted; ownership refined by ADR 0006

## Context

Generated projects need a static frontend and APIs for people, services, and agents.
Existing async use cases, Pydantic schemas, and optional SQLAlchemy persistence
remain independently useful. Admin panels and user systems are not required.

## Decision

Use native Copier `interface=none|http`, defaulting to `none`. The HTTP variant
uses FastAPI and Uvicorn. HTTP owns factory, static assets, Controllers and protocol
mapping. Bootstrap owns composition and lifespan. Controllers call HTTP Application,
which calls the Task public Application Handler (see ADR 0006). Domain and
Application remain framework-free. Static assets ship in the Python wheel.

## Consequences

Both persistence choices work with either interface. No frontend build or generic
route registry is needed. Existing v1.2.0 projects update to interface=none unless
HTTP is explicitly selected. HTTP needs additional runtime dependencies and full
transport, installation and lifecycle verification. Authentication, admin panels,
CORS and deployment configuration remain outside this feature.
