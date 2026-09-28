# Architecture

Dependencies point inward:

```text
bootstrap -> presentation -> application -> domain
          -> infrastructure -> application -> domain
```

Presentation and Infrastructure are independent. Bootstrap performs all concrete wiring.

CreateTask derives its title uniqueness key with a pure Domain Service. The Application Service passes the Task and key to the Repository Port's atomic create operation. Adapters must never implement this as a separate existence query followed by a save.

Domain stays synchronous. ContextVar values are reset with their tokens in `finally`. TaskGroup children acquire distinct database sessions and preserve cancellation propagation. AsyncExitStack is used by Bootstrap only when real resources have async cleanup behavior.

