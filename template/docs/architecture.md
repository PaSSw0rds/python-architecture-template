# Architecture

Business ownership comes first. Dependencies point inward inside each module:

```text
bootstrap -> modules/<business>/presentation -> application -> domain
          -> modules/<business>/infrastructure -> application -> domain
          -> shared
```

Business modules are mutually independent by default. Presentation and Infrastructure inside a module are independent. Bootstrap performs all concrete wiring and is the only composition root.

Architecture defines boundaries, not mandatory execution paths. A use case uses only the layers and collaborators it needs. An Application Service may perform simple logic directly; it does not require a Domain Service, Port, Repository, or Adapter by default.

Put an invariant on the Entity or Value Object that naturally owns it. Add a Domain Service only for a real domain rule with no natural object owner, and add a Port/Adapter only for a real technical boundary. Do not create an interface, base class, Service, Manager, Helper, or Adapter merely to fill the directory structure. Equally, do not accumulate distinct invariants or complex workflows in an Application Service just to avoid an appropriate abstraction.

Before adding an abstraction, ask whether it has an independent responsibility, whether a real business rule, technical boundary, lifecycle, or reuse need requires it, whether merging it into its caller would reduce maintainability, and whether an existing component already owns the behavior.

## Examples

- **Simple addition:** `AddNumbersService` can return `left + right`. With no domain invariant or external dependency, adding `AdditionService`, a Port, or an Adapter would add indirection only.
- **State constraint:** an order that can be cancelled only before shipment should enforce the rule on the `Order` Entity. The Application Service coordinates; it does not own or duplicate the invariant.
- **External storage:** persistence belongs behind an Application-owned Repository Port and an Infrastructure Adapter so database semantics remain outside Application and Domain.

The included `modules/task` feature is a deliberately multi-layer example, not a mandatory path for every module or feature. A business module creates only the layers it needs. `TaskTitle` owns its normalization, validation, and conflict key. The Repository Port is justified by the real requirement to atomically persist and reserve that key. Adapters must never implement this as a separate existence query followed by a save. The port states the workspace-and-key scope, the conflict exception, and that a failed call leaves no partial write.

## Module boundaries

Code with a clear business owner stays in that module. One module must not import another module's Domain, Application Service, Presentation, or Infrastructure implementation. If cross-module collaboration becomes necessary, first decide interface ownership and dependency direction, then record the decision in an ADR. This template intentionally provides no event bus or public-API framework in advance of that need.

Import Linter applies three levels of control: the package root exhaustively declares `bootstrap`, `modules`, and `shared`; `modules` exhaustively declares each mutually independent business module; and each declared business module enforces its actual internal layers. Adding a module or layer therefore requires an explicit architecture change rather than an unreviewed directory.

## Add a business module

1. Create `src/<package>/modules/<name>/` and only the layer packages that module needs.
2. In `pyproject.toml`, add `<name>` to the exhaustive `modules` layers contract. Add a module-internal layers contract when that module has more than one layer.
3. Put use-case code in that module. Add a Port and an Infrastructure Adapter only when the use case crosses a technical boundary such as storage, time, or a network service. Wire the concrete Adapter only in `bootstrap.py`.
4. Run `task architecture`, then `task check`.

Do not import another business module. Do not put the new code in `shared` unless it is domain-neutral and has no natural business owner.

## Shared Kernel

`shared` is reserved for concrete, domain-neutral foundations that are genuinely used across business modules. Similar-looking code is not sufficient reason to extract it. Code with Task, Storage, Identity, or another business meaning stays with that module.

Do not add generic `utils`, `helpers`, `managers`, `common`, base services, universal exceptions, or speculative lifecycle wrappers. Every Shared component must have a responsibility-revealing name, must not depend on a business module or its Infrastructure Adapter, and must be documented with the reason it cannot belong to an existing module. The empty package establishes the controlled boundary; it does not justify adding abstractions before a real requirement exists.

Domain stays synchronous. ContextVar values are reset with their tokens in `finally`. CreateTask's repository is process-scoped and owned by Bootstrap. That use case is one atomic call and does not open a connection or session, so Bootstrap does not wrap it in AsyncExitStack or TaskGroup. TaskGroup children acquire distinct database sessions and preserve cancellation propagation. Use AsyncExitStack only when managing real resources that require coordinated cleanup. Place it at the scope that owns those resources. Bootstrap coordinates application-lifetime resources.
