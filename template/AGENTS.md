# Development constraints

## Dependencies

- Domain imports Domain only and remains synchronous and technology-free.
- Application imports Domain only. It owns use cases and Protocol Ports.
- Presentation imports Application only.
- Infrastructure may import Application and Domain.
- Bootstrap is the only module that assembles all layers.
- Presentation and Infrastructure never import one another.

Run `uv run lint-imports` after changing package structure. New top-level package modules must be added to the architecture decision and exhaustive contract deliberately.

## Services

- Name each Application Service after its business use case.
- A Domain Service must implement a concrete, explainable domain rule.
- Before adding a service, check whether an existing service already owns the responsibility.
- Do not create generic Manager, Helper, BaseService, or God Service abstractions.
- Do not introduce an interface, base class, wrapper, or layer that has no real behavior, caller, or lifecycle purpose.

## Async resources

- ContextVar scopes must reset the token in `finally`.
- A TaskGroup child owns its database Session/UoW; never share one across tasks.
- Preserve cancellation propagation.
- Use AsyncExitStack only in Bootstrap and only when real resources require cleanup.
- Ports must document lifecycle and atomicity guarantees that Adapters are required to implement.

