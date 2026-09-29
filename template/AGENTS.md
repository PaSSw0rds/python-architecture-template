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

- Architecture defines boundaries, not mandatory execution paths. Use only the layers and collaborators that a use case actually needs.
- Name each Application Service after its business use case.
- Simple business logic may remain in the Application Service when it does not express a reusable domain invariant and has no technical dependency.
- Put rules that naturally belong to an Entity or Value Object there. Add a Domain Service only for a concrete domain rule that does not naturally belong to either.
- An Application Service does not need a Port or Repository unless it crosses a technical boundary. Without an external dependency, do not create an Infrastructure Adapter.
- Do not introduce an interface, base class, Service, Manager, Helper, Adapter, wrapper, or layer solely to fill the directory structure. Before adding an abstraction, ask:
  1. Does it have one independent, explicit responsibility?
  2. Does a real business rule, technical boundary, resource lifecycle, or reuse need require it?
  3. Would merging it into its caller make the code less maintainable?
  4. Does an existing component already own the responsibility?
- Do not use these rules to accumulate distinct invariants or complex workflows in an Application Service. Move behavior to the appropriate Domain object or focused collaborator when its responsibility becomes independently meaningful.

## Async resources

- ContextVar scopes must reset the token in `finally`.
- A TaskGroup child owns its database Session/UoW; never share one across tasks.
- Preserve cancellation propagation.
- Use AsyncExitStack only in Bootstrap and only when real resources require cleanup.
- Ports must document lifecycle and atomicity guarantees that Adapters are required to implement.
