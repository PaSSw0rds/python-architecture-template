# Development constraints

## Copier ownership

This business project is managed by Copier. Keep `.copier-answers.yml` under
version control and do not casually edit its `_src_path` or `_commit` provenance
metadata. Template features and template-maintainer policy belong in the template
repository; business agents should focus on this project's behavior and use
`task check` for complete validation.

## Dependencies

- Organize business code under `modules/<business>`; do not return to global layer buckets.
- A module's Domain imports only its own Domain and explicitly approved foundations, and remains synchronous and technology-free.
- A module's Application imports its own Domain only. It owns use cases and Protocol Ports.
- A module's Presentation imports its own Application only.
- A module's Infrastructure may import its own Application and Domain.
- Business modules are mutually independent by default. Record interface ownership and dependency direction in an ADR before allowing cross-module collaboration.
- Shared is domain-neutral, has responsibility-revealing names, and never imports business modules or their Infrastructure Adapters. Similar code alone does not justify moving it to Shared.
- Do not create Shared Utils, Helpers, Managers, Common modules, base services, universal exception systems, or speculative resource wrappers.
- Bootstrap is the only module that assembles all layers. The object it returns exposes use-case handlers. Concrete adapters stay inside Bootstrap.
- Presentation and Infrastructure never import one another.

Run `task architecture` after changing package structure. New top-level areas, business modules, and module layers must be added to the architecture decision and exhaustive contracts deliberately. The steps for adding a module are in `docs/architecture.md`. Document why every new Shared component cannot belong to an existing business module.

## Configuration

- Put a setting in top-level `settings.py` only when it is application-wide. Put module-owned settings in `modules/<name>/config.py` as a plain Pydantic model, and declare the `config` layer in that module's contract when you create it.
- Bootstrap's `AppSettings` is the only `BaseSettings` class and the only place that reads the environment. Do not import `pydantic_settings` or `settings` from business modules, and do not add a settings singleton or `get_settings()`.
- Inject plain values or config models from Bootstrap. Domain and Application receive plain values only.
- Write module-over-global precedence explicitly per field in Bootstrap; do not deep-merge settings.
- Keep Pydantic in Presentation schemas, settings, and module config. Domain and Application stay free of Pydantic{% if persistence == 'sqlalchemy' %} and SQLAlchemy{% endif %}.

## Services

- Architecture defines boundaries, not mandatory execution paths. Use only the layers and collaborators that a use case actually needs.
- Name each Application Service after its business use case.
- Simple business logic may remain in the Application Service when it does not express a domain invariant and has no technical dependency.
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
- Use AsyncExitStack only when managing real resources that require coordinated cleanup. Place it at the scope that owns those resources. Bootstrap coordinates application-lifetime resources.
- Ports must document lifecycle and atomicity guarantees that Adapters are required to implement.

{% if interface == 'http' %}
## HTTP

- `entrypoints` owns process transport wiring and lifespan, not business composition.
- Task HTTP routes belong to Task Presentation; inject handlers without importing Bootstrap.
- Keep FastAPI and Uvicorn out of Domain and Application.
- Serve static assets from the package; preserve installation and wheel support.
{% endif %}
