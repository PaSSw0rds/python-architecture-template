# ADR 0001: Clean Architecture with Ports and Adapters

Status: accepted

Use Domain, Application, Infrastructure, and Presentation layers, with Bootstrap as the composition root. Dependencies point inward. Protocol Ports are owned by Application and implemented by Infrastructure. This preserves framework independence without adding a DI container.

These layers define allowed responsibilities and dependencies, not a mandatory execution path. Each use case uses only the abstractions justified by its actual domain rules, technical boundaries, resource lifecycle, or reuse needs. Simple logic may remain in an Application Service; rules naturally owned by an Entity or Value Object stay in Domain; Ports and Adapters are introduced only for real technical boundaries. Empty relay abstractions are rejected, while genuine domain complexity must not be hidden in an oversized Application Service.
