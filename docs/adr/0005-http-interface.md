# ADR 0005: Optional FastAPI HTTP interface

Status: Accepted

## Context

Generated projects need a static frontend and APIs for people, services, and agents.
Existing async use cases, Pydantic schemas, and optional SQLAlchemy persistence
remain independently useful. Admin panels and user systems are not required.

## Decision

Use native Copier `interface=none|http`, defaulting to `none`. The HTTP variant
uses FastAPI and Uvicorn. `entrypoints` owns HTTP factory, static assets and lifespan;
Bootstrap remains the business composition root and sole settings loader. The
entrypoint injects a typed handler getter into Task Presentation's explicit router.
Routes reuse CreateTaskHandler and map its result to HTTP status codes. Domain and
Application remain framework-free. Static assets ship in the Python wheel.

## Consequences

Both persistence choices work with either interface. No frontend build or generic
route registry is needed. Existing v1.2.0 projects update to interface=none unless
HTTP is explicitly selected. HTTP needs additional runtime dependencies and full
transport, installation and lifecycle verification. Authentication, admin panels,
CORS and deployment configuration remain outside this feature.
