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
task setup
task check
```

Add `-d persistence=sqlalchemy` to generate the SQLAlchemy persistence stack. That choice omits the in-memory adapter and tests the repository against SQLite. The default `none` keeps the in-memory adapter only.

Replace the URL and tag with the reviewed canonical source and release. Copier records them as `_src_path` and `_commit` in `.copier-answers.yml`; keep that file under version control so future updates resolve the original template instead of the business repository. `--trust` authorizes template-defined unsafe features such as tasks; here it permits the post-generation `uv lock` command, so use it only after reviewing the pinned template version.

## Upgrade an existing project

Start from a clean, committed business repository. Review the target template tag, then run `uv tool run copier update --trust --vcs-ref vNEXT`. Run `task check`. Resolve all unmerged entries, `.rej` files, or conflict markers before accepting the update, and review the resulting diff before committing it. `task check` delegates to `uv run python scripts/check.py`; that script remains the single complete quality-check workflow.

## Add an Application Service

Choose the owning business module first. Name the file and service for one use case, such as `modules/task/application/create_task.py`, and give it only the collaborators that use case actually requires. A module creates only the layers it needs. Simple logic may stay in the Application Service. Prefer an Entity or Value Object for rules it naturally owns; add a Domain Service only for a meaningful rule with no such owner. Reuse an existing component when its responsibility matches. Do not add a Port, Repository, Adapter, interface, base class, Service, Manager, or Helper merely to complete a four-layer path.

Before extracting anything, ask whether it has an independent responsibility, represents a real business rule, technical boundary, resource lifecycle, or reuse need, and whether merging it into the caller would actually reduce maintainability. If complexity grows into distinct invariants or workflows, move them to the correct focused owner instead of leaving them in the Application Service. Add service tests before wiring any required dependencies in Bootstrap and exposing the use case through Presentation.

## Add a Port and Adapter

Add this pair only when the use case crosses a real technical boundary such as a database, external service, clock, or message broker. Define the smallest behavior-oriented Protocol under `application/ports` and put its implementation under `infrastructure`. The Adapter may import its Port and Domain types; Application must never import the Adapter. Wire the concrete implementation only in Bootstrap. State atomicity, ordering, error, and lifecycle guarantees in the Port contract. A use case with no external technical dependency needs neither a Port nor an Adapter.

## Add an asynchronous resource

Write down whether the resource is process-, request-, or operation-scoped and who closes it. Use an async context manager for request/operation resources. Use AsyncExitStack only when managing real resources that require coordinated cleanup, and place it at the scope that owns those resources. Bootstrap coordinates application-lifetime resources. An Infrastructure Adapter may use AsyncExitStack for temporary resources it owns during one operation. Each TaskGroup child must acquire a distinct database Session/UoW, and cancellation must close it normally.

## Add settings

Put a value in the top-level `settings.py` only when it is genuinely application-wide. Otherwise add it to the owning module's `modules/<name>/config.py`, creating that file and its `config` layer in the module's layer contract only when the module has a real setting. Mount the module config on `AppSettings` in Bootstrap, write any module-over-global precedence as an explicit function there, and inject plain values. Never read the environment outside Bootstrap.

## Add an optional feature

Add a Copier question with `choices` and a deterministic default, then gate files with conditional file names and content with Jinja blocks. Keep the default variant identical in behavior. Extend the integration suite so both variants render, pass `task check`, and update from the previous released tags. See `docs/copier-guide.md`.

## Change architecture rules

Update the architecture document and ADR first. Modify the root, business-module, and module-internal exhaustive contracts plus any forbidden contracts. Keep positive generated-project checks and negative tests for cross-layer, cross-module, Shared-to-business, undeclared business modules, and undeclared top-level imports. A rule change is incomplete unless those tests demonstrate the intended boundaries.

Generated projects add a business module by following `template/docs/architecture.md.jinja`. Keep that procedure in the generated architecture document.

## Add to Shared

Do not start in Shared. First identify why the component has no natural business owner and why actual cross-business use requires one implementation. Similar code is not sufficient evidence. Use a responsibility-revealing name and document the ownership decision in the architecture guide or an ADR. Shared must remain independent of all business modules and their Infrastructure Adapters.

## Publish a new template version

Run `task check` and inspect freshly generated projects for every option value.
The daily suite keeps a version-independent base-to-next update scenario. Before
publishing, add or run a release-specific compatibility check from the applicable
immutable release to the candidate version in a disposable Git repository; choose
its cases from that release's compatibility promise rather than accumulating every
historical pair in the daily suite. Update the version in the root `pyproject.toml`
and keep the documentation consistent. After the reviewed commit reaches `main`
and CI succeeds, the release workflow creates the matching immutable stable tag
without rerunning the test suite. It never moves an existing release tag.

See `docs/copier-guide.md` for Copier-native configuration decisions, validation,
provenance, trusted execution, and update compatibility.

## HTTP generation and compatibility

Use `-d interface=http` for the FastAPI/static-page variant. Test both persistence
choices with and without HTTP. Validate conditional dependencies, static assets in
the wheel, real HTTP startup, and business request success/conflict/validation.
For 1.3.0, update disposable projects from immutable v1.2.0 both with the default
`interface=none` and with explicit `interface=http`; preserve business changes and
Copier provenance. No filesystem migration is needed.

For candidate 1.4.0, verify fresh copies of all four interface/persistence choices
and upgrades from immutable v1.3.0, including customized retired paths. Native
Copier version-gated migrations preserve these files for explicit review. Include
`migrations/` when building a temporary working-tree source. Verify wheel assets,
HTTP startup/shutdown and browser interactions before acceptance.
