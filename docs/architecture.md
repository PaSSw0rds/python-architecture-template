# Architecture

## Dependency rule

Generated projects contain five controlled top-level modules beneath one package:

```text
bootstrap -> presentation -> application -> domain
          -> infrastructure -> application -> domain
```

The arrows indicate allowed dependencies, not required imports. Domain depends only on Domain. Application depends only on Domain. Presentation depends only on Application. Infrastructure may depend on Application and Domain. Bootstrap is the composition root and may import every layer. Presentation and Infrastructure are independent adapters.

Import Linter enforces the complete package layout with a container-based exhaustive layers contract. Additional forbidden contracts remove dependencies that the broad layer ordering would otherwise allow, such as Presentation importing Domain directly.

## Service boundaries

An Application Service is named for one business use case and coordinates Ports and Domain behavior. A Domain Service contains a specific business rule that does not naturally belong to one entity or value object. Neither is a generic bucket for reusable functions.

CreateTask uses a domain title-conflict rule to derive a uniqueness key. The Repository Port accepts that key in an atomic create operation. This keeps the rule technical-free while requiring every Adapter to prevent time-of-check/time-of-use races.

## Async lifecycle

Domain code is synchronous. Application Services may be asynchronous because Ports represent I/O.

- A ContextVar stores lightweight request context only. Every `set()` token is reset in `finally`, including exceptions and cancellation.
- AsyncExitStack belongs in Bootstrap only when multiple resources have real acquire/close behavior. It is not a ceremonial requirement.
- TaskGroup is for bounded, structurally related concurrency. Cancellation propagates. Each child acquires and closes its own database Session or Unit of Work; mutable sessions are never shared across tasks.
- Process-lived resources are opened by Bootstrap and closed during application shutdown. Request-lived resources are created within the request scope.

## Template boundary

`template/` is the Copier source. Files outside it document and test the template itself. Rendered projects are standalone and contain no runtime dependency on the template repository.

