# ADR 0001: Clean Architecture with Ports and Adapters

Status: accepted

Use Module First business ownership with Domain, Application, Infrastructure, and Presentation layers inside each module, and Bootstrap as the composition root. Dependencies point inward. Protocol Ports are owned by a module's Application layer and implemented by its Infrastructure layer. Business modules are mutually independent by default. This preserves framework independence without adding a DI container.

These layers define allowed responsibilities and dependencies, not a mandatory execution path. Each use case uses only the abstractions justified by its actual domain rules, technical boundaries, resource lifecycle, or reuse needs. Simple logic may remain in an Application Service; rules naturally owned by an Entity or Value Object stay in Domain; Ports and Adapters are introduced only for real technical boundaries. Empty relay abstractions are rejected, while genuine domain complexity must not be hidden in an oversized Application Service.

The top-level Shared Kernel is reserved for explicitly justified, domain-neutral cross-business foundations. It may not depend on business modules and is not a home for generic utilities or speculative abstractions.
