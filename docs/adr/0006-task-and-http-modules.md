# ADR 0006: Self-contained Task and explicit HTTP collaboration

Status: Accepted for candidate 1.4.0

Task's former Service already owns the complete use case. Its Presentation Handler
adds protocol concerns and repetitive forwarding; the top-level HTTP entrypoint
mixes transport registration and resource composition.

Expose `CreateTaskHandler.handle(CreateTaskCommand) -> CreatedTask` from Task
Application, retaining its workflow directly and removing Task Presentation.
HTTP Application calls only the public Task Application package and returns plain
outcomes containing the original DTO. HTTP Controllers own Pydantic validation,
request context and serialization. HTTP Infrastructure registers Controllers and
static assets. Bootstrap injects lifecycle and use cases. Task remains usable with
no web dependencies. This is the approved directional cross-module collaboration;
no event bus, general public API framework or empty page Service is introduced.

Import Linter enforces the public entry, prohibits Task internals and reverse
imports, and explicitly permits HTTP Infrastructure to register Presentation.

Python callers must migrate from Service.execute or Presentation.handle(payload,
request_id) to Application Handler.handle(command). HTTP behavior remains stable.
Copier's native version-gated before migration preserves customized retired files
under .template-upgrade-review, making required porting visible and blocking checks
until resolved. Same-path customizations remain subject to Copier's standard merge.
The immutable v1.3.0 tag is the update baseline; candidate 1.4.0 is not published
by this change.
