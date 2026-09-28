# ADR 0002: Explicit asynchronous lifecycle

Status: accepted

Keep Domain synchronous. Use async Application Services for I/O orchestration. ContextVar values are scoped with token reset. TaskGroup children own mutable request resources and preserve cancellation. AsyncExitStack is introduced only for resources that actually require cleanup.

