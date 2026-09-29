# Guide for maintainers

## Create a project

Review the selected immutable template tag and `copier.yml`. For formal project generation, pass both the canonical template Git URL and an explicit release tag; do not use the current directory or an unversioned branch as the template source:

```bash
uv tool run copier copy \
  --trust \
  --vcs-ref v1.0.0 \
  <canonical-template-git-url> \
  destination
cd destination
uv sync --locked
uv run python scripts/check.py
```

Replace the URL and tag with the reviewed canonical source and release. Copier records them as `_src_path` and `_commit` in `.copier-answers.yml`; keep that file under version control so future updates resolve the original template instead of the business repository. `--trust` authorizes template-defined unsafe features such as tasks; here it permits the post-generation `uv lock` command, so use it only after reviewing the pinned template version.

## Upgrade an existing project

Start from a clean, committed business repository. Review the target template tag, then run `uv tool run copier update --trust --vcs-ref vNEXT`. Run `uv run python scripts/check.py`. Resolve all unmerged entries or conflict markers before accepting the update, and review the resulting diff before committing it.

## Add an Application Service

Name it for one use case, place it under `application/services`, and give it only the collaborators that use case actually requires. Simple logic may stay in the Application Service. Prefer an Entity or Value Object for rules it naturally owns; add a Domain Service only for a meaningful rule with no such owner. Reuse an existing component when its responsibility matches. Do not add a Port, Repository, Adapter, interface, base class, Service, Manager, or Helper merely to complete a four-layer path.

Before extracting anything, ask whether it has an independent responsibility, represents a real business rule, technical boundary, resource lifecycle, or reuse need, and whether merging it into the caller would actually reduce maintainability. If complexity grows into distinct invariants or workflows, move them to the correct focused owner instead of leaving them in the Application Service. Add service tests before wiring any required dependencies in Bootstrap and exposing the use case through Presentation.

## Add a Port and Adapter

Add this pair only when the use case crosses a real technical boundary such as a database, external service, clock, or message broker. Define the smallest behavior-oriented Protocol under `application/ports` and put its implementation under `infrastructure`. The Adapter may import its Port and Domain types; Application must never import the Adapter. Wire the concrete implementation only in Bootstrap. State atomicity, ordering, error, and lifecycle guarantees in the Port contract. A use case with no external technical dependency needs neither a Port nor an Adapter.

## Add an asynchronous resource

Write down whether the resource is process-, request-, or operation-scoped and who closes it. Use an async context manager for request/operation resources. Bootstrap may use AsyncExitStack when it truly aggregates several acquired resources. Each TaskGroup child must acquire a distinct database Session/UoW, and cancellation must close it normally.

## Change architecture rules

Update the architecture document and ADR first. Modify both the exhaustive container contract and any forbidden contracts. Keep a positive generated-project check, a negative illegal-import test, and a negative undeclared-top-level-module test. A rule change is incomplete unless all three demonstrate the intended boundary.

## Publish a new template version

Run `uv run pytest`, inspect a freshly generated project, and exercise an upgrade from the previous tag in a disposable Git repository. Update documentation, commit the reviewed template, create an immutable semantic-version tag, and push the commit and tag through the normal review process. Never move an existing release tag.
