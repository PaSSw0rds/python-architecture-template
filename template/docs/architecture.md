# Architecture

Dependencies point inward:

```text
bootstrap -> presentation -> application -> domain
          -> infrastructure -> application -> domain
```

Presentation and Infrastructure are independent. Bootstrap performs all concrete wiring.

Architecture defines boundaries, not mandatory execution paths. A use case uses only the layers and collaborators it needs. An Application Service may perform simple logic directly; it does not require a Domain Service, Port, Repository, or Adapter by default.

Put an invariant on the Entity or Value Object that naturally owns it. Add a Domain Service only for a real domain rule with no natural object owner, and add a Port/Adapter only for a real technical boundary. Do not create an interface, base class, Service, Manager, Helper, or Adapter merely to fill the directory structure. Equally, do not accumulate distinct invariants or complex workflows in an Application Service just to avoid an appropriate abstraction.

Before adding an abstraction, ask whether it has an independent responsibility, whether a real business rule, technical boundary, lifecycle, or reuse need requires it, whether merging it into its caller would reduce maintainability, and whether an existing component already owns the behavior.

## Examples

- **Simple addition:** `AddNumbersService` can return `left + right`. With no domain invariant or external dependency, adding `AdditionService`, a Port, or an Adapter would add indirection only.
- **State constraint:** an order that can be cancelled only before shipment should enforce the rule on the `Order` Entity. The Application Service coordinates; it does not own or duplicate the invariant.
- **External storage:** persistence belongs behind an Application-owned Repository Port and an Infrastructure Adapter so database semantics remain outside Application and Domain.

The included `CreateTask` feature is a deliberately multi-layer example, not a mandatory path for every feature. `TaskTitle` owns its normalization, validation, and conflict key. The Repository Port is justified by the real requirement to atomically persist and reserve that key. Adapters must never implement this as a separate existence query followed by a save.

Domain stays synchronous. ContextVar values are reset with their tokens in `finally`. TaskGroup children acquire distinct database sessions and preserve cancellation propagation. AsyncExitStack is used by Bootstrap only when real resources have async cleanup behavior.
