# Copier guide for template maintainers

This is the project's decision guide for Coding Agents that maintain the template.
Use Copier's upstream documentation for exhaustive API details.

## Ownership boundaries

`copier.yml` owns questions, rendering settings, lifecycle behavior, trusted tasks,
migrations, and user messages. `template/` owns the files and directories rendered
into a business project. Template-maintenance instructions belong in the repository
root; generated `AGENTS.md` contains only business-development rules.

## Native configuration choices

- **Questions** collect persisted project decisions. Defaults reduce friction and
  support `--defaults`; they may derive a suggested value from an earlier answer.
- **Validator** rejects an answer by rendering an error message. It validates both
  prompts and `--data`; it must not silently normalize explicit input.
- **Choices** constrain an answer to a small known set. Keep all choice values the
  same type.
- **When** conditionally asks a question. Use it only when the answer is genuinely
  irrelevant in the other branch, and provide deterministic defaults where needed.

## Template file suffix

`_templates_suffix: ".jinja"` renders file contents only when the source file has
that suffix, then removes it from the generated filename. Use `bootstrap.py.jinja`
for Python templates and the corresponding suffix for templated documentation,
configuration, and tests. Static files keep their original names and are copied
without rendering. Keep the `.jinja` suffix outside conditional filename blocks.
Generated Python files remain ordinary `.py` files; run Python checks and unit
tests against generated projects rather than template source. Configure the IDE
to associate `*.jinja` with Jinja templates.

## Optional features

`persistence` (`none` | `sqlalchemy`, default `none`) is the first optional
feature. Keep optional behavior on native mechanisms:

- **Conditional files** use a Jinja expression as the whole file name, for example
  `{% if persistence == 'sqlalchemy' %}orm.py{% endif %}.jinja` for a rendered file.
  Copier skips any path whose rendered part is empty.
- **Conditional content** (dependencies, import contracts, Bootstrap wiring) uses
  `{%- if persistence == 'sqlalchemy' %}` blocks. Check both
  variants with `ruff format --check`; whitespace control easily removes a blank
  line that import sorting requires.
- **New answers on update** need no migration. A project generated from v1.0.x has
  no `persistence` answer; `copier update --defaults` records the default, an
  interactive update prompts, and `-d persistence=sqlalchemy` switches the
  project to the SQLAlchemy stack during the update. `StrictUndefined` stays on:
  every new question must have a deterministic default.

The integration suite renders both variants and runs a real update from each
released tag to the working tree for both choices.

Use `_tasks` for commands that follow normal copy or update rendering. Use
`_migrations` only for version-bound before/after transformations needed to move an
existing generated project between released template shapes. Both execute trusted
code and require review.

Use `_message_after_copy` for concise first-use instructions and
`_message_after_update` for diff, conflict, and validation reminders. A message is
guidance, not proof that downstream checks passed.

`_envops` configures the Jinja environment for configuration and template
rendering. This template uses `jinja2.StrictUndefined` so missing data fails at the
point of use. Do not disable it to hide an incompatibility; add a valid default or
correct the template context instead.

`_exclude` removes matching template paths from every rendered result. This
template sets it explicitly: `_subdirectory: template` disables Copier's default
exclusions, so bytecode, caches, and VCS junk must stay in that list.
`_skip_if_exists` allows a generated path to be created initially but preserves an
existing destination file during later rendering/update scenarios. Use either only
when ownership is explicit.

Migrations and tasks run with the generated project as their working directory.
The migration command receives the template checkout through `_copier_conf.src_path`,
so it does not depend on the operator's current directory. A non-zero task or
migration exit aborts the Copier operation.

## Provenance and releases

Generated `.copier-answers.yml` is versioned. `_src_path` records the template
source and `_commit` records the selected Git revision so Copier can reconstruct
the previous template during update. Business development must not rewrite these
values to point at the generated project.

Create production projects from a reviewed immutable Git tag:

```bash
uv tool run copier copy --trust --vcs-ref v1.0.0 TEMPLATE_URL destination
```

Upgrade a clean, committed project with a reviewed newer tag:

```bash
uv tool run copier update --trust --vcs-ref vNEXT
```

`--trust` authorizes template-defined code execution, including `_tasks` and
`_migrations`. Use it only for an inspected source and immutable revision; it does
not make arbitrary templates safe.

## Validation workflow

Run `task check` in the template repository. Then create a disposable Git-backed
template with release tags, render default and non-default projects through the
real Copier CLI, and exercise an update from the previous release while preserving
a committed business change. In the generated project run `task --list`,
`task setup`, and `task check`. Confirm provenance, lifecycle messages, strict
undefined failures, validators, Git diff, conflict markers, and `.rej` files.

Version `v1.0.0` is the first supported release baseline. Do not use pre-release
`v0.x` commits or tags as Copier update sources. The update tests archive the real
`v1.0.0` and `v1.0.1` tags from this repository, so a checkout used for
verification (including CI) must fetch tags.

## Candidate 1.4.0 path retirement

`_migrations` runs `migrations/v1_4.py` only when an update crosses 1.4.0, in the
before stage. The command uses `_copier_python`, Copier's own interpreter, so
Jinja and YAML dependencies come from Copier's environment. The script compares
retired files against rendered immutable v1.3.0 content. Customized files are
preserved byte-for-byte under `.template-upgrade-review/`; generated caches are
ignored. The generated check script blocks while review files remain. Port each
customization into the new owner, then remove its reviewed backup. Same-path
conflicts remain governed by Copier's normal merge and check policy.

Include `migrations/` in disposable working-tree source repositories and release
archives. Test old projects after running their complete checks as well as fresh
copies, so generated caches do not falsely trigger upgrade review.


## Docker option

`docker` is a native boolean question, shown only for `interface=http`, defaulting
to false. A validator rejects enabling it without HTTP. Conditional filenames
produce Dockerfile and .dockerignore; no hook is needed. The image invokes
Bootstrap with `--host 0.0.0.0`, keeping local startup on loopback by default.
