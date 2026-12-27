# Language checks

Read the repo's manifests, lockfiles and CI before selecting commands. These examples are candidates, not a mandatory toolchain. Do not auto-fix or install anything during an audit. Record actual exit results and versions; a command that needs missing dependencies is unrun or blocked. Use the project's runtime/lock, never upgrade just to run an audit.

## R

- Distinguish packages (DESCRIPTION, NAMESPACE, R/, tests/) from scripts, Shiny, and analysis projects. Honor DESCRIPTION's R/dependency floor, renv and CI versions. Use rig if multiple Rs are installed.
- Inspect exported API, roxygen/NAMESPACE consistency, tidy evaluation, vector recycling/NA and zero-length behavior, data-frame classes, stable error/warning classes and resource cleanup. Favor existing r-lib conventions, e.g. cli/rlang, lifecycle and withr when already appropriate. Avoid making tidyverse a universal dependency.
- If configured and installed: `air format --check .`, `jarl check .` (verify the repo's actual CLI flags or scripts), existing lint or test commands. Prefer read-only format checks.
- Run a focused testthat subset through the existing test entry point, then the full development suite where needed. Check conditional skip paths (including NOT_CRAN). For a package release-level audit, build a tarball and run R CMD check on that artifact in scratch. Do not equate devtools::test() with shipping checks, or CRAN subset with full tests. Report ERROR/WARNING/NOTE separately and whether a NOTE is expected. rOpenSci pkgcheck is optional and oriented toward its own submission standards.
- When inspecting scientific workflows, check units, missingness, numerical tolerance, data leakage, and known-answer/negative controls. Preserve no-network/no-provider fixtures. Optional mutation tests on pure functions can be valuable; compare raw outcomes rather than one aggregate percentage.

Primary guidance: [R packages](https://r-pkgs.org/testing-design.html), [tidyverse style](https://style.tidyverse.org/), [testthat](https://testthat.r-lib.org/), [Writing R Extensions](https://cran.r-project.org/doc/manuals/r-release/R-exts.html).

## Python

- Read pyproject.toml, lock, supported interpreter versions and markers. Use existing uv/venv or the repository's environment manager; avoid global pip and silent dependency synchronization. Run configured Ruff lint/format check, type checker if configured, and pytest with the actual project's markers. With uv, use a pre-existing resolved environment and `uv run --no-sync` where appropriate; if missing, report blocked.
- Examine public types/runtime validation, explicit resource lifetimes, sync/async boundaries, retries/idempotency, import layering, and package entry points. A source checkout passing pytest does not prove a built wheel works: verify the installed artifact for release-level checks in a permitted scratch environment.
- Inspect skipped backend tests and optional dependency coverage. Use deterministic fakes at external boundaries; useful property tests (Hypothesis if installed/configured) exercise invariants and counterexamples, not arbitrary random assertions.
- Import-linter, mutmut, mypy and other tools are optional, not default dependencies.

Primary guidance: [Python Packaging User Guide](https://packaging.python.org/), [pytest](https://docs.pytest.org/), [Ruff](https://docs.astral.sh/ruff/), [Hypothesis](https://hypothesis.readthedocs.io/).

## JavaScript / TypeScript

- Respect packageManager, engines, workspace boundaries and lockfiles. Inspect npm/pnpm/yarn scripts; run configured checks using the already installed dependency tree. Do not run an install or an npx command that might download tools without permission.
- Verify type checking separately from bundling. If TypeScript is locally installed and the project config supports it, run the repo's typecheck script or its local tsc --noEmit. Also run production build and behavioral tests separately; a transpiler can emit reproducible JavaScript while type checking fails.
- Examine component identity/state, explicit contracts across server/client or R/Python/JS boundaries, accessibility where relevant, failure/cancellation, malformed or partial payloads, and stable trace ordering. Use real rendered behavior or synthetic contract fixtures rather than brittle snapshots of internal markup.
- Typed ESLint, Knip and Stryker can help when locally available and justified; unused exports may be runtime entry points, and mutation output needs review.

Primary guidance: [TypeScript compiler options](https://www.typescriptlang.org/tsconfig/), [Testing Library guiding principles](https://testing-library.com/docs/guiding-principles/), [Stryker](https://stryker-mutator.io/docs/).

## Cross-language and CI

Test the seams actually used by callers: e.g. a two-step synthetic trace from an R/Python producer rendered in a React client, with a missing optional field, stable identity and ordering, and a deliberate identity swap that must fail. Choose fixture schemas from the project, not invented production data.

Inspect CI's installed artifact, environment matrix, changed-file filters, timeouts, required check names and failure propagation. For native GitHub stacks, keep meaningful checks on each layer and full verification on standalone/boundary/unknown cases. A queued hosted run, successful local fixture, and enforced required status are different observations. Don't change CI in an audit. Review [GitHub's stack CI guidance](https://docs.github.com/en/pull-requests/how-tos/merge-and-close-pull-requests/optimizing-ci-for-stacked-pull-requests) when needed.
