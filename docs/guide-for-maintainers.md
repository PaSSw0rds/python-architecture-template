# Guide for maintainers

## Create a project

Review the selected template tag and `copier.yml`, then run:

```bash
uv tool run copier copy --trust --vcs-ref v1.0.0 TEMPLATE_GIT_URL destination
cd destination
uv sync --locked
uv run python scripts/check.py
```

`--trust` authorizes template tasks; here it permits the post-generation `uv lock` command.

## Upgrade an existing project

Start from a clean, committed business repository. Review the target template tag, then run `uv tool run copier update --trust --vcs-ref vNEXT`. Run `uv run python scripts/check.py`. Resolve all unmerged entries or conflict markers before accepting the update, and review the resulting diff before committing it.

## Add an Application Service

Name it for one use case, place it under `application/services`, and give it only the Ports and Domain collaborators required by that use case. Reuse an existing service when it already owns the behavior. Add service tests before wiring it in Bootstrap and exposing it through Presentation.

## Add a Port and Adapter

Define the smallest behavior-oriented Protocol under `application/ports`. Put the implementation under `infrastructure`. The Adapter may import its Port and Domain types; Application must never import the Adapter. Wire the concrete implementation only in Bootstrap. State atomicity, ordering, error, and lifecycle guarantees in the Port contract.

## Add an asynchronous resource

Write down whether the resource is process-, request-, or operation-scoped and who closes it. Use an async context manager for request/operation resources. Bootstrap may use AsyncExitStack when it truly aggregates several acquired resources. Each TaskGroup child must acquire a distinct database Session/UoW, and cancellation must close it normally.

## Change architecture rules

Update the architecture document and ADR first. Modify both the exhaustive container contract and any forbidden contracts. Keep a positive generated-project check, a negative illegal-import test, and a negative undeclared-top-level-module test. A rule change is incomplete unless all three demonstrate the intended boundary.

## Publish a new template version

Run `uv run pytest`, inspect a freshly generated project, and exercise an upgrade from the previous tag in a disposable Git repository. Update documentation, commit the reviewed template, create an immutable semantic-version tag, and push the commit and tag through the normal review process. Never move an existing release tag.

