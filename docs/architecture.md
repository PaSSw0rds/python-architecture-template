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

Architecture defines boundaries, not mandatory execution paths. A use case may use only Application and Domain code; it does not have to pass through every layer. Add an abstraction because it owns a real responsibility, not because a directory exists for it.

An Application Service is named for one business use case. It may directly perform simple logic. It coordinates Domain behavior and Ports only when those collaborators are required. A Domain Service contains a specific business rule that does not naturally belong to one Entity or Value Object. Rules that do belong to an Entity or Value Object stay there. Neither service type is a generic bucket for reusable functions.

Before adding an interface, base class, Service, Manager, Helper, Port, or Adapter, answer:

1. Does it have an independent and explicit responsibility?
2. Is it required by a real business rule, technical boundary, resource lifecycle, or established reuse need?
3. Would deleting it and merging its behavior into the caller reduce maintainability?
4. Is there already a component whose responsibility matches?

If the answers do not justify separation, keep the logic with its current owner. Conversely, do not use simplicity as an excuse to put multiple domain invariants or a complex workflow into one Application Service; extract behavior when it gains a distinct owner or reason to change.

## Examples: choose the smallest honest path

### Simple addition

An `AddNumbersService` may validate its input and return `left + right` directly. There is no domain invariant, external technology, lifecycle, or independent reuse need, so an `AdditionService` Domain Service, `CalculatorPort`, and `LocalCalculatorAdapter` would only relay the call. Do not create them.

### State-constrained behavior

An order that may be cancelled only before shipment should enforce `order.cancel()` on the `Order` Entity. The state transition and invariant belong to that Entity. The Application Service coordinates the use case but must not duplicate the rule. Use a Domain Service only when a genuine rule spans multiple Domain objects and has no natural Entity or Value Object owner.

### External storage

Saving an order crosses a technical boundary. Application owns a behavior-oriented `OrderRepository` Port; Infrastructure implements it for the selected database; Bootstrap wires the implementation. The Port exists to isolate storage semantics and failures, not to make a simple use case look layered. If no external storage or service is called, no Adapter is needed.

The included `CreateTask` feature is deliberately a multi-layer example, not a required blueprint for every feature. `TaskTitle` owns normalization, validation, and its conflict key because those rules naturally belong to the Value Object. The Repository Port exists because atomic persistence and title reservation are real external-storage concerns. Adapters must not implement that operation as a separate existence query followed by a save, which would introduce a time-of-check/time-of-use race.

## Async lifecycle

Domain code is synchronous. Application Services may be asynchronous because Ports represent I/O.

- A ContextVar stores lightweight request context only. Every `set()` token is reset in `finally`, including exceptions and cancellation.
- AsyncExitStack belongs in Bootstrap only when multiple resources have real acquire/close behavior. It is not a ceremonial requirement.
- TaskGroup is for bounded, structurally related concurrency. Cancellation propagates. Each child acquires and closes its own database Session or Unit of Work; mutable sessions are never shared across tasks.
- Process-lived resources are opened by Bootstrap and closed during application shutdown. Request-lived resources are created within the request scope.

## Template boundary

`template/` is the Copier source. Files outside it document and test the template itself. Rendered projects are standalone and contain no runtime dependency on the template repository.
