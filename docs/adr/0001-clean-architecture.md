# ADR 0001: Clean Architecture with Ports and Adapters

Status: accepted

Use Domain, Application, Infrastructure, and Presentation layers, with Bootstrap as the composition root. Dependencies point inward. Protocol Ports are owned by Application and implemented by Infrastructure. This preserves framework independence without adding a DI container.

