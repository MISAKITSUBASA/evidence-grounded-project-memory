# litestar-org/litestar — pilot window (100 events)

Window: seq 1322–1421, 2026-05-10T00:20:05Z → 2026-05-17T12:49:12Z.
Checkpoints (a question asked at a checkpoint may only use events up to and including that seq):
- checkpoint 1: as_of `2026-05-11T21:05:27Z` (after seq 1371, `pr:4759:review_comment:3222142071`)
- checkpoint 2: as_of `2026-05-17T12:49:12Z` (after seq 1421, `pr:4774:merged`)

Authority: 4 commit on main · 3 merged PR · 2 maintainer comment/review · 1 other. Bot comments removed.
Links: PR/issue N is https://github.com/litestar-org/litestar/issues/N (GitHub redirects PRs).

### seq 1322 · `pr:4760:opened`

- time: 2026-05-10T00:20:05Z  ·  kind: **pr_opened**  ·  actor: cofin (MEMBER)  ·  authority: 1
- title: feat(minijinja): migrate litestar.contrib.minijinja to litestar.plugins.minijinja

<details open><summary>body</summary>

````text
Moves the MiniJinja template engine integration from `litestar.contrib.minijinja` to `litestar.plugins.minijinja`, and removes the contrib path on `main`. A follow-up PR onto `v2` will add a deprecation shim covering both public and private symbols. Same shape as the OTel split (#4691 + #4759) and the repository split (#4735 + #4758).

`litestar/plugins/flash.py` lazily imports the private `_transform_state` from MiniJinja, so any deprecation shim has to forward private symbols. That diagnosis came from @xronocode's audit in #4754; this PR preserves it by migrating flash.py before deleting contrib, so every intermediate commit keeps the dependency graph valid.

Salvages the contrib tests into `tests/unit/test_plugins/test_minijinja.py` (98% coverage), migrates every internal call site, and adds `docs/reference/plugins/minijinja.rst`.

Closes #4718.

<!-- docs-preview -->

<hr>
📚 Documentation preview 📚: <a href="https://litestar-org.github.io/litestar-docs-preview/4760">https://litestar-org.github.io/litestar-docs-preview/4760</a>
````

</details>

### seq 1323 · `issue:4761:opened`

- time: 2026-05-10T00:20:23Z  ·  kind: **issue_opened**  ·  actor: cofin (MEMBER)  ·  authority: 1
- title: chore(minijinja): cherry-pick litestar.plugins.minijinja onto v2 and deprecate litestar.contrib.minijinja

<details open><summary>body</summary>

````text
## Summary

Phase B of the 2-PR `litestar.contrib.minijinja` → `litestar.plugins.minijinja` migration. Phase A: #4718. Lands on `upstream/v2` with a deprecation shim, giving 2.x users a migration window before 3.0.

## Plan

- Branch `chore/v2-minijinja-deprecation` off `upstream/v2`. Gated on Phase A merge.
- Forward-port `litestar/plugins/minijinja.py` from the merged Phase A SHA. Do **not** touch v2's flash.py — the shim warns and forwards. Guard: `git diff upstream/v2..HEAD -- litestar/plugins/flash.py` empty.
- Replace v2's `litestar/contrib/minijinja.py` with a `__getattr__` shim covering `__all__` + private `_transform_state`. Pin `version="2.22.0"`, `removal_in="3.0.0"` (re-confirm via `git tag -l 'v2.*' | sort -V | tail -3`).
- Deprecation tests parametrized over public + `_transform_state`. v2 changelog (`:type: misc`).

## Acceptance

- Bare `import` emits no warning; symbol access emits exactly one `DeprecationWarning` naming `2.22.0`, `3.0.0`, and the plugins location.
- Identity equality for every forwarded symbol.
- `AttributeError` on unknown.

## Background

The flash.py / `_transform_state` coupling was diagnosed by @xronocode in #4754.

References #4718. Does not claim closure.
````

</details>

### seq 1324 · `pr:4754:closed`

- time: 2026-05-10T00:23:52Z  ·  kind: **pr_closed**  ·  actor: xronocode (CONTRIBUTOR)  ·  authority: 1
- title: feat(minijinja): deprecate litestar.contrib.minijinja and migrate to litestar.plugins.minijinja

### seq 1325 · `pr:4754:comment:4414034379`

- time: 2026-05-10T00:23:52Z  ·  kind: **comment**  ·  actor: cofin (MEMBER)  ·  authority: 2
- parent: `pr:4754`

<details open><summary>body</summary>

````text
@xronocode Thanks for the PR.  I should have added some more clarity on the issue and the process for deprecation since the main branch has already been bumped to 3.0.0.  

I'm going to close this one and the other 2 you have, and I'm adding you as co-contributor on the versions with a couple of corrections.
````

</details>

### seq 1326 · `pr:4762:opened`

- time: 2026-05-10T00:36:11Z  ·  kind: **pr_opened**  ·  actor: cofin (MEMBER)  ·  authority: 1
- title: feat(jinja): migrate litestar.contrib.jinja to litestar.plugins.jinja

<details open><summary>body</summary>

````text
Moves the Jinja2 template engine integration from `litestar.contrib.jinja` to `litestar.plugins.jinja`, and removes the contrib path on `main`. A follow-up PR onto `v2` will add a deprecation shim, giving 2.x users a migration window. Same shape as the OTel split (#4691 + #4759) and the repository split (#4735 + #4758).

Implementation reference: PR #4752 by @xronocode. Every commit carries a co-author trailer.

Salvages the contrib tests into `tests/unit/test_plugins/test_jinja.py`, migrates every internal call site (csrf middleware, flash, template suite, htmx examples), and adds `docs/reference/plugins/jinja.rst`.

Closes #4716.


<!-- docs-preview -->

<hr>
📚 Documentation preview 📚: <a href="https://litestar-org.github.io/litestar-docs-preview/4762">https://litestar-org.github.io/litestar-docs-preview/4762</a>
````

</details>

### seq 1327 · `issue:4763:opened`

- time: 2026-05-10T00:36:34Z  ·  kind: **issue_opened**  ·  actor: cofin (MEMBER)  ·  authority: 1
- title: chore(jinja): cherry-pick litestar.plugins.jinja onto v2 and deprecate litestar.contrib.jinja

<details open><summary>body</summary>

````text
## Summary

Phase B of the 2-PR `litestar.contrib.jinja` → `litestar.plugins.jinja` migration. Phase A: #4716 (PR #4762). Lands on `upstream/v2` with a deprecation shim, giving 2.x users a migration window before 3.0.

## Plan

- Branch `chore/v2-jinja-deprecation` off `upstream/v2`. Gated on Phase A merge.
- Forward-port `litestar/plugins/jinja.py` from the merged Phase A SHA.
- Replace v2's `litestar/contrib/jinja.py` with a `__getattr__` shim covering `__all__`. Pin `version="2.22.0"`, `removal_in="3.0.0"` (re-confirm via `git tag -l 'v2.*' | sort -V | tail -3`).
- Deprecation tests at `tests/unit/test_contrib/test_jinja_deprecation.py`. v2 changelog `.. change::` block with `:type: misc`.

Implementation reference: PR #4752 by @xronocode. Every commit carries a co-author trailer.

## Acceptance

- Bare `import` emits no warning; symbol access emits exactly one `DeprecationWarning` naming `2.22.0`, `3.0.0`, and the plugins location.
- Identity equality for every forwarded symbol.
- `AttributeError` on unknown attributes.

References #4716. Does not claim closure.
````

</details>

### seq 1328 · `pr:4764:opened`

- time: 2026-05-10T00:39:23Z  ·  kind: **pr_opened**  ·  actor: cofin (MEMBER)  ·  authority: 1
- title: feat(mako): migrate litestar.contrib.mako to litestar.plugins.mako

<details open><summary>body</summary>

````text
Moves the Mako template engine integration from `litestar.contrib.mako` to `litestar.plugins.mako`, and removes the contrib path on `main`. A follow-up PR onto `v2` will add a deprecation shim, giving 2.x users a migration window. Same shape as the OTel split (#4691 + #4759) and the repository split (#4735 + #4758).

Implementation reference: PR #4753 by @xronocode. Every commit carries a co-author trailer.

Salvages the contrib tests into `tests/unit/test_plugins/test_mako.py`, migrates every internal call site (csrf middleware, flash, template suite), and adds `docs/reference/plugins/mako.rst`.

Closes #4717.


<!-- docs-preview -->

<hr>
📚 Documentation preview 📚: <a href="https://litestar-org.github.io/litestar-docs-preview/4764">https://litestar-org.github.io/litestar-docs-preview/4764</a>
````

</details>

### seq 1329 · `issue:4765:opened`

- time: 2026-05-10T00:39:49Z  ·  kind: **issue_opened**  ·  actor: cofin (MEMBER)  ·  authority: 1
- title: chore(mako): cherry-pick litestar.plugins.mako onto v2 and deprecate litestar.contrib.mako

<details open><summary>body</summary>

````text
## Summary

Phase B of the 2-PR `litestar.contrib.mako` → `litestar.plugins.mako` migration. Phase A: #4717 (PR #4764). Lands on `upstream/v2` with a deprecation shim, giving 2.x users a migration window before 3.0.

## Plan

- Branch `chore/v2-mako-deprecation` off `upstream/v2`. Gated on Phase A merge.
- Forward-port `litestar/plugins/mako.py` from the merged Phase A SHA.
- Replace v2's `litestar/contrib/mako.py` with a `__getattr__` shim covering `__all__`. Pin `version="2.22.0"`, `removal_in="3.0.0"` (re-confirm via `git tag -l 'v2.*' | sort -V | tail -3`).
- Deprecation tests at `tests/unit/test_contrib/test_mako_deprecation.py`. v2 changelog `.. change::` block with `:type: misc`.

Implementation reference: PR #4753 by @xronocode. Every commit carries a co-author trailer.

## Acceptance

- Bare `import` emits no warning; symbol access emits exactly one `DeprecationWarning` naming `2.22.0`, `3.0.0`, and the plugins location.
- Identity equality for every forwarded symbol.
- `AttributeError` on unknown attributes.

References #4717. Does not claim closure.
````

</details>

### seq 1330 · `pr:4753:closed`

- time: 2026-05-10T00:43:34Z  ·  kind: **pr_closed**  ·  actor: xronocode (CONTRIBUTOR)  ·  authority: 1
- title: feat(mako): deprecate litestar.contrib.mako and migrate to litestar.plugins.mako

### seq 1331 · `pr:4753:comment:4414068967`

- time: 2026-05-10T00:43:34Z  ·  kind: **comment**  ·  actor: cofin (MEMBER)  ·  authority: 2
- parent: `pr:4753`

<details open><summary>body</summary>

````text
@xronocode same note as the one from the other PR. I've added you as co-author and moved most of your bits into a branch with a few tweaks.  Thanks again!
````

</details>

### seq 1332 · `pr:4752:closed`

- time: 2026-05-10T00:45:21Z  ·  kind: **pr_closed**  ·  actor: xronocode (CONTRIBUTOR)  ·  authority: 1
- title: feat(jinja): deprecate litestar.contrib.jinja and migrate to litestar.plugins.jinja

### seq 1333 · `pr:4752:comment:4414071941`

- time: 2026-05-10T00:45:21Z  ·  kind: **comment**  ·  actor: cofin (MEMBER)  ·  authority: 2
- parent: `pr:4752`

<details open><summary>body</summary>

````text
@xronocode same note as the one from the other contributions. I've added you as co-author on the updated PRs.
````

</details>

### seq 1334 · `pr:4687:review:4259242243`

- time: 2026-05-10T10:32:25Z  ·  kind: **pr_review**  ·  actor: provinzkraut (MEMBER)  ·  authority: 2
- parent: `pr:4687`
- title: [APPROVED]

### seq 1335 · `commit:0377e285cb3c`

- time: 2026-05-10T10:32:27Z  ·  kind: **commit**  ·  actor: cofin (-)  ·  authority: 4
- parent: `pr:4687`
- title: fix(openapi): correctly mark nullable required fields in schema (#4687)
- files: `docs/release-notes/changelog.rst`, `litestar/_openapi/schema_generation/plugins/dataclass.py`, `litestar/_openapi/schema_generation/plugins/struct.py`, `litestar/plugins/attrs.py`, `litestar/typing.py`, `tests/unit/test_openapi/conftest.py`, `tests/unit/test_openapi/test_parameters.py`, `tests/unit/test_openapi/test_spec_generation.py`, `tests/unit/test_openapi/test_typescript_converter/test_converter.py`, `tests/unit/test_plugins/test_attrs/test_schema_spec_generation.py`, `tests/unit/test_plugins/test_pydantic/test_openapi.py`, `tests/unit/test_typing.py`

<details open><summary>body</summary>

````text
## Summary

Fixes #4673 — Fields typed as `T | None` without a default were incorrectly excluded
from the OpenAPI schema's `required` array. Litestar conflated "nullable" (type contains
`None`) with "optional" (has a default value), causing the generated schema to diverge
from the OpenAPI 3.1.0 specification and Pydantic's own `model_json_schema()` output.

Affects all model types: dataclasses, msgspec Structs, attrs, and Pydantic.
````

</details>

<details><summary>diff preview</summary>

````diff
diff --git a/docs/release-notes/changelog.rst b/docs/release-notes/changelog.rst
index de9c7f10a..1a4e11705 100644
--- a/docs/release-notes/changelog.rst
+++ b/docs/release-notes/changelog.rst
@@ -6,6 +6,23 @@
 .. changelog:: 3.0.0
     :date: 2364-01-27
 
+    .. change:: Fix OpenAPI schema incorrectly marking nullable required fields as not required
+        :type: bugfix
+        :pr: 4687
+        :issue: 4673
+
+        Fields typed as ``T | None`` (nullable) without a default value are now correctly
+        included in the OpenAPI schema's ``required`` array. Previously, Litestar conflated
+        nullability (the type can be ``None``) with optionality (having a default value),
+        causing the generated schema to diverge from the OpenAPI 3.1.0 specification.
+
+        This affected all model types: dataclasses, msgspec Structs, attrs classes, and
+        Pydantic models. For example, a field ``name: int | None`` with no default was
+        previously excluded from ``required``; it is now correctly included.
+
+        Runtime request validation behavior is unchanged — nullable parameters without
+        defaults were already enforced as required at the validation layer.
+
     .. change:: Drop support for Pydantic 1
         :type: feature
         :breaking:
diff --git a/litestar/_openapi/schema_generation/plugins/dataclass.py b/litestar/_openapi/schema_generation/plugins/dataclass.py
index af79532e1..2b3c310d4 100644
--- a/litestar/_openapi/schema_generation/plugins/dataclass.py
+++ b/litestar/_openapi/schema_generation/plugins/dataclass.py
@@ -7,7 +7,6 @@ from typing import TYPE_CHECKING
 from litestar.plugins import OpenAPISchemaPlugin
 from litestar.types import Empty
 from litestar.typing import FieldDefinition
-from litestar.utils.predicates import is_optional_union
 
 if TYPE_CHECKING:
     from litestar._openapi.schema_generation import SchemaCreator
@@ -26,11 +25,7 @@ class DataclassSchemaPlugin(OpenAPISchemaPlugin):
             required=sorted(
                 field.name
                 for field in dataclass_fields
-                if (
-                    field.default is MISSING
-                    and field.default_factory is MISSING
-                    and not is_optional_union(type_hints[field.name])
-                )
+                if field.default is MISSING and field.default_factory is MISSING
             ),
             property_fields={
                 field.name: FieldDefinition.from_kwarg(
diff --git a/litestar/_openapi/schema_generation/plugins/struct.py b/litestar/_openapi/schema_generation/plugins/struct.py
index a5ede2c94..07094cb2e 100644
--- a/litestar/_openapi/schema_generation/plugins/struct.py
+++ b/litestar/_openapi/schema_generation/plugins/struct.py
@@ -9,7 +9,6 @@ from litestar.plugins import OpenAPISchemaPlugin
 from litestar.plugins.core._msgspec import kwarg_definition_from_field
 from litestar.types.empty import Empty
[293 more diff lines in the event store]
````

</details>

### seq 1336 · `pr:4687:merged`

- time: 2026-05-10T10:32:27Z  ·  kind: **pr_merged**  ·  actor: cofin (-)  ·  authority: 3
- title: fix(openapi): correctly mark nullable required fields in schema
- files: `docs/release-notes/changelog.rst`, `litestar/_openapi/schema_generation/plugins/dataclass.py`, `litestar/_openapi/schema_generation/plugins/struct.py`, `litestar/plugins/attrs.py`, `litestar/typing.py`, `tests/unit/test_openapi/conftest.py`, `tests/unit/test_openapi/test_parameters.py`, `tests/unit/test_openapi/test_spec_generation.py`, `tests/unit/test_openapi/test_typescript_converter/test_converter.py`, `tests/unit/test_plugins/test_attrs/test_schema_spec_generation.py`, `tests/unit/test_plugins/test_pydantic/test_openapi.py`, `tests/unit/test_typing.py`

<details open><summary>body</summary>

````text
## Summary

Fixes #4673 — Fields typed as `T | None` without a default were incorrectly excluded
from the OpenAPI schema's `required` array. Litestar conflated "nullable" (type contains
`None`) with "optional" (has a default value), causing the generated schema to diverge
from the OpenAPI 3.1.0 specification and Pydantic's own `model_json_schema()` output.

Affects all model types: dataclasses, msgspec Structs, attrs, and Pydantic.

## Fix

Four one-line changes removing the incorrect nullability checks from required-field computation:

- **`typing.py`** — `FieldDefinition.is_required` no longer uses `is_optional` (root cause)
- **`dataclass.py`**, **`struct.py`**, **`attrs.py`** — Removed redundant `is_optional_union()` 
  checks from their OpenAPI schema plugins; each already had correct default-checking logic

Runtime request validation behavior is unchanged — `_kwargs/parameter_definition.py` has
its own independent override, and nullable params without defaults were already enforced
as required at the validation layer.

<!-- docs-preview -->

<hr>
📚 Documentation preview 📚: <a href="https://litestar-org.github.io/litestar-docs-preview/4687">https://litestar-org.github.io/litestar-docs-preview/4687</a>
````

</details>

<details><summary>diff preview</summary>

````diff
diff --git a/docs/release-notes/changelog.rst b/docs/release-notes/changelog.rst
index de9c7f10a..1a4e11705 100644
--- a/docs/release-notes/changelog.rst
+++ b/docs/release-notes/changelog.rst
@@ -6,6 +6,23 @@
 .. changelog:: 3.0.0
     :date: 2364-01-27
 
+    .. change:: Fix OpenAPI schema incorrectly marking nullable required fields as not required
+        :type: bugfix
+        :pr: 4687
+        :issue: 4673
+
+        Fields typed as ``T | None`` (nullable) without a default value are now correctly
+        included in the OpenAPI schema's ``required`` array. Previously, Litestar conflated
+        nullability (the type can be ``None``) with optionality (having a default value),
+        causing the generated schema to diverge from the OpenAPI 3.1.0 specification.
+
+        This affected all model types: dataclasses, msgspec Structs, attrs classes, and
+        Pydantic models. For example, a field ``name: int | None`` with no default was
+        previously excluded from ``required``; it is now correctly included.
+
+        Runtime request validation behavior is unchanged — nullable parameters without
+        defaults were already enforced as required at the validation layer.
+
     .. change:: Drop support for Pydantic 1
         :type: feature
         :breaking:
diff --git a/litestar/_openapi/schema_generation/plugins/dataclass.py b/litestar/_openapi/schema_generation/plugins/dataclass.py
index af79532e1..2b3c310d4 100644
--- a/litestar/_openapi/schema_generation/plugins/dataclass.py
+++ b/litestar/_openapi/schema_generation/plugins/dataclass.py
@@ -7,7 +7,6 @@ from typing import TYPE_CHECKING
 from litestar.plugins import OpenAPISchemaPlugin
 from litestar.types import Empty
 from litestar.typing import FieldDefinition
-from litestar.utils.predicates import is_optional_union
 
 if TYPE_CHECKING:
     from litestar._openapi.schema_generation import SchemaCreator
@@ -26,11 +25,7 @@ class DataclassSchemaPlugin(OpenAPISchemaPlugin):
             required=sorted(
                 field.name
                 for field in dataclass_fields
-                if (
-                    field.default is MISSING
-                    and field.default_factory is MISSING
-                    and not is_optional_union(type_hints[field.name])
-                )
+                if field.default is MISSING and field.default_factory is MISSING
             ),
             property_fields={
                 field.name: FieldDefinition.from_kwarg(
diff --git a/litestar/_openapi/schema_generation/plugins/struct.py b/litestar/_openapi/schema_generation/plugins/struct.py
index a5ede2c94..07094cb2e 100644
--- a/litestar/_openapi/schema_generation/plugins/struct.py
+++ b/litestar/_openapi/schema_generation/plugins/struct.py
@@ -9,7 +9,6 @@ from litestar.plugins import OpenAPISchemaPlugin
 from litestar.plugins.core._msgspec import kwarg_definition_from_field
 from litestar.types.empty import Empty
[293 more diff lines in the event store]
````

</details>

### seq 1337 · `issue:4673:closed:25351995154`

- time: 2026-05-10T10:32:28Z  ·  kind: **issue_closed**  ·  actor: cofin (-)  ·  authority: 1
- parent: `issue:4673`
- title: OpenAPI schema generation incorrectly marks nullable required fields as not required

### seq 1338 · `pr:4766:opened`

- time: 2026-05-10T13:11:18Z  ·  kind: **pr_opened**  ·  actor: sarthaksaitwal (CONTRIBUTOR)  ·  authority: 1
- title: fix: record status on exceptions to avoid 200 metrics for auth…

<details open><summary>body</summary>

````text
## Description

Fixes #4747

Ensure Prometheus records the correct HTTP status when an upstream middleware raises an exception before `http.response.start` is emitted.

Previously, `PrometheusMiddleware` defaulted the request status to `200` and only updated it when receiving `http.response.start`. As a result, exceptions such as `NotAuthorizedException` could incorrectly appear as `200` in metrics.

## Changes

### Middleware

* Add exception handling in `PrometheusMiddleware.__call__()`
* Capture `HTTPException` status codes using `exc.status_code`
* Record unexpected exceptions as `500`
* Preserve existing exception flow by re-raising exceptions

### Tests

Added `test_prometheus_captures_401_from_middleware` to verify that middleware-raised `NotAuthorizedException` values are correctly recorded as `401` in Prometheus metrics.

## Result

Prometheus metrics now correctly report status codes for requests that terminate via exceptions before `http.response.start` is emitted.
````

</details>

### seq 1339 · `pr:4766:closed`

- time: 2026-05-10T13:21:26Z  ·  kind: **pr_closed**  ·  actor: sarthaksaitwal (CONTRIBUTOR)  ·  authority: 1
- title: fix: record status on exceptions to avoid 200 metrics for auth…

### seq 1340 · `issue:3013:comment:4415485376`

- time: 2026-05-10T14:08:40Z  ·  kind: **comment**  ·  actor: TanayK07 (CONTRIBUTOR)  ·  authority: 1
- parent: `issue:3013`

<details open><summary>body</summary>

````text
Hi, we use fastapi in our org and also litestar, faced this issue. Planning to take a crack at it tonight, seems simple, tried it on my local litestar fork that we use, works there, just making the CC nicer for the PR.
````

</details>

### seq 1341 · `pr:4767:opened`

- time: 2026-05-10T14:28:10Z  ·  kind: **pr_opened**  ·  actor: TanayK07 (CONTRIBUTOR)  ·  authority: 1
- title: fix(openapi): set security=  [ ] for routes not in from auth

<details open><summary>body</summary>

````text
Closes  #3013

<!--
By submitting this pull request, you agree to:
- follow [Litestar's Code of Conduct](https://github.com/litestar-org/.github/blob/main/CODE_OF_CONDUCT.md)
- follow [Litestar's contribution guidelines](https://github.com/litestar-org/.github/blob/main/CONTRIBUTING.md)
- follow the [PSFs's Code of Conduct](https://www.python.org/psf/conduct/)
- follow [Litestar's AI Policy](https://github.com/litestar-org/.github/blob/main/AI_POLICY.md)

If the pull request is not yet ready for review (e.g. tests or other checks are still failing),
please submit it as a draft PR, to avoid noise for reviewers.
-->

## Description

We use both FastAPI and Litestar at work and noticed routes with `exclude_from_auth=True` were still showing auth in OpenAPI docs becuase security was being set at the root level and nothing was overriding it.

Fix was to pass `exclude_opt_key` into `OpenAPIConfig` during `on_app_init`, then while generating path items if that opt key is set on a handler it adds `security: []` to override the global one.

Also works for custom `exclude_opt_key` values not only `"exclude_from_auth"`.


<!--
Please add in issue numbers this pull request will close, if applicable
Examples: Fixes #4321 or Closes #1234

Ensure you are using a supported keyword to properly link an issue:
https://docs.github.com/en/issues/tracking-your-work-with-issues/linking-a-pull-request-to-an-issue#linking-a-pull-request-to-an-issue-using-a-keyword
-->


<!-- docs-preview -->

<hr>
📚 Documentation preview 📚: <a href="https://litestar-org.github.io/litestar-docs-preview/4767">https://litestar-org.github.io/litestar-docs-preview/4767</a>
````

</details>

### seq 1342 · `pr:4767:closed`

- time: 2026-05-10T14:43:42Z  ·  kind: **pr_closed**  ·  actor: TanayK07 (CONTRIBUTOR)  ·  authority: 1
- title: fix(openapi): set security=  [ ] for routes not in from auth

### seq 1343 · `pr:4767:comment:4415556684`

- time: 2026-05-10T14:43:42Z  ·  kind: **comment**  ·  actor: provinzkraut (MEMBER)  ·  authority: 2
- parent: `pr:4767`

<details open><summary>body</summary>

````text
I just closed #4755 yesterday with almost the same content. That PR is linked on the issue this aims to close. Please at least take a look at the closed PRs and why they were closed. Closing this for the same reasons + low effort
````

</details>

### seq 1344 · `pr:4767:comment:4415568743`

- time: 2026-05-10T14:49:25Z  ·  kind: **comment**  ·  actor: TanayK07 (CONTRIBUTOR)  ·  authority: 1
- parent: `pr:4767`

<details open><summary>body</summary>

````text
@provinzkraut apologies but I don't understand. I did take a look at the PR which was closed, at the same time, my code wasn't AI slop , it works was tested for my org, I just spun up a slightly different one from my org's fork. Also both the comments in the previous PR don't apply to me. could you kindly PTAL and LMK what is wrong with the approach. Thanks
````

</details>

### seq 1345 · `pr:4767:comment:4415573053`

- time: 2026-05-10T14:51:31Z  ·  kind: **comment**  ·  actor: TanayK07 (CONTRIBUTOR)  ·  authority: 1
- parent: `pr:4767`

<details open><summary>body</summary>

````text
> @provinzkraut apologies but I don't understand. I did take a look at the PR which was closed, at the same time, my code wasn't AI slop , it works was tested for my org, I just spun up a slightly different one from my org's fork. Also both the comments in the previous PR don't apply to me. could you kindly PTAL and LMK what is wrong with the approach. Thanks

The two issues raised there dont really apply to my approach. I'm not touching middleware at all, so middleware introspection breaking for subclasses isnt a problem here.
````

</details>

### seq 1346 · `pr:4767:comment:4415820333`

- time: 2026-05-10T16:50:59Z  ·  kind: **comment**  ·  actor: provinzkraut (MEMBER)  ·  authority: 2
- parent: `pr:4767`

<details open><summary>body</summary>

````text
Sorry @TanayK07, I only did a cursory check of your changes, and they seemed very similar to the closed PR. Unfortunately I only have so much time to review PRs, and with the recent influx of low-effort contributions, if something seems like it fits that, I'm more eager to just close it than I usually would. You got caught in the crossfire here.
````

</details>

### seq 1347 · `pr:4767:review_comment:3215195344`

- time: 2026-05-10T16:52:03Z  ·  kind: **comment**  ·  actor: provinzkraut (MEMBER)  ·  authority: 2
- parent: `pr:4767`
- edited: yes (only the final text is available)
- files: `litestar/openapi/config.py`

<details open><summary>body</summary>

````text
Dataclass fields should be defined as class members, not here
````

</details>

### seq 1348 · `pr:4767:review:4259648974`

- time: 2026-05-10T16:53:59Z  ·  kind: **pr_review**  ·  actor: provinzkraut (MEMBER)  ·  authority: 2
- parent: `pr:4767`
- title: [COMMENTED]

<details open><summary>body</summary>

````text
Thanks @TanayK07, but I still don't think this is the right way to go about this. The issue is that it doesn't scale; It adds special casing just for the security middlewares and their configs, so the OpenAPI constructor now is directly tied to those. I think the better approach would be to use what #4757 proposes, and then have the plugin exclude routes based on the patterns / opt keys, etc.
````

</details>

### seq 1349 · `pr:4767:comment:4415920310`

- time: 2026-05-10T17:39:57Z  ·  kind: **comment**  ·  actor: TanayK07 (CONTRIBUTOR)  ·  authority: 1
- parent: `pr:4767`

<details open><summary>body</summary>

````text
> Sorry @TanayK07, I only did a cursory check of your changes, and they seemed very similar to the closed PR. Unfortunately I only have so much time to review PRs, and with the recent influx of low-effort contributions, if something seems like it fits that, I'm more eager to just close it than I usually would. You got caught in the crossfire here.

I understand. No issues. I have already actually contributed once to litestar  before and I run a repo of my own, small one with some (670 odd stars) I understand your issue.
````

</details>

### seq 1350 · `pr:4767:comment:4415922363`

- time: 2026-05-10T17:40:57Z  ·  kind: **comment**  ·  actor: TanayK07 (CONTRIBUTOR)  ·  authority: 1
- parent: `pr:4767`

<details open><summary>body</summary>

````text
> Thanks @TanayK07, but I still don't think this is the right way to go about this. The issue is that it doesn't scale; It adds special casing just for the security middlewares and their configs, so the OpenAPI constructor now is directly tied to those. I think the better approach would be to use what #4757 proposes, and then have the plugin exclude routes based on the patterns / opt keys, etc.

That makes sense.  I see how wiring exclude_opt_key into OpenAPIConfig is too specific when #4757 gives a generic way to do it. I will rebase it on top once that gets merged in a couple of weeks then.
````

</details>

### seq 1351 · `pr:4737:review:4259787075`

- time: 2026-05-10T19:11:41Z  ·  kind: **pr_review**  ·  actor: provinzkraut (MEMBER)  ·  authority: 2
- parent: `pr:4737`
- title: [APPROVED]

### seq 1352 · `commit:f2e191940bb5`

- time: 2026-05-10T19:13:24Z  ·  kind: **commit**  ·  actor: Harshal6927 (-)  ·  authority: 4
- parent: `pr:4737`
- title: chore: harden github parameters for docs (#4737)
- files: `.github/workflows/docs-preview.yml`

<details open><summary>body</summary>

````text
* chore: use client-id instead of deprecated app-id

* chore: harden github paramters for docs

* chore: harden github paramters for docs
````

</details>

<details><summary>diff preview</summary>

````diff
diff --git a/.github/workflows/docs-preview.yml b/.github/workflows/docs-preview.yml
index 36ea2fa45..3f574e5cf 100644
--- a/.github/workflows/docs-preview.yml
+++ b/.github/workflows/docs-preview.yml
@@ -9,9 +9,9 @@ jobs:
     if: ${{ github.event.workflow_run.conclusion == 'success' &&  github.event.workflow_run.event == 'pull_request' }}
     runs-on: ubuntu-latest
     permissions:
-      issues: write
+      actions: read
+      contents: read
       pull-requests: write
-      contents: write
 
     steps:
       - name: Check out repository
@@ -44,6 +44,7 @@ jobs:
           private-key: ${{ secrets.APP_PRIVATE_KEY }}
           owner: litestar-org
           repositories: litestar-docs-preview
+          permission-contents: write
 
       - name: Deploy docs preview
         uses: JamesIves/github-pages-deploy-action@v4
````

</details>

### seq 1353 · `pr:4737:merged`

- time: 2026-05-10T19:13:24Z  ·  kind: **pr_merged**  ·  actor: Harshal6927 (-)  ·  authority: 3
- title: chore: harden github parameters for docs
- files: `.github/workflows/docs-preview.yml`

<details open><summary>body</summary>

````text
## Description

- Update workflow permissions for preview docs

<!-- docs-preview -->

<hr>
📚 Documentation preview 📚: <a href="https://litestar-org.github.io/litestar-docs-preview/4737">https://litestar-org.github.io/litestar-docs-preview/4737</a>
````

</details>

<details><summary>diff preview</summary>

````diff
diff --git a/.github/workflows/docs-preview.yml b/.github/workflows/docs-preview.yml
index 36ea2fa45..3f574e5cf 100644
--- a/.github/workflows/docs-preview.yml
+++ b/.github/workflows/docs-preview.yml
@@ -9,9 +9,9 @@ jobs:
     if: ${{ github.event.workflow_run.conclusion == 'success' &&  github.event.workflow_run.event == 'pull_request' }}
     runs-on: ubuntu-latest
     permissions:
-      issues: write
+      actions: read
+      contents: read
       pull-requests: write
-      contents: write
 
     steps:
       - name: Check out repository
@@ -44,6 +44,7 @@ jobs:
           private-key: ${{ secrets.APP_PRIVATE_KEY }}
           owner: litestar-org
           repositories: litestar-docs-preview
+          permission-contents: write
 
       - name: Deploy docs preview
         uses: JamesIves/github-pages-deploy-action@v4
````

</details>

### seq 1354 · `pr:4760:review:4259962038`

- time: 2026-05-10T21:45:58Z  ·  kind: **pr_review**  ·  actor: provinzkraut (MEMBER)  ·  authority: 2
- parent: `pr:4760`
- title: [APPROVED]

### seq 1355 · `pr:4768:review:4261907287`

- time: 2026-05-11T08:36:29Z  ·  kind: **pr_review**  ·  actor: provinzkraut (MEMBER)  ·  authority: 2
- parent: `pr:4768`
- title: [APPROVED]

### seq 1356 · `commit:cc598c4f1175`

- time: 2026-05-11T08:52:29Z  ·  kind: **commit**  ·  actor: dependabot[bot] (BOT)  ·  authority: 4
- parent: `pr:4768`
- title: chore(deps): bump fuxingloh/multi-labeler from 4 to 5 (#4768)
- files: `.github/workflows/pr-labeler.yml`

<details open><summary>body</summary>

````text
Bumps [fuxingloh/multi-labeler](https://github.com/fuxingloh/multi-labeler) from 4 to 5.
- [Release notes](https://github.com/fuxingloh/multi-labeler/releases)
- [Commits](https://github.com/fuxingloh/multi-labeler/compare/v4...v5)

---
updated-dependencies:
- dependency-name: fuxingloh/multi-labeler
  dependency-version: '5'
  dependency-type: direct:production
  update-type: version-update:semver-major
...

Signed-off-by: dependabot[bot] <support@github.com>
Co-authored-by: dependabot[bot] <49699333+dependabot[bot]@users.noreply.github.com>
````

</details>

<details><summary>diff preview</summary>

````diff
diff --git a/.github/workflows/pr-labeler.yml b/.github/workflows/pr-labeler.yml
index 7790aa3e7..422b0d0f4 100644
--- a/.github/workflows/pr-labeler.yml
+++ b/.github/workflows/pr-labeler.yml
@@ -12,7 +12,7 @@ jobs:
       statuses: write
     runs-on: ubuntu-latest
     steps:
-    - uses: fuxingloh/multi-labeler@v4
+    - uses: fuxingloh/multi-labeler@v5
       with:
         github-token: "${{ secrets.GITHUB_TOKEN }}"
 
````

</details>

### seq 1357 · `pr:4768:merged`

- time: 2026-05-11T08:52:29Z  ·  kind: **pr_merged**  ·  actor: dependabot[bot] (BOT)  ·  authority: 3
- title: chore(deps): bump fuxingloh/multi-labeler from 4 to 5
- files: `.github/workflows/pr-labeler.yml`

<details open><summary>body</summary>

````text
Bumps [fuxingloh/multi-labeler](https://github.com/fuxingloh/multi-labeler) from 4 to 5.
<details>
<summary>Release notes</summary>
<p><em>Sourced from <a href="https://github.com/fuxingloh/multi-labeler/releases">fuxingloh/multi-labeler's releases</a>.</em></p>
<blockquote>
<h2>v5.0.0 (node24)</h2>
<ul>
<li><strong>Update to node24 <a href="https://github.com/akrieger"><code>@​akrieger</code></a> (<a href="https://redirect.github.com/fuxingloh/multi-labeler/issues/367">#367</a>)</strong></li>
<li>[Docs] Fix workflow path in README <a href="https://github.com/WallabyStuff"><code>@​WallabyStuff</code></a> (<a href="https://redirect.github.com/fuxingloh/multi-labeler/issues/302">#302</a>)</li>
<li>chore: fix release.yml <a href="https://github.com/fuxingloh"><code>@​fuxingloh</code></a> (<a href="https://redirect.github.com/fuxingloh/multi-labeler/issues/263">#263</a>)</li>
</ul>
<!-- raw HTML omitted -->
<!-- raw HTML omitted -->
<ul>
<li>chore(deps-dev): Bump braces from 3.0.2 to 3.0.3 @<a href="https://github.com/apps/dependabot">dependabot[bot]</a> (<a href="https://redirect.github.com/fuxingloh/multi-labeler/issues/305">#305</a>)</li>
<li>bump(deps): update peter-evans/create-pull-request action to v7.0.11 @<a href="https://github.com/apps/renovate">renovate[bot]</a> (<a href="https://redirect.github.com/fuxingloh/multi-labeler/issues/364">#364</a>)</li>
<li>bump(deps): update actions/checkout action to v5.0.1 @<a href="https://github.com/apps/renovate">renovate[bot]</a> (<a href="https://redirect.github.com/fuxingloh/multi-labeler/issues/362">#362</a>)</li>
<li>chore(ci): npm run package @<a href="https://github.com/apps/fuxingloh-multi-labeler-workflow">fuxingloh-multi-labeler-workflow[bot]</a> (<a href="https://redirect.github.com/fuxingloh/multi-labeler/issues/356">#356</a>)</li>
<li>bump(deps): update dependency <code>@​actions/github</code> to ^6.0.1 @<a href="https://github.com/apps/renovate">renovate[bot]</a> (<a href="https://redirect.github.com/fuxingloh/multi-labeler/issues/346">#346</a>)</li>
<li>bump(deps): update node.js to v20.19.4 @<a href="https://github.com/apps/renovate">renovate[bot]</a> (<a href="https://redirect.github.com/fuxingloh/multi-labeler/issues/349">#349</a>)</li>
<li>bump(deps): update peter-evans/create-pull-request action to v7 @<a href="https://github.com/apps/renovate">renovate[bot]</a> (<a href="https://redirect.github.com/fuxingloh/multi-labeler/issues/355">#355</a>)</li>
<li>bump(deps): update actions/checkout action to v5 @<a href="https://github.com/apps/renovate">renovate[bot]</a> (<a href="https://redirect.github.com/fuxingloh/multi-labeler/issues/352">#352</a>)</li>
<li>bump(deps): update node.js to v20.19.3 @<a href="https://github.com/apps/renovate">renovate[bot]</a> (<a href="https://redirect.github.com/fuxingloh/multi-labeler/issues/347">#347</a>)</li>
<li>bump(deps): update dependency fp-ts to ^2.16.10 @<a href="https://github.com/apps/renovate">renovate[bot]</a> (<a href="https://redirect.github.com/fuxingloh/multi-labeler/issues/344">#344</a>)</li>
<li>bump(deps): update node.js to v20.19.1 @<a href="https://github.com/apps/renovate">renovate[bot]</a> (<a href="https://redirect.github.com/fuxingloh/multi-labeler/issues/345">#345</a>)</li>
<li>bump(deps): update actions/setup-node action to v4.4.0 @<a href="https://github.com/apps/renovate">renovate[bot]</a> (<a href="https://redirect.github.com/fuxingloh/multi-labeler/issues/343">#343</a>)</li>
<li>bump(deps): update node.js to v20.19.0 @<a href="https://github.com/apps/renovate">renovate[bot]</a> (<a href="https://redirect.github.com/fuxingloh/multi-labeler/issues/339">#339</a>)</li>
<li>bump(deps): update actions/setup-node action to v4.3.0 @<a href="https://github.com/apps/renovate">renovate[bot]</a> (<a href="https://redirect.github.com/fuxingloh/multi-labeler/issues/340">#340</a>)</li>
<li>bump(deps): update release-drafter/release-drafter action to v6.1.0 @<a href="https://github.com/apps/renovate">renovate[bot]</a> (<a href="https://redirect.github.com/fuxingloh/multi-labeler/issues/332">#332</a>)</li>
<li>bump(deps): update node.js to v20.18.3 @<a href="https://github.com/apps/renovate">renovate[bot]</a> (<a href="https://redirect.github.com/fuxingloh/multi-labeler/issues/336">#336</a>)</li>
<li>bump(deps): update actions/setup-node action to v4.2.0 @<a href="https://github.com/apps/renovate">renovate[bot]</a> (<a href="https://redirect.github.com/fuxingloh/multi-labeler/issues/334">#334</a>)</li>
<li>bump(deps): update node.js to v20.18.2 @<a href="https://github.com/apps/renovate">renovate[bot]</a> (<a href="https://redirect.github.com/fuxingloh/multi-labeler/issues/333">#333</a>)</li>
<li>chore(ci): npm run package @<a href="https://github.com/apps/fuxingloh-multi-labeler-workflow">fuxingloh-multi-labeler-workflow[bot]</a> (<a href="https://redirect.github.com/fuxingloh/multi-labeler/issues/331">#331</a>)</li>
<li>bump(deps): update dependency io-ts to ^2.2.22 @<a href="https://github.com/apps/renovate">renovate[bot]</a> (<a href="https://redirect.github.com/fuxingloh/multi-labeler/issues/330">#330</a>)</li>
<li>bump(deps): update node.js to v20.18.1 @<a href="https://github.com/apps/renovate">renovate[bot]</a> (<a href="https://redirect.github.com/fuxingloh/multi-labeler/issues/329">#329</a>)</li>
<li>bump(deps): update actions/checkout action to v4.2.2 @<a href="https://github.com/apps/renovate">renovate[bot]</a> (<a href="https://redirect.github.com/fuxingloh/multi-labeler/issues/326">#326</a>)</li>
<li>bump(deps): update dependency <code>@​vercel/ncc</code> to ^0.38.3 @<a href="https://github.com/apps/renovate">renovate[bot]</a> (<a href="https://redirect.github.com/fuxingloh/multi-labeler/issues/328">#328</a>)</li>
<li>bump(deps): update actions/setup-node action to v4.1.0 @<a href="https://github.com/apps/renovate">renovate[bot]</a> (<a href="https://redirect.github.com/fuxingloh/multi-labeler/issues/327">#327</a>)</li>
<li>chore(ci): npm run package @<a href="https://github.com/apps/fuxingloh-multi-labeler-workflow">fuxingloh-multi-labeler-workflow[bot]</a> (<a href="https://redirect.github.com/fuxingloh/multi-labeler/issues/325">#325</a>)</li>
<li>bump(deps): update dependency <code>@​actions/core</code> to ^1.11.1 @<a href="https://github.com/apps/renovate">renovate[bot]</a> (<a href="https://redirect.github.com/fuxingloh/multi-labeler/issues/323">#323</a>)</li>
<li>bump(deps): update actions/checkout action to v4.2.1 @<a href="https://github.com/apps/renovate">renovate[bot]</a> (<a href="https://redirect.github.com/fuxingloh/multi-labeler/issues/324">#324</a>)</li>
<li>chore(ci): npm run package @<a href="https://github.com/apps/fuxingloh-multi-labeler-workflow">fuxingloh-multi-labeler-workflow[bot]</a> (<a href="https://redirect.github.com/fuxingloh/multi-labeler/issues/322">#322</a>)</li>
<li>bump(deps): update dependency <code>@​vercel/ncc</code> to ^0.38.2 @<a href="https://github.com/apps/renovate">renovate[bot]</a> (<a href="https://redirect.github.com/fuxingloh/multi-labeler/issues/317">#317</a>)</li>
<li>chore(ci): npm run package @<a href="https://github.com/apps/fuxingloh-multi-labeler-workflow">fuxingloh-multi-labeler-workflow[bot]</a> (<a href="https://redirect.github.com/fuxingloh/multi-labeler/issues/321">#321</a>)</li>
<li>bump(deps): update dependency node to v20.18.0 @<a href="https://github.com/apps/renovate">renovate[bot]</a> (<a href="https://redirect.github.com/fuxingloh/multi-labeler/issues/320">#320</a>)</li>
<li>bump(deps): update dependency <code>@​actions/core</code> to ^1.11.0 @<a href="https://github.com/apps/renovate">renovate[bot]</a> (<a href="https://redirect.github.com/fuxingloh/multi-labeler/issues/319">#319</a>)</li>
<li>bump(deps): update actions/setup-node action to v4.0.4 @<a href="https://github.com/apps/renovate">renovate[bot]</a> (<a href="https://redirect.github.com/fuxingloh/multi-labeler/issues/316">#316</a>)</li>
<li>bump(deps): update actions/checkout action to v4.2.0 @<a href="https://github.com/apps/renovate">renovate[bot]</a> (<a href="https://redirect.github.com/fuxingloh/multi-labeler/issues/318">#318</a>)</li>
<li>bump(deps): update dependency node to v20.17.0 @<a href="https://github.com/apps/renovate">renovate[bot]</a> (<a href="https://redirect.github.com/fuxingloh/multi-labeler/issues/315">#315</a>)</li>
<li>bump(deps): update dependency node to v20.16.0 @<a href="https://github.com/apps/renovate">renovate[bot]</a> (<a href="https://redirect.github.com/fuxingloh/multi-labeler/issues/313">#313</a>)</li>
<li>bump(deps): update dependency fp-ts to ^2.16.9 @<a href="https://github.com/apps/renovate">renovate[bot]</a> (<a href="https://redirect.github.com/fuxingloh/multi-labeler/issues/314">#314</a>)</li>
<li>bump(deps): update dependency node to v20.15.1 @<a href="https://github.com/apps/renovate">renovate[bot]</a> (<a href="https://redirect.github.com/fuxingloh/multi-labeler/issues/311">#311</a>)</li>
<li>bump(deps): update actions/setup-node action to v4.0.3 @<a href="https://github.com/apps/renovate">renovate[bot]</a> (<a href="https://redirect.github.com/fuxingloh/multi-labeler/issues/312">#312</a>)</li>
<li>bump(deps): update dependency fp-ts to ^2.16.8 @<a href="https://github.com/apps/renovate">renovate[bot]</a> (<a href="https://redirect.github.com/fuxingloh/multi-labeler/issues/310">#310</a>)</li>
</ul>
<!-- raw HTML omitted -->
</blockquote>
<p>... (truncated)</p>
</details>
<details>
<summary>Commits</summary>
<ul>
<li><a href="https://github.com/fuxingloh/multi-labeler/commit/bcd50af464202999e57f556b4aefcf05a34abf85"><code>bcd50af</code></a> Update to node24 (<a href="https://redirect.github.com/fuxingloh/multi-labeler/issues/367">#367</a>)</li>
<li><a href="https://github.com/fuxingloh/multi-labeler/commit/a3b78055d67133e673a89b7241888b2bbf8f53c2"><code>a3b7805</code></a> bump(deps): update peter-evans/create-pull-request action to v7.0.11 (<a href="https://redirect.github.com/fuxingloh/multi-labeler/issues/364">#364</a>)</li>
<li><a href="https://github.com/fuxingloh/multi-labeler/commit/5bc612d4ba82908c019275f06ba05fc33e92650f"><code>5bc612d</code></a> bump(deps): update actions/checkout action to v5.0.1 (<a href="https://redirect.github.com/fuxingloh/multi-labeler/issues/362">#362</a>)</li>
<li><a href="https://github.com/fuxingloh/multi-labeler/commit/83831224bfa0ebf09ee2d762cefca593173881f0"><code>8383122</code></a> chore(ci): npm run package (<a href="https://redirect.github.com/fuxingloh/multi-labeler/issues/356">#356</a>)</li>
<li><a href="https://github.com/fuxingloh/multi-labeler/commit/5d94b770f8bbbe9af581afdf7d45bdbcd471bb80"><code>5d94b77</code></a> bump(deps): update dependency <code>@​actions/github</code> to ^6.0.1 (<a href="https://redirect.github.com/fuxingloh/multi-labeler/issues/346">#346</a>)</li>
<li><a href="https://github.com/fuxingloh/multi-labeler/commit/dcce7297672dafac4a10cd57c8f82c68441ffa7a"><code>dcce729</code></a> bump(deps): update node.js to v20.19.4 (<a href="https://redirect.github.com/fuxingloh/multi-labeler/issues/349">#349</a>)</li>
<li><a href="https://github.com/fuxingloh/multi-labeler/commit/d3bc9500035a954016b8b17eaebb5835cdbfa9df"><code>d3bc950</code></a> bump(deps): update peter-evans/create-pull-request action to v7 (<a href="https://redirect.github.com/fuxingloh/multi-labeler/issues/355">#355</a>)</li>
<li><a href="https://github.com/fuxingloh/multi-labeler/commit/77a75356f4a6148746ad67bc82124131aecf34f4"><code>77a7535</code></a> bump(deps): update actions/checkout action to v5 (<a href="https://redirect.github.com/fuxingloh/multi-labeler/issues/352">#352</a>)</li>
<li><a href="https://github.com/fuxingloh/multi-labeler/commit/821555196638e40ae1b05e7524bc0dd5fd0183d6"><code>8215551</code></a> bump(deps): update node.js to v20.19.3 (<a href="https://redirect.github.com/fuxingloh/multi-labeler/issues/347">#347</a>)</li>
<li><a href="https://github.com/fuxingloh/multi-labeler/commit/ac52966f8221ef87ec0028319369ceb2cb0b0666"><code>ac52966</code></a> bump(deps): update dependency fp-ts to ^2.16.10 (<a href="https://redirect.github.com/fuxingloh/multi-labeler/issues/344">#344</a>)</li>
<li>Additional commits viewable in <a href="https://github.com/fuxingloh/multi-labeler/compare/v4...v5">compare view</a></li>
</ul>
</details>
<br />


[![Dependabot compatibility score](https://dependabot-badges.githubapp.com/badges/compatibility_score?dependency-name=fuxingloh/multi-labeler&package-manager=github_actions&previous-version=4&new-version=5)](https://docs.github.com/en/github/managing-security-vulnerabilities/about-dependabot-security-updates#about-compatibility-scores)

Dependabot will resolve any conflicts with this PR as long as you don't alter it yourself. You can also trigger a rebase manually by commenting `@dependabot rebase`.

[//]: # (dependabot-automerge-start)
[//]: # (dependabot-automerge-end)

---

<details>
<summary>Dependabot commands and options</summary>
<br />

You can trigger Dependabot actions by commenting on this PR:
- `@dependabot rebase` will rebase this PR
- `@dependabot recreate` will recreate this PR, overwriting any edits that have been made to it
- `@dependabot show <dependency name> ignore conditions` will show all of the ignore conditions of the specified dependency
- `@dependabot ignore this major version` will close this PR and stop Dependabot creating any more for this major version (unless you reopen the PR or upgrade to it yourself)
- `@dependabot ignore this minor version` will close this PR and stop Dependabot creating any more for this minor version (unless you reopen the PR or upgrade to it yourself)
- `@dependabot ignore this dependency` will close this PR and stop Dependabot creating any more for this dependency (unless you reopen the PR or upgrade to it yourself)


</details>

<!-- docs-preview -->

<hr>
📚 Documentation preview 📚: <a href="https://litestar-org.github.io/litestar-docs-preview/4768">https://litestar-org.github.io/litestar-docs-preview/4768</a>
````

</details>

<details><summary>diff preview</summary>

````diff
diff --git a/.github/workflows/pr-labeler.yml b/.github/workflows/pr-labeler.yml
index 7790aa3e7..422b0d0f4 100644
--- a/.github/workflows/pr-labeler.yml
+++ b/.github/workflows/pr-labeler.yml
@@ -12,7 +12,7 @@ jobs:
       statuses: write
     runs-on: ubuntu-latest
     steps:
-    - uses: fuxingloh/multi-labeler@v4
+    - uses: fuxingloh/multi-labeler@v5
       with:
         github-token: "${{ secrets.GITHUB_TOKEN }}"
 
````

</details>

### seq 1358 · `pr:4769:opened`

- time: 2026-05-11T13:34:34Z  ·  kind: **pr_opened**  ·  actor: sarthaksaitwal (CONTRIBUTOR)  ·  authority: 1
- title: fix: capture correct HTTP exception status codes in Prometheus and Lo…

<details open><summary>body</summary>

````text
## Description

Fixes #4747

Fix incorrect status handling for HTTP exceptions in `PrometheusMiddleware` and `LoggingMiddleware`.

Previously, when exceptions such as `NotAuthorizedException` or `PermissionDeniedException` were raised before `http.response.start` was emitted, middleware relying on wrapped `send()` callbacks failed to capture the actual response status.

As a result:

* `PrometheusMiddleware` incorrectly recorded requests with status code `200`
* `LoggingMiddleware` failed to log the response entirely

## Changes

### PrometheusMiddleware

* Added exception handling in `__call__()`
* Capture `HTTPException.status_code` before re-raising
* Record unexpected exceptions as `500`
* Preserve existing exception flow

### LoggingMiddleware

* Added exception handling to ensure responses are logged even when exceptions occur before `http.response.start`
* Log `HTTPException` status codes correctly
* Log unexpected exceptions as `500`

## Tests

Added regression tests covering:

* `401 NotAuthorizedException`
* `403 PermissionDeniedException`
* metrics status code correctness
* logging behavior for exception-driven responses

All existing related test suites pass successfully.


<!-- docs-preview -->

<hr>
📚 Documentation preview 📚: <a href="https://litestar-org.github.io/litestar-docs-preview/4769">https://litestar-org.github.io/litestar-docs-preview/4769</a>
````

</details>

### seq 1359 · `commit:893d30d9ea7f`

- time: 2026-05-11T15:29:47Z  ·  kind: **commit**  ·  actor: cofin (-)  ·  authority: 4
- parent: `pr:4760`
- title: feat(minijinja): migrate litestar.contrib.minijinja to litestar.plugins.minijinja (#4760)
- files: `docs/conf.py`, `docs/examples/plugins/flash_messages/minijinja.py`, `docs/examples/templating/engine_instance_minijinja.py`, `docs/examples/templating/returning_templates_minijinja.py`, `docs/examples/templating/template_engine_minijinja.py`, `docs/examples/templating/template_functions_minijinja.py`, `docs/reference/plugins/index.rst`, `docs/reference/plugins/minijinja.rst`, `litestar/plugins/flash.py`, `litestar/plugins/minijinja.py`, `tests/unit/test_contrib/test_minijinja.py`, `tests/unit/test_plugins/test_flash.py`, `tests/unit/test_plugins/test_minijinja.py`, `tests/unit/test_template/test_built_in.py`, `tests/unit/test_template/test_builtin_functions.py` … (+3)

<details open><summary>body</summary>

````text
Moves the MiniJinja template engine integration from `litestar.contrib.minijinja` to `litestar.plugins.minijinja`, and removes the contrib path on `main`. A follow-up PR onto `v2` will add a deprecation shim covering both public and private symbols. Same shape as the OTel split (#4691 + #4759) and the repository split (#4735 + #4758).

`litestar/plugins/flash.py` lazily imports the private `_transform_state` from MiniJinja, so any deprecation shim has to forward private symbols. That diagnosis came from @xronocode's audit in #4754; this PR preserves it by migrating flash.py before deleting contrib, so every intermediate commit keeps the dependency graph valid.

Salvages the contrib tests into `tests/unit/test_plugins/test_minijinja.py` (98% coverage), migrates every internal call site, and adds `docs/reference/plugins/minijinja.rst`.

Closes #4718.

Co-authored-by: xronocode <myevdokimov@gmail.com>
````

</details>

<details><summary>diff preview</summary>

````diff
diff --git a/docs/conf.py b/docs/conf.py
index d5a6cf667..89539db7b 100644
--- a/docs/conf.py
+++ b/docs/conf.py
@@ -104,6 +104,7 @@ nitpick_ignore = [
     (PY_CLASS, "abc.Collection"),
     (PY_CLASS, "advanced_alchemy.utils.dataclass.Empty"),
     (PY_CLASS, "jinja2.environment.Environment"),
+    (PY_CLASS, "minijinja.Environment"),
     (PY_CLASS, "pydantic.BaseModel"),
     (PY_CLASS, "pydantic.generics.GenericModel"),
     (PY_CLASS, "pydantic.main.BaseModel"),
@@ -189,6 +190,8 @@ nitpick_ignore = [
     (PY_CLASS, "P.kwargs"),
     (PY_CLASS, "litestar.contrib.jinja.P"),
     (PY_CLASS, "litestar.contrib.mako.P"),
+    (PY_CLASS, "MiniJinjaTemplate"),
+    (PY_CLASS, "litestar.plugins.minijinja.MiniJinjaTemplate"),
     (PY_CLASS, "JWTDecodeOptions"),
     (PY_CLASS, "litestar.template.base.P"),
     (PY_CLASS, "typing.Self"),
diff --git a/docs/examples/plugins/flash_messages/minijinja.py b/docs/examples/plugins/flash_messages/minijinja.py
index 26ae24be1..b15d19fd0 100644
--- a/docs/examples/plugins/flash_messages/minijinja.py
+++ b/docs/examples/plugins/flash_messages/minijinja.py
@@ -1,7 +1,7 @@
 from litestar import Litestar
-from litestar.contrib.minijinja import MiniJinjaTemplateEngine
 from litestar.middleware.session.server_side import ServerSideSessionConfig
 from litestar.plugins.flash import FlashConfig, FlashPlugin
+from litestar.plugins.minijinja import MiniJinjaTemplateEngine
 from litestar.template.config import TemplateConfig
 
 template_config = TemplateConfig(engine=MiniJinjaTemplateEngine, directory="templates")
diff --git a/docs/examples/templating/engine_instance_minijinja.py b/docs/examples/templating/engine_instance_minijinja.py
index 8a5f21dcc..0375547f1 100644
--- a/docs/examples/templating/engine_instance_minijinja.py
+++ b/docs/examples/templating/engine_instance_minijinja.py
@@ -1,4 +1,4 @@
-from litestar.contrib.minijinja import MiniJinjaTemplateEngine
+from litestar.plugins.minijinja import MiniJinjaTemplateEngine
 from litestar.template.config import TemplateConfig
 
 template_config = TemplateConfig(engine=MiniJinjaTemplateEngine, directory="templates")
diff --git a/docs/examples/templating/returning_templates_minijinja.py b/docs/examples/templating/returning_templates_minijinja.py
index 8e0539a6d..7db803251 100644
--- a/docs/examples/templating/returning_templates_minijinja.py
+++ b/docs/examples/templating/returning_templates_minijinja.py
@@ -3,7 +3,7 @@ from __future__ import annotations
 from pathlib import Path
 
 from litestar import Litestar, get
-from litestar.contrib.minijinja import MiniJinjaTemplateEngine
+from litestar.plugins.minijinja import MiniJinjaTemplateEngine
 from litestar.response import Template
 from litestar.template.config import TemplateConfig
 
diff --git a/docs/examples/templating/template_engine_minijinja.py b/docs/examples/templating/template_engine_minijinja.py
index 44775e769..5d2b3946d 100644
--- a/docs/examples/templating/template_engine_minijinja.py
[367 more diff lines in the event store]
````

</details>

### seq 1360 · `pr:4760:merged`

- time: 2026-05-11T15:29:47Z  ·  kind: **pr_merged**  ·  actor: cofin (-)  ·  authority: 3
- title: feat(minijinja): migrate litestar.contrib.minijinja to litestar.plugins.minijinja
- files: `docs/conf.py`, `docs/examples/plugins/flash_messages/minijinja.py`, `docs/examples/templating/engine_instance_minijinja.py`, `docs/examples/templating/returning_templates_minijinja.py`, `docs/examples/templating/template_engine_minijinja.py`, `docs/examples/templating/template_functions_minijinja.py`, `docs/reference/plugins/index.rst`, `docs/reference/plugins/minijinja.rst`, `litestar/plugins/flash.py`, `litestar/plugins/minijinja.py`, `tests/unit/test_contrib/test_minijinja.py`, `tests/unit/test_plugins/test_flash.py`, `tests/unit/test_plugins/test_minijinja.py`, `tests/unit/test_template/test_built_in.py`, `tests/unit/test_template/test_builtin_functions.py` … (+3)

<details open><summary>body</summary>

````text
Moves the MiniJinja template engine integration from `litestar.contrib.minijinja` to `litestar.plugins.minijinja`, and removes the contrib path on `main`. A follow-up PR onto `v2` will add a deprecation shim covering both public and private symbols. Same shape as the OTel split (#4691 + #4759) and the repository split (#4735 + #4758).

`litestar/plugins/flash.py` lazily imports the private `_transform_state` from MiniJinja, so any deprecation shim has to forward private symbols. That diagnosis came from @xronocode's audit in #4754; this PR preserves it by migrating flash.py before deleting contrib, so every intermediate commit keeps the dependency graph valid.

Salvages the contrib tests into `tests/unit/test_plugins/test_minijinja.py` (98% coverage), migrates every internal call site, and adds `docs/reference/plugins/minijinja.rst`.

Closes #4718.

<!-- docs-preview -->

<hr>
📚 Documentation preview 📚: <a href="https://litestar-org.github.io/litestar-docs-preview/4760">https://litestar-org.github.io/litestar-docs-preview/4760</a>
````

</details>

<details><summary>diff preview</summary>

````diff
diff --git a/docs/conf.py b/docs/conf.py
index d5a6cf667..89539db7b 100644
--- a/docs/conf.py
+++ b/docs/conf.py
@@ -104,6 +104,7 @@ nitpick_ignore = [
     (PY_CLASS, "abc.Collection"),
     (PY_CLASS, "advanced_alchemy.utils.dataclass.Empty"),
     (PY_CLASS, "jinja2.environment.Environment"),
+    (PY_CLASS, "minijinja.Environment"),
     (PY_CLASS, "pydantic.BaseModel"),
     (PY_CLASS, "pydantic.generics.GenericModel"),
     (PY_CLASS, "pydantic.main.BaseModel"),
@@ -189,6 +190,8 @@ nitpick_ignore = [
     (PY_CLASS, "P.kwargs"),
     (PY_CLASS, "litestar.contrib.jinja.P"),
     (PY_CLASS, "litestar.contrib.mako.P"),
+    (PY_CLASS, "MiniJinjaTemplate"),
+    (PY_CLASS, "litestar.plugins.minijinja.MiniJinjaTemplate"),
     (PY_CLASS, "JWTDecodeOptions"),
     (PY_CLASS, "litestar.template.base.P"),
     (PY_CLASS, "typing.Self"),
diff --git a/docs/examples/plugins/flash_messages/minijinja.py b/docs/examples/plugins/flash_messages/minijinja.py
index 26ae24be1..b15d19fd0 100644
--- a/docs/examples/plugins/flash_messages/minijinja.py
+++ b/docs/examples/plugins/flash_messages/minijinja.py
@@ -1,7 +1,7 @@
 from litestar import Litestar
-from litestar.contrib.minijinja import MiniJinjaTemplateEngine
 from litestar.middleware.session.server_side import ServerSideSessionConfig
 from litestar.plugins.flash import FlashConfig, FlashPlugin
+from litestar.plugins.minijinja import MiniJinjaTemplateEngine
 from litestar.template.config import TemplateConfig
 
 template_config = TemplateConfig(engine=MiniJinjaTemplateEngine, directory="templates")
diff --git a/docs/examples/templating/engine_instance_minijinja.py b/docs/examples/templating/engine_instance_minijinja.py
index 8a5f21dcc..0375547f1 100644
--- a/docs/examples/templating/engine_instance_minijinja.py
+++ b/docs/examples/templating/engine_instance_minijinja.py
@@ -1,4 +1,4 @@
-from litestar.contrib.minijinja import MiniJinjaTemplateEngine
+from litestar.plugins.minijinja import MiniJinjaTemplateEngine
 from litestar.template.config import TemplateConfig
 
 template_config = TemplateConfig(engine=MiniJinjaTemplateEngine, directory="templates")
diff --git a/docs/examples/templating/returning_templates_minijinja.py b/docs/examples/templating/returning_templates_minijinja.py
index 8e0539a6d..7db803251 100644
--- a/docs/examples/templating/returning_templates_minijinja.py
+++ b/docs/examples/templating/returning_templates_minijinja.py
@@ -3,7 +3,7 @@ from __future__ import annotations
 from pathlib import Path
 
 from litestar import Litestar, get
-from litestar.contrib.minijinja import MiniJinjaTemplateEngine
+from litestar.plugins.minijinja import MiniJinjaTemplateEngine
 from litestar.response import Template
 from litestar.template.config import TemplateConfig
 
diff --git a/docs/examples/templating/template_engine_minijinja.py b/docs/examples/templating/template_engine_minijinja.py
index 44775e769..5d2b3946d 100644
--- a/docs/examples/templating/template_engine_minijinja.py
[367 more diff lines in the event store]
````

</details>

### seq 1361 · `issue:4718:closed:25389094558`

- time: 2026-05-11T15:29:49Z  ·  kind: **issue_closed**  ·  actor: cofin (-)  ·  authority: 1
- parent: `issue:4718`
- title: feat(minijinja): deprecate litestar.contrib.minijinja and migrate to litestar.plugins.minijinja

### seq 1362 · `pr:4770:review:4266250350`

- time: 2026-05-11T18:20:05Z  ·  kind: **pr_review**  ·  actor: sobolevn (MEMBER)  ·  authority: 2
- parent: `pr:4770`
- title: [APPROVED]

### seq 1363 · `commit:775058bdf9b6`

- time: 2026-05-11T18:20:11Z  ·  kind: **commit**  ·  actor: dependabot[bot] (BOT)  ·  authority: 4
- parent: `pr:4770`
- title: chore(deps): bump urllib3 from 2.6.3 to 2.7.0 (#4770)
- files: `uv.lock`

<details open><summary>body</summary>

````text
Bumps [urllib3](https://github.com/urllib3/urllib3) from 2.6.3 to 2.7.0.
- [Release notes](https://github.com/urllib3/urllib3/releases)
- [Changelog](https://github.com/urllib3/urllib3/blob/main/CHANGES.rst)
- [Commits](https://github.com/urllib3/urllib3/compare/2.6.3...2.7.0)

---
updated-dependencies:
- dependency-name: urllib3
  dependency-version: 2.7.0
  dependency-type: indirect
...

Signed-off-by: dependabot[bot] <support@github.com>
Co-authored-by: dependabot[bot] <49699333+dependabot[bot]@users.noreply.github.com>
````

</details>

<details><summary>diff preview</summary>

````diff
diff --git a/uv.lock b/uv.lock
index b82ee9f43..9eaed1b41 100644
--- a/uv.lock
+++ b/uv.lock
@@ -4756,11 +4756,11 @@ wheels = [
 
 [[package]]
 name = "urllib3"
-version = "2.6.3"
+version = "2.7.0"
 source = { registry = "https://pypi.org/simple" }
-sdist = { url = "https://files.pythonhosted.org/packages/c7/24/5f1b3bdffd70275f6661c76461e25f024d5a38a46f04aaca912426a2b1d3/urllib3-2.6.3.tar.gz", hash = "sha256:1b62b6884944a57dbe321509ab94fd4d3b307075e0c2eae991ac71ee15ad38ed", size = 435556, upload-time = "2026-01-07T16:24:43.925Z" }
+sdist = { url = "https://files.pythonhosted.org/packages/53/0c/06f8b233b8fd13b9e5ee11424ef85419ba0d8ba0b3138bf360be2ff56953/urllib3-2.7.0.tar.gz", hash = "sha256:231e0ec3b63ceb14667c67be60f2f2c40a518cb38b03af60abc813da26505f4c", size = 433602, upload-time = "2026-05-07T16:13:18.596Z" }
 wheels = [
-    { url = "https://files.pythonhosted.org/packages/39/08/aaaad47bc4e9dc8c725e68f9d04865dbcb2052843ff09c97b08904852d84/urllib3-2.6.3-py3-none-any.whl", hash = "sha256:bf272323e553dfb2e87d9bfd225ca7b0f467b919d7bbd355436d3fd37cb0acd4", size = 131584, upload-time = "2026-01-07T16:24:42.685Z" },
+    { url = "https://files.pythonhosted.org/packages/7f/3e/5db95bcf282c52709639744ca2a8b149baccf648e39c8cc87553df9eae0c/urllib3-2.7.0-py3-none-any.whl", hash = "sha256:9fb4c81ebbb1ce9531cce37674bbc6f1360472bc18ca9a553ede278ef7276897", size = 131087, upload-time = "2026-05-07T16:13:17.151Z" },
 ]
 
 [[package]]
````

</details>

### seq 1364 · `pr:4770:merged`

- time: 2026-05-11T18:20:11Z  ·  kind: **pr_merged**  ·  actor: dependabot[bot] (BOT)  ·  authority: 3
- title: chore(deps): bump urllib3 from 2.6.3 to 2.7.0
- files: `uv.lock`

<details open><summary>body</summary>

````text
Bumps [urllib3](https://github.com/urllib3/urllib3) from 2.6.3 to 2.7.0.
<details>
<summary>Release notes</summary>
<p><em>Sourced from <a href="https://github.com/urllib3/urllib3/releases">urllib3's releases</a>.</em></p>
<blockquote>
<h2>2.7.0</h2>
<h2>🚀 urllib3 is fundraising for HTTP/2 support</h2>
<p><a href="https://sethmlarson.dev/urllib3-is-fundraising-for-http2-support">urllib3 is raising ~$40,000 USD</a> to release HTTP/2 support and ensure long-term sustainable maintenance of the project after a sharp decline in financial support. If your company or organization uses Python and would benefit from HTTP/2 support in Requests, pip, cloud SDKs, and thousands of other projects <a href="https://opencollective.com/urllib3">please consider contributing financially</a> to ensure HTTP/2 support is developed sustainably and maintained for the long-haul.</p>
<p>Thank you for your support.</p>
<h2>Security</h2>
<p>Addressed high-severity security issues. Impact was limited to specific use cases detailed in the accompanying advisories; overall user exposure was estimated to be marginal.</p>
<ul>
<li>
<p>Decompression-bomb safeguards of the streaming API were bypassed:</p>
<ol>
<li>When <code>HTTPResponse.drain_conn()</code> was called after the response had been read and decompressed partially. (Reported by <a href="https://github.com/Cycloctane"><code>@​Cycloctane</code></a>)</li>
<li>During the second <code>HTTPResponse.read(amt=N)</code> or <code>HTTPResponse.stream(amt=N)</code> call when the response was decompressed using the official <a href="https://pypi.org/project/brotli/">Brotli</a> library. (Reported by <a href="https://github.com/kimkou2024"><code>@​kimkou2024</code></a>)</li>
</ol>
<p>See GHSA-mf9v-mfxr-j63j for details.</p>
</li>
<li>
<p>HTTP pools created using <code>ProxyManager.connection_from_url</code> did not strip sensitive headers specified in <code>Retry.remove_headers_on_redirect</code> when redirecting to a different host. (GHSA-qccp-gfcp-xxvc reported by <a href="https://github.com/christos-spearbit"><code>@​christos-spearbit</code></a>)</p>
</li>
</ul>
<h2>Deprecations and Removals</h2>
<ul>
<li>Used <code>FutureWarning</code> instead of <code>DeprecationWarning</code> for better visibility of existing deprecation notices. Rescheduled the removal of deprecated features to version 3.0. (<a href="https://redirect.github.com/urllib3/urllib3/issues/3763">urllib3/urllib3#3763</a>)</li>
<li>Removed support for end-of-life Python 3.9. (<a href="https://redirect.github.com/urllib3/urllib3/issues/3720">urllib3/urllib3#3720</a>)</li>
<li>Removed support for end-of-life PyPy3.10. (<a href="https://redirect.github.com/urllib3/urllib3/issues/4979">urllib3/urllib3#4979</a>)</li>
<li>Bumped the minimum supported pyOpenSSL version to 19.0.0. (<a href="https://redirect.github.com/urllib3/urllib3/issues/3777">urllib3/urllib3#3777</a>)</li>
</ul>
<h2>Bugfixes</h2>
<ul>
<li>Fixed a bug where <code>HTTPResponse.read(amt=None)</code> was ignoring decompressed data buffered from previous partial reads. (<a href="https://redirect.github.com/urllib3/urllib3/issues/3636">urllib3/urllib3#3636</a>)</li>
<li>Fixed a bug where <code>HTTPResponse.read()</code> could cache only part of the response after a partial read when <code>cache_content=True</code>. (<a href="https://redirect.github.com/urllib3/urllib3/issues/4967">urllib3/urllib3#4967</a>)</li>
<li>Fixed <code>HTTPResponse.stream()</code> and <code>HTTPResponse.read_chunked()</code> to handle <code>amt=0</code>. (<a href="https://redirect.github.com/urllib3/urllib3/issues/3793">urllib3/urllib3#3793</a>)</li>
<li>Updated <code>_TYPE_BODY</code> type alias to include missing <code>Iterable[str]</code>, matching the documented and runtime behavior of chunked request bodies. (<a href="https://redirect.github.com/urllib3/urllib3/issues/3798">urllib3/urllib3#3798</a>)</li>
<li>Fixed <code>LocationParseError</code> when paths resembling schemeless URIs were passed to <code>HTTPConnectionPool.urlopen()</code>. (<a href="https://redirect.github.com/urllib3/urllib3/issues/3352">urllib3/urllib3#3352</a>)</li>
<li>Fixed <code>BaseHTTPResponse.readinto()</code> type annotation to accept <code>memoryview</code> in addition to <code>bytearray</code>, matching the <code>io.RawIOBase.readinto</code> contract and enabling use with <code>io.BufferedReader</code> without type errors. (<a href="https://redirect.github.com/urllib3/urllib3/issues/3764">urllib3/urllib3#3764</a>)</li>
</ul>
</blockquote>
</details>
<details>
<summary>Changelog</summary>
<p><em>Sourced from <a href="https://github.com/urllib3/urllib3/blob/main/CHANGES.rst">urllib3's changelog</a>.</em></p>
<blockquote>
<h1>2.7.0 (2026-05-07)</h1>
<h2>Security</h2>
<p>Addressed high-severity security issues.
Impact was limited to specific use cases detailed in the accompanying
advisories; overall user exposure was estimated to be marginal.</p>
<ul>
<li>
<p>Decompression-bomb safeguards of the streaming API were bypassed:</p>
<ol>
<li>When <code>HTTPResponse.drain_conn()</code> was called after the response had been
read and decompressed partially.</li>
<li>During the second <code>HTTPResponse.read(amt=N)</code> or
<code>HTTPResponse.stream(amt=N)</code> call when the response was decompressed
using the official <code>Brotli &lt;https://pypi.org/project/brotli/&gt;</code>__ library.</li>
</ol>
<p>See <code>GHSA-mf9v-mfxr-j63j &lt;https://github.com/urllib3/urllib3/security/advisories/GHSA-mf9v-mfxr-j63j&gt;</code>__
for details.</p>
</li>
<li>
<p>HTTP pools created using <code>ProxyManager.connection_from_url</code> did not strip
sensitive headers specified in <code>Retry.remove_headers_on_redirect</code> when
redirecting to a different host.
(<code>GHSA-qccp-gfcp-xxvc &lt;https://github.com/urllib3/urllib3/security/advisories/GHSA-qccp-gfcp-xxvc&gt;</code>__)</p>
</li>
</ul>
<h2>Deprecations and Removals</h2>
<ul>
<li>Used <code>FutureWarning</code> instead of <code>DeprecationWarning</code> for better
visibility of existing deprecation notices. Rescheduled the removal of
deprecated features to version 3.0.
(<code>[#3763](https://github.com/urllib3/urllib3/issues/3763) &lt;https://github.com/urllib3/urllib3/issues/3763&gt;</code>__)</li>
<li>Removed support for end-of-life Python 3.9.
(<code>[#3720](https://github.com/urllib3/urllib3/issues/3720) &lt;https://github.com/urllib3/urllib3/issues/3720&gt;</code>__)</li>
<li>Removed support for end-of-life PyPy3.10.
(<code>[#4979](https://github.com/urllib3/urllib3/issues/4979) &lt;https://github.com/urllib3/urllib3/issues/4979&gt;</code>__)</li>
<li>Bumped the minimum supported pyOpenSSL version to 19.0.0.
(<code>[#3777](https://github.com/urllib3/urllib3/issues/3777) &lt;https://github.com/urllib3/urllib3/issues/3777&gt;</code>__)</li>
</ul>
<h2>Bugfixes</h2>
<ul>
<li>Fixed a bug where <code>HTTPResponse.read(amt=None)</code> was ignoring decompressed
data buffered from previous partial reads.
(<code>[#3636](https://github.com/urllib3/urllib3/issues/3636) &lt;https://github.com/urllib3/urllib3/issues/3636&gt;</code>__)</li>
<li>Fixed a bug where <code>HTTPResponse.read()</code> could cache only part of the
response after a partial read when <code>cache_content=True</code>.</li>
</ul>
<!-- raw HTML omitted -->
</blockquote>
<p>... (truncated)</p>
</details>
<details>
<summary>Commits</summary>
<ul>
<li><a href="https://github.com/urllib3/urllib3/commit/9a950b92d999f906b6020bb2d1076ee56cddd5d2"><code>9a950b9</code></a> Release 2.7.0</li>
<li><a href="https://github.com/urllib3/urllib3/commit/5ec0de499b9166ca71c65ab04f2a7e4eb0d66fcc"><code>5ec0de4</code></a> Merge commit from fork</li>
<li><a href="https://github.com/urllib3/urllib3/commit/2bdcc44d1e163fb5cc48a8662425e35e15adfe6a"><code>2bdcc44</code></a> Merge commit from fork</li>
<li><a href="https://github.com/urllib3/urllib3/commit/f45b0df09d8620ac6ed0491eb9362c8c87b7bc2c"><code>f45b0df</code></a> Fix a misleading example for <code>ProxyManager</code> (<a href="https://redirect.github.com/urllib3/urllib3/issues/4970">#4970</a>)</li>
<li><a href="https://github.com/urllib3/urllib3/commit/577193ca029872384f82c133449e0935f6d8a64b"><code>577193c</code></a> Switch to nightly PyPy3.11 in CI for now (<a href="https://redirect.github.com/urllib3/urllib3/issues/4984">#4984</a>)</li>
<li><a href="https://github.com/urllib3/urllib3/commit/e90af45bb006c3a452a3a21644a2681523f5c7fc"><code>e90af45</code></a> Avoid infinite loop in <code>HTTPResponse.read_chunked</code> when <code>amt=0</code> (<a href="https://redirect.github.com/urllib3/urllib3/issues/4974">#4974</a>)</li>
<li><a href="https://github.com/urllib3/urllib3/commit/67ed74fdaec6659a6534621ec8e3aaaa6f976210"><code>67ed74f</code></a> Bump dev dependencies (<a href="https://redirect.github.com/urllib3/urllib3/issues/4972">#4972</a>)</li>
<li><a href="https://github.com/urllib3/urllib3/commit/3abd481097b54d87b574ac7ea593c3f40938a84d"><code>3abd481</code></a> Upgrade mypy to version 1.20.2 (<a href="https://redirect.github.com/urllib3/urllib3/issues/4978">#4978</a>)</li>
<li><a href="https://github.com/urllib3/urllib3/commit/2b8725dfcac4f21d4d93cc0cc3a64a33af08f890"><code>2b8725d</code></a> Drop support for EOL PyPy3.10 (<a href="https://redirect.github.com/urllib3/urllib3/issues/4979">#4979</a>)</li>
<li><a href="https://github.com/urllib3/urllib3/commit/2944b2a0a6c573f5548a39cfd17196f98ee21b33"><code>2944b2a</code></a> Upgrade <code>setup-chrome</code> and <code>setup-firefox</code> to fix warnings (<a href="https://redirect.github.com/urllib3/urllib3/issues/4973">#4973</a>)</li>
<li>Additional commits viewable in <a href="https://github.com/urllib3/urllib3/compare/2.6.3...2.7.0">compare view</a></li>
</ul>
</details>
<br />


[![Dependabot compatibility score](https://dependabot-badges.githubapp.com/badges/compatibility_score?dependency-name=urllib3&package-manager=uv&previous-version=2.6.3&new-version=2.7.0)](https://docs.github.com/en/github/managing-security-vulnerabilities/about-dependabot-security-updates#about-compatibility-scores)

Dependabot will resolve any conflicts with this PR as long as you don't alter it yourself. You can also trigger a rebase manually by commenting `@dependabot rebase`.

[//]: # (dependabot-automerge-start)
[//]: # (dependabot-automerge-end)

---

<details>
<summary>Dependabot commands and options</summary>
<br />

You can trigger Dependabot actions by commenting on this PR:
- `@dependabot rebase` will rebase this PR
- `@dependabot recreate` will recreate this PR, overwriting any edits that have been made to it
- `@dependabot show <dependency name> ignore conditions` will show all of the ignore conditions of the specified dependency
- `@dependabot ignore this major version` will close this PR and stop Dependabot creating any more for this major version (unless you reopen the PR or upgrade to it yourself)
- `@dependabot ignore this minor version` will close this PR and stop Dependabot creating any more for this minor version (unless you reopen the PR or upgrade to it yourself)
- `@dependabot ignore this dependency` will close this PR and stop Dependabot creating any more for this dependency (unless you reopen the PR or upgrade to it yourself)
You can disable automated security fix PRs for this repo from the [Security Alerts page](https://github.com/litestar-org/litestar/network/alerts).

</details>

<!-- docs-preview -->

<hr>
📚 Documentation preview 📚: <a href="https://litestar-org.github.io/litestar-docs-preview/4770">https://litestar-org.github.io/litestar-docs-preview/4770</a>
````

</details>

<details><summary>diff preview</summary>

````diff
diff --git a/uv.lock b/uv.lock
index b82ee9f43..9eaed1b41 100644
--- a/uv.lock
+++ b/uv.lock
@@ -4756,11 +4756,11 @@ wheels = [
 
 [[package]]
 name = "urllib3"
-version = "2.6.3"
+version = "2.7.0"
 source = { registry = "https://pypi.org/simple" }
-sdist = { url = "https://files.pythonhosted.org/packages/c7/24/5f1b3bdffd70275f6661c76461e25f024d5a38a46f04aaca912426a2b1d3/urllib3-2.6.3.tar.gz", hash = "sha256:1b62b6884944a57dbe321509ab94fd4d3b307075e0c2eae991ac71ee15ad38ed", size = 435556, upload-time = "2026-01-07T16:24:43.925Z" }
+sdist = { url = "https://files.pythonhosted.org/packages/53/0c/06f8b233b8fd13b9e5ee11424ef85419ba0d8ba0b3138bf360be2ff56953/urllib3-2.7.0.tar.gz", hash = "sha256:231e0ec3b63ceb14667c67be60f2f2c40a518cb38b03af60abc813da26505f4c", size = 433602, upload-time = "2026-05-07T16:13:18.596Z" }
 wheels = [
-    { url = "https://files.pythonhosted.org/packages/39/08/aaaad47bc4e9dc8c725e68f9d04865dbcb2052843ff09c97b08904852d84/urllib3-2.6.3-py3-none-any.whl", hash = "sha256:bf272323e553dfb2e87d9bfd225ca7b0f467b919d7bbd355436d3fd37cb0acd4", size = 131584, upload-time = "2026-01-07T16:24:42.685Z" },
+    { url = "https://files.pythonhosted.org/packages/7f/3e/5db95bcf282c52709639744ca2a8b149baccf648e39c8cc87553df9eae0c/urllib3-2.7.0-py3-none-any.whl", hash = "sha256:9fb4c81ebbb1ce9531cce37674bbc6f1360472bc18ca9a553ede278ef7276897", size = 131087, upload-time = "2026-05-07T16:13:17.151Z" },
 ]
 
 [[package]]
````

</details>

### seq 1365 · `pr:4762:review:4267196182`

- time: 2026-05-11T20:33:28Z  ·  kind: **pr_review**  ·  actor: provinzkraut (MEMBER)  ·  authority: 2
- parent: `pr:4762`
- title: [APPROVED]

### seq 1366 · `pr:4758:review_comment:3221968793`

- time: 2026-05-11T20:33:52Z  ·  kind: **comment**  ·  actor: provinzkraut (MEMBER)  ·  authority: 2
- parent: `pr:4758`
- files: `docs/release-notes/changelog.rst`

<details open><summary>body</summary>

````text
PRs against `v2` should not have a manually created changelog entry
````

</details>

### seq 1367 · `pr:4764:review:4267203523`

- time: 2026-05-11T20:34:37Z  ·  kind: **pr_review**  ·  actor: provinzkraut (MEMBER)  ·  authority: 2
- parent: `pr:4764`
- title: [APPROVED]

### seq 1368 · `pr:4759:review_comment:3221978228`

- time: 2026-05-11T20:35:34Z  ·  kind: **comment**  ·  actor: provinzkraut (MEMBER)  ·  authority: 2
- parent: `pr:4759`
- edited: yes (only the final text is available)
- files: `docs/release-notes/changelog.rst`

<details open><summary>body</summary>

````text
No manually created changelog for `v2` branches
````

</details>

### seq 1369 · `pr:4759:review_comment:3221983521`

- time: 2026-05-11T20:36:31Z  ·  kind: **comment**  ·  actor: provinzkraut (MEMBER)  ·  authority: 2
- parent: `pr:4759`
- edited: yes (only the final text is available)
- files: `docs/usage/middleware/builtin-middleware.rst`

<details open><summary>body</summary>

````text
This seems unrelated?
````

</details>

### seq 1370 · `pr:4759:review:4267209767`

- time: 2026-05-11T20:38:07Z  ·  kind: **pr_review**  ·  actor: provinzkraut (MEMBER)  ·  authority: 2
- parent: `pr:4759`
- title: [CHANGES_REQUESTED]

### seq 1371 · `pr:4759:review_comment:3222142071`

- time: 2026-05-11T21:05:27Z  ·  kind: **comment**  ·  actor: cofin (MEMBER)  ·  authority: 2
- parent: `pr:4759`
- edited: yes (only the final text is available)
- files: `docs/usage/middleware/builtin-middleware.rst`

<details open><summary>body</summary>

````text
It's there, but there is an issue with the autodocs on AA.  I've opened an issue to fix this (and several other similar issues) at AA.
````

</details>


---

## ⟶ checkpoint 1 (as_of 2026-05-11T21:05:27Z)

---

### seq 1372 · `commit:2a1f093f47ac`

- time: 2026-05-11T21:06:45Z  ·  kind: **commit**  ·  actor: cofin (-)  ·  authority: 4
- parent: `pr:4764`
- title: feat(mako): migrate litestar.contrib.mako to litestar.plugins.mako (#4764)
- files: `docs/conf.py`, `docs/examples/plugins/flash_messages/mako.py`, `docs/examples/templating/engine_instance_mako.py`, `docs/examples/templating/returning_templates_mako.py`, `docs/examples/templating/template_engine_mako.py`, `docs/examples/templating/template_functions_mako.py`, `docs/reference/contrib/index.rst`, `docs/reference/contrib/mako.rst`, `docs/reference/plugins/index.rst`, `docs/reference/plugins/mako.rst`, `litestar/plugins/mako.py`, `tests/unit/test_middleware/test_csrf_middleware.py`, `tests/unit/test_plugins/test_flash.py`, `tests/unit/test_plugins/test_mako.py`, `tests/unit/test_template/test_built_in.py` … (+4)

<details open><summary>body</summary>

````text
Moves the Mako template engine integration from `litestar.contrib.mako` to `litestar.plugins.mako`, and removes the contrib path on `main`. A follow-up PR onto `v2` will add a deprecation shim, giving 2.x users a migration window. Same shape as the OTel split (#4691 + #4759) and the repository split (#4735 + #4758).

Implementation reference: PR #4753 by @xronocode. Every commit carries a co-author trailer.

Salvages the contrib tests into `tests/unit/test_plugins/test_mako.py`, migrates every internal call site (csrf middleware, flash, template suite), and adds `docs/reference/plugins/mako.rst`.

Closes #4717.

Co-authored-by: xronocode <myevdokimov@gmail.com>
````

</details>

<details><summary>diff preview</summary>

````diff
diff --git a/docs/conf.py b/docs/conf.py
index 89539db7b..cad6c157b 100644
--- a/docs/conf.py
+++ b/docs/conf.py
@@ -104,6 +104,8 @@ nitpick_ignore = [
     (PY_CLASS, "abc.Collection"),
     (PY_CLASS, "advanced_alchemy.utils.dataclass.Empty"),
     (PY_CLASS, "jinja2.environment.Environment"),
+    (PY_CLASS, "mako.lookup.TemplateLookup"),
+    (PY_CLASS, "mako.template.Template"),
     (PY_CLASS, "minijinja.Environment"),
     (PY_CLASS, "pydantic.BaseModel"),
     (PY_CLASS, "pydantic.generics.GenericModel"),
@@ -143,6 +145,7 @@ nitpick_ignore = [
     (PY_OBJ, "litestar.template.base.ContextType_co"),
     (PY_CLASS, "litestar.template.base.TemplateType_co"),
     (PY_CLASS, "litestar.template.base.ContextType_co"),
+    (PY_CLASS, "litestar.template.base.ContextType"),
     (PY_CLASS, "litestar.template.base.R"),
     # intentionally undocumented
     (PY_CLASS, "BacklogStrategy"),
@@ -189,7 +192,7 @@ nitpick_ignore = [
     (PY_CLASS, "P.args"),
     (PY_CLASS, "P.kwargs"),
     (PY_CLASS, "litestar.contrib.jinja.P"),
-    (PY_CLASS, "litestar.contrib.mako.P"),
+    (PY_CLASS, "litestar.plugins.mako.P"),
     (PY_CLASS, "MiniJinjaTemplate"),
     (PY_CLASS, "litestar.plugins.minijinja.MiniJinjaTemplate"),
     (PY_CLASS, "JWTDecodeOptions"),
diff --git a/docs/examples/plugins/flash_messages/mako.py b/docs/examples/plugins/flash_messages/mako.py
index 7bc9c637e..1c4801091 100644
--- a/docs/examples/plugins/flash_messages/mako.py
+++ b/docs/examples/plugins/flash_messages/mako.py
@@ -1,7 +1,7 @@
 from litestar import Litestar
-from litestar.contrib.mako import MakoTemplateEngine
 from litestar.middleware.session.server_side import ServerSideSessionConfig
 from litestar.plugins.flash import FlashConfig, FlashPlugin
+from litestar.plugins.mako import MakoTemplateEngine
 from litestar.template.config import TemplateConfig
 
 template_config = TemplateConfig(engine=MakoTemplateEngine, directory="templates")
diff --git a/docs/examples/templating/engine_instance_mako.py b/docs/examples/templating/engine_instance_mako.py
index 8637bfb5f..d28a8acb6 100644
--- a/docs/examples/templating/engine_instance_mako.py
+++ b/docs/examples/templating/engine_instance_mako.py
@@ -1,4 +1,4 @@
-from litestar.contrib.mako import MakoTemplateEngine
+from litestar.plugins.mako import MakoTemplateEngine
 from litestar.template.config import TemplateConfig
 
 template_config = TemplateConfig(engine=MakoTemplateEngine, directory="templates")
diff --git a/docs/examples/templating/returning_templates_mako.py b/docs/examples/templating/returning_templates_mako.py
index 0c3d57146..00f232086 100644
--- a/docs/examples/templating/returning_templates_mako.py
+++ b/docs/examples/templating/returning_templates_mako.py
@@ -3,7 +3,7 @@ from __future__ import annotations
 from pathlib import Path
 
[321 more diff lines in the event store]
````

</details>

### seq 1373 · `pr:4764:merged`

- time: 2026-05-11T21:06:45Z  ·  kind: **pr_merged**  ·  actor: cofin (-)  ·  authority: 3
- title: feat(mako): migrate litestar.contrib.mako to litestar.plugins.mako
- files: `docs/conf.py`, `docs/examples/plugins/flash_messages/mako.py`, `docs/examples/templating/engine_instance_mako.py`, `docs/examples/templating/returning_templates_mako.py`, `docs/examples/templating/template_engine_mako.py`, `docs/examples/templating/template_functions_mako.py`, `docs/reference/contrib/index.rst`, `docs/reference/contrib/mako.rst`, `docs/reference/plugins/index.rst`, `docs/reference/plugins/mako.rst`, `litestar/plugins/mako.py`, `tests/unit/test_middleware/test_csrf_middleware.py`, `tests/unit/test_plugins/test_flash.py`, `tests/unit/test_plugins/test_mako.py`, `tests/unit/test_template/test_built_in.py` … (+4)

<details open><summary>body</summary>

````text
Moves the Mako template engine integration from `litestar.contrib.mako` to `litestar.plugins.mako`, and removes the contrib path on `main`. A follow-up PR onto `v2` will add a deprecation shim, giving 2.x users a migration window. Same shape as the OTel split (#4691 + #4759) and the repository split (#4735 + #4758).

Implementation reference: PR #4753 by @xronocode. Every commit carries a co-author trailer.

Salvages the contrib tests into `tests/unit/test_plugins/test_mako.py`, migrates every internal call site (csrf middleware, flash, template suite), and adds `docs/reference/plugins/mako.rst`.

Closes #4717.


<!-- docs-preview -->

<hr>
📚 Documentation preview 📚: <a href="https://litestar-org.github.io/litestar-docs-preview/4764">https://litestar-org.github.io/litestar-docs-preview/4764</a>
````

</details>

<details><summary>diff preview</summary>

````diff
diff --git a/docs/conf.py b/docs/conf.py
index 89539db7b..cad6c157b 100644
--- a/docs/conf.py
+++ b/docs/conf.py
@@ -104,6 +104,8 @@ nitpick_ignore = [
     (PY_CLASS, "abc.Collection"),
     (PY_CLASS, "advanced_alchemy.utils.dataclass.Empty"),
     (PY_CLASS, "jinja2.environment.Environment"),
+    (PY_CLASS, "mako.lookup.TemplateLookup"),
+    (PY_CLASS, "mako.template.Template"),
     (PY_CLASS, "minijinja.Environment"),
     (PY_CLASS, "pydantic.BaseModel"),
     (PY_CLASS, "pydantic.generics.GenericModel"),
@@ -143,6 +145,7 @@ nitpick_ignore = [
     (PY_OBJ, "litestar.template.base.ContextType_co"),
     (PY_CLASS, "litestar.template.base.TemplateType_co"),
     (PY_CLASS, "litestar.template.base.ContextType_co"),
+    (PY_CLASS, "litestar.template.base.ContextType"),
     (PY_CLASS, "litestar.template.base.R"),
     # intentionally undocumented
     (PY_CLASS, "BacklogStrategy"),
@@ -189,7 +192,7 @@ nitpick_ignore = [
     (PY_CLASS, "P.args"),
     (PY_CLASS, "P.kwargs"),
     (PY_CLASS, "litestar.contrib.jinja.P"),
-    (PY_CLASS, "litestar.contrib.mako.P"),
+    (PY_CLASS, "litestar.plugins.mako.P"),
     (PY_CLASS, "MiniJinjaTemplate"),
     (PY_CLASS, "litestar.plugins.minijinja.MiniJinjaTemplate"),
     (PY_CLASS, "JWTDecodeOptions"),
diff --git a/docs/examples/plugins/flash_messages/mako.py b/docs/examples/plugins/flash_messages/mako.py
index 7bc9c637e..1c4801091 100644
--- a/docs/examples/plugins/flash_messages/mako.py
+++ b/docs/examples/plugins/flash_messages/mako.py
@@ -1,7 +1,7 @@
 from litestar import Litestar
-from litestar.contrib.mako import MakoTemplateEngine
 from litestar.middleware.session.server_side import ServerSideSessionConfig
 from litestar.plugins.flash import FlashConfig, FlashPlugin
+from litestar.plugins.mako import MakoTemplateEngine
 from litestar.template.config import TemplateConfig
 
 template_config = TemplateConfig(engine=MakoTemplateEngine, directory="templates")
diff --git a/docs/examples/templating/engine_instance_mako.py b/docs/examples/templating/engine_instance_mako.py
index 8637bfb5f..d28a8acb6 100644
--- a/docs/examples/templating/engine_instance_mako.py
+++ b/docs/examples/templating/engine_instance_mako.py
@@ -1,4 +1,4 @@
-from litestar.contrib.mako import MakoTemplateEngine
+from litestar.plugins.mako import MakoTemplateEngine
 from litestar.template.config import TemplateConfig
 
 template_config = TemplateConfig(engine=MakoTemplateEngine, directory="templates")
diff --git a/docs/examples/templating/returning_templates_mako.py b/docs/examples/templating/returning_templates_mako.py
index 0c3d57146..00f232086 100644
--- a/docs/examples/templating/returning_templates_mako.py
+++ b/docs/examples/templating/returning_templates_mako.py
@@ -3,7 +3,7 @@ from __future__ import annotations
 from pathlib import Path
 
[321 more diff lines in the event store]
````

</details>

### seq 1374 · `issue:4717:closed:25402460591`

- time: 2026-05-11T21:06:47Z  ·  kind: **issue_closed**  ·  actor: cofin (-)  ·  authority: 1
- parent: `issue:4717`
- title: feat(mako): deprecate litestar.contrib.mako and migrate to litestar.plugins.mako

### seq 1375 · `pr:4755:comment:4431020176`

- time: 2026-05-12T13:35:59Z  ·  kind: **comment**  ·  actor: kimjune01 (NONE)  ·  authority: 1
- parent: `pr:4755`
- edited: yes (only the final text is available)

<details open><summary>body</summary>

````text
Sorry for the noise. If you'd like to automatically block and ban AI PRs before they reach your review queue, here's a GitHub Action that catches all the common patterns: https://github.com/kimjune01/sweep/blob/master/action.yml
````

</details>

### seq 1376 · `pr:4755:comment:4431040254`

- time: 2026-05-12T13:38:09Z  ·  kind: **comment**  ·  actor: sobolevn (MEMBER)  ·  authority: 2
- parent: `pr:4755`

<details open><summary>body</summary>

````text
@kimjune01 are you suggesting to use AI to detect AI PRs? :)
````

</details>

### seq 1377 · `pr:4755:comment:4436747572`

- time: 2026-05-13T02:56:13Z  ·  kind: **comment**  ·  actor: kimjune01 (NONE)  ·  authority: 1
- parent: `pr:4755`

<details open><summary>body</summary>

````text
@sobolevn AI is optional. Most of the work is happening as a shell script. give it a skim!
````

</details>

### seq 1378 · `pr:4771:review:4279454825`

- time: 2026-05-13T07:43:15Z  ·  kind: **pr_review**  ·  actor: sobolevn (MEMBER)  ·  authority: 2
- parent: `pr:4771`
- title: [APPROVED]

### seq 1379 · `commit:91b1401f5e0f`

- time: 2026-05-13T07:43:21Z  ·  kind: **commit**  ·  actor: dependabot[bot] (BOT)  ·  authority: 4
- parent: `pr:4771`
- title: chore(deps): bump actions/create-github-app-token from 3 to 3.1.1 (#4771)
- files: `.github/workflows/docs-preview.yml`

<details open><summary>body</summary>

````text
Bumps [actions/create-github-app-token](https://github.com/actions/create-github-app-token) from 3 to 3.1.1.
- [Release notes](https://github.com/actions/create-github-app-token/releases)
- [Changelog](https://github.com/actions/create-github-app-token/blob/main/CHANGELOG.md)
- [Commits](https://github.com/actions/create-github-app-token/compare/v3...v3.1.1)

---
updated-dependencies:
- dependency-name: actions/create-github-app-token
  dependency-version: 3.1.1
  dependency-type: direct:production
  update-type: version-update:semver-minor
...

Signed-off-by: dependabot[bot] <support@github.com>
Co-authored-by: dependabot[bot] <49699333+dependabot[bot]@users.noreply.github.com>
````

</details>

<details><summary>diff preview</summary>

````diff
diff --git a/.github/workflows/docs-preview.yml b/.github/workflows/docs-preview.yml
index 3f574e5cf..c1fd26c61 100644
--- a/.github/workflows/docs-preview.yml
+++ b/.github/workflows/docs-preview.yml
@@ -38,7 +38,7 @@ jobs:
 
       - name: Generate GitHub App Token
         id: generate-token
-        uses: actions/create-github-app-token@v3
+        uses: actions/create-github-app-token@v3.1.1
         with:
           app-id: ${{ secrets.APP_ID }}
           private-key: ${{ secrets.APP_PRIVATE_KEY }}
````

</details>

### seq 1380 · `pr:4771:merged`

- time: 2026-05-13T07:43:21Z  ·  kind: **pr_merged**  ·  actor: dependabot[bot] (BOT)  ·  authority: 3
- title: chore(deps): bump actions/create-github-app-token from 3 to 3.1.1
- files: `.github/workflows/docs-preview.yml`

<details open><summary>body</summary>

````text
Bumps [actions/create-github-app-token](https://github.com/actions/create-github-app-token) from 3 to 3.1.1.
<details>
<summary>Release notes</summary>
<p><em>Sourced from <a href="https://github.com/actions/create-github-app-token/releases">actions/create-github-app-token's releases</a>.</em></p>
<blockquote>
<h2>v3.1.1</h2>
<h2><a href="https://github.com/actions/create-github-app-token/compare/v3.1.0...v3.1.1">3.1.1</a> (2026-04-11)</h2>
<h3>Bug Fixes</h3>
<ul>
<li>improve error message when app identifier is empty (<a href="https://redirect.github.com/actions/create-github-app-token/issues/362">#362</a>) (<a href="https://github.com/actions/create-github-app-token/commit/07e2b760664f080c40eec4eacf7477256582db36">07e2b76</a>), closes <a href="https://redirect.github.com/actions/create-github-app-token/issues/249">#249</a></li>
</ul>
<h2>v3.1.0</h2>
<h1><a href="https://github.com/actions/create-github-app-token/compare/v3.0.0...v3.1.0">3.1.0</a> (2026-04-11)</h1>
<h3>Bug Fixes</h3>
<ul>
<li><strong>deps:</strong> bump p-retry from 7.1.1 to 8.0.0 (<a href="https://redirect.github.com/actions/create-github-app-token/issues/357">#357</a>) (<a href="https://github.com/actions/create-github-app-token/commit/3bbe07d928e2d6c30bf3e37c6b89edbc4045facf">3bbe07d</a>)</li>
</ul>
<h3>Features</h3>
<ul>
<li>add <code>client-id</code> input and deprecate <code>app-id</code> (<a href="https://redirect.github.com/actions/create-github-app-token/issues/353">#353</a>) (<a href="https://github.com/actions/create-github-app-token/commit/e6bd4e6970172bed9fe138b2eaf4cbffa4cca8f9">e6bd4e6</a>)</li>
<li>update permission inputs (<a href="https://redirect.github.com/actions/create-github-app-token/issues/358">#358</a>) (<a href="https://github.com/actions/create-github-app-token/commit/076e9480ca6e9633bff412d05eff0fc2f1e7d2be">076e948</a>)</li>
</ul>
</blockquote>
</details>
<details>
<summary>Changelog</summary>
<p><em>Sourced from <a href="https://github.com/actions/create-github-app-token/blob/main/CHANGELOG.md">actions/create-github-app-token's changelog</a>.</em></p>
<blockquote>
<h1>Changelog</h1>
<h2><a href="https://github.com/actions/create-github-app-token/compare/v3.1.1...v3.2.0">3.2.0</a> (2026-05-12)</h2>
<h3>Features</h3>
<ul>
<li>add support for enterprise-level GitHub Apps (<a href="https://redirect.github.com/actions/create-github-app-token/issues/263">#263</a>) (<a href="https://github.com/actions/create-github-app-token/commit/952a2a7073df6bfa5f49bc469ec895b6ec1acea4">952a2a7</a>)</li>
<li>support full repository names in <code>repositories</code> input (<a href="https://redirect.github.com/actions/create-github-app-token/issues/372">#372</a>) (<a href="https://github.com/actions/create-github-app-token/commit/85eb8dd41472213aed25d1a126460e0069138ab6">85eb8dd</a>)</li>
</ul>
<h3>Bug Fixes</h3>
<ul>
<li><strong>deps:</strong> bump <code>@​actions/core</code> from 3.0.0 to 3.0.1 in the production-dependencies group (<a href="https://redirect.github.com/actions/create-github-app-token/issues/364">#364</a>) (<a href="https://github.com/actions/create-github-app-token/commit/43e5c345bfd4d4f3ecea019ad0042001a09dd857">43e5c34</a>)</li>
<li>validate private-key input (<a href="https://redirect.github.com/actions/create-github-app-token/issues/376">#376</a>) (<a href="https://github.com/actions/create-github-app-token/commit/f24bbd89643991c0de27ae823c01791b2c6bafdd">f24bbd8</a>)</li>
</ul>
</blockquote>
</details>
<details>
<summary>Commits</summary>
<ul>
<li><a href="https://github.com/actions/create-github-app-token/commit/3870dc3051e3f1fc3a2faa17bcbb00f31fe1dd6c"><code>3870dc3</code></a> Rename end-to-end proxy job in test workflow</li>
<li><a href="https://github.com/actions/create-github-app-token/commit/4451bcbc139f8124b0bf04f968ea2586b17df458"><code>4451bcb</code></a> fix!: require <code>NODE_USE_ENV_PROXY</code> for proxy support (<a href="https://redirect.github.com/actions/create-github-app-token/issues/342">#342</a>)</li>
<li><a href="https://github.com/actions/create-github-app-token/commit/dce0ab05f36f30b22fd14289fd36655c618e4e8e"><code>dce0ab0</code></a> fix: remove custom proxy handling (<a href="https://redirect.github.com/actions/create-github-app-token/issues/143">#143</a>)</li>
<li><a href="https://github.com/actions/create-github-app-token/commit/2e564a0bb8e7cc2b907b2401a2afe177882d4325"><code>2e564a0</code></a> feat!: node 24 support (<a href="https://redirect.github.com/actions/create-github-app-token/issues/275">#275</a>)</li>
<li><a href="https://github.com/actions/create-github-app-token/commit/fee1f7d63c2ff003460e3d139729b119787bc349"><code>fee1f7d</code></a> build(release): 2.2.2 [skip ci]</li>
<li><a href="https://github.com/actions/create-github-app-token/commit/6bda5bc1410576b9a0879ce6076d53345485bba9"><code>6bda5bc</code></a> fix(deps): bump the production-dependencies group with 4 updates (<a href="https://redirect.github.com/actions/create-github-app-token/issues/336">#336</a>)</li>
<li><a href="https://github.com/actions/create-github-app-token/commit/b04413352d4644ac2131b9a90c074f5e93ca18a1"><code>b044133</code></a> fix(deps): bump <code>@​actions/core</code> from 1.11.1 to 3.0.0 (<a href="https://redirect.github.com/actions/create-github-app-token/issues/337">#337</a>)</li>
<li><a href="https://github.com/actions/create-github-app-token/commit/5cbc65624c9ddc4589492bda7c8b146223e8c3e4"><code>5cbc656</code></a> fix(deps): bump minimatch from 9.0.5 to 9.0.9 (<a href="https://redirect.github.com/actions/create-github-app-token/issues/335">#335</a>)</li>
<li><a href="https://github.com/actions/create-github-app-token/commit/b4f638f48ee0dcdbb0bc646c48e4cb2a2de847fe"><code>b4f638f</code></a> fix(deps): bump undici from 7.16.0 to 7.18.2 (<a href="https://redirect.github.com/actions/create-github-app-token/issues/323">#323</a>)</li>
<li><a href="https://github.com/actions/create-github-app-token/commit/efd9eb067417d7ac746448a06b10b78960f9dd52"><code>efd9eb0</code></a> build(deps-dev): bump tar from 7.4.3 to 7.5.11 (<a href="https://redirect.github.com/actions/create-github-app-token/issues/341">#341</a>)</li>
<li>Additional commits viewable in <a href="https://github.com/actions/create-github-app-token/compare/v3...v3.1.1">compare view</a></li>
</ul>
</details>
<br />


[![Dependabot compatibility score](https://dependabot-badges.githubapp.com/badges/compatibility_score?dependency-name=actions/create-github-app-token&package-manager=github_actions&previous-version=3&new-version=3.1.1)](https://docs.github.com/en/github/managing-security-vulnerabilities/about-dependabot-security-updates#about-compatibility-scores)

Dependabot will resolve any conflicts with this PR as long as you don't alter it yourself. You can also trigger a rebase manually by commenting `@dependabot rebase`.

[//]: # (dependabot-automerge-start)
[//]: # (dependabot-automerge-end)

---

<details>
<summary>Dependabot commands and options</summary>
<br />

You can trigger Dependabot actions by commenting on this PR:
- `@dependabot rebase` will rebase this PR
- `@dependabot recreate` will recreate this PR, overwriting any edits that have been made to it
- `@dependabot show <dependency name> ignore conditions` will show all of the ignore conditions of the specified dependency
- `@dependabot ignore this major version` will close this PR and stop Dependabot creating any more for this major version (unless you reopen the PR or upgrade to it yourself)
- `@dependabot ignore this minor version` will close this PR and stop Dependabot creating any more for this minor version (unless you reopen the PR or upgrade to it yourself)
- `@dependabot ignore this dependency` will close this PR and stop Dependabot creating any more for this dependency (unless you reopen the PR or upgrade to it yourself)


</details>

<!-- docs-preview -->

<hr>
📚 Documentation preview 📚: <a href="https://litestar-org.github.io/litestar-docs-preview/4771">https://litestar-org.github.io/litestar-docs-preview/4771</a>
````

</details>

<details><summary>diff preview</summary>

````diff
diff --git a/.github/workflows/docs-preview.yml b/.github/workflows/docs-preview.yml
index 3f574e5cf..c1fd26c61 100644
--- a/.github/workflows/docs-preview.yml
+++ b/.github/workflows/docs-preview.yml
@@ -38,7 +38,7 @@ jobs:
 
       - name: Generate GitHub App Token
         id: generate-token
-        uses: actions/create-github-app-token@v3
+        uses: actions/create-github-app-token@v3.1.1
         with:
           app-id: ${{ secrets.APP_ID }}
           private-key: ${{ secrets.APP_PRIVATE_KEY }}
````

</details>

### seq 1381 · `pr:4772:review:4280990828`

- time: 2026-05-13T11:20:57Z  ·  kind: **pr_review**  ·  actor: sobolevn (MEMBER)  ·  authority: 2
- parent: `pr:4772`
- title: [APPROVED]

### seq 1382 · `commit:7c52c671cd33`

- time: 2026-05-13T11:21:08Z  ·  kind: **commit**  ·  actor: dependabot[bot] (BOT)  ·  authority: 4
- parent: `pr:4772`
- title: chore(deps): bump ujson from 5.12.0 to 5.12.1 (#4772)
- files: `uv.lock`

<details open><summary>body</summary>

````text
Bumps [ujson](https://github.com/ultrajson/ultrajson) from 5.12.0 to 5.12.1.
- [Release notes](https://github.com/ultrajson/ultrajson/releases)
- [Commits](https://github.com/ultrajson/ultrajson/compare/5.12.0...5.12.1)

---
updated-dependencies:
- dependency-name: ujson
  dependency-version: 5.12.1
  dependency-type: indirect
...

Signed-off-by: dependabot[bot] <support@github.com>
Co-authored-by: dependabot[bot] <49699333+dependabot[bot]@users.noreply.github.com>
````

</details>

<details><summary>diff preview</summary>

````diff
diff --git a/uv.lock b/uv.lock
index 9eaed1b41..104b74184 100644
--- a/uv.lock
+++ b/uv.lock
@@ -4682,76 +4682,74 @@ wheels = [
 
 [[package]]
 name = "ujson"
-version = "5.12.0"
-source = { registry = "https://pypi.org/simple" }
-sdist = { url = "https://files.pythonhosted.org/packages/cb/3e/c35530c5ffc25b71c59ae0cd7b8f99df37313daa162ce1e2f7925f7c2877/ujson-5.12.0.tar.gz", hash = "sha256:14b2e1eb528d77bc0f4c5bd1a7ebc05e02b5b41beefb7e8567c9675b8b13bcf4", size = 7158451, upload-time = "2026-03-11T22:19:30.397Z" }
-wheels = [
-    { url = "https://files.pythonhosted.org/packages/10/22/fd22e2f6766bae934d3050517ca47d463016bd8688508d1ecc1baa18a7ad/ujson-5.12.0-cp311-cp311-macosx_10_9_x86_64.whl", hash = "sha256:58a11cb49482f1a095a2bd9a1d81dd7c8fb5d2357f959ece85db4e46a825fd00", size = 56139, upload-time = "2026-03-11T22:18:04.591Z" },
-    { url = "https://files.pythonhosted.org/packages/c6/fd/6839adff4fc0164cbcecafa2857ba08a6eaeedd7e098d6713cb899a91383/ujson-5.12.0-cp311-cp311-macosx_11_0_arm64.whl", hash = "sha256:9b3cf13facf6f77c283af0e1713e5e8c47a0fe295af81326cb3cb4380212e797", size = 53836, upload-time = "2026-03-11T22:18:05.662Z" },
-    { url = "https://files.pythonhosted.org/packages/f9/b0/0c19faac62d68ceeffa83a08dc3d71b8462cf5064d0e7e0b15ba19898dad/ujson-5.12.0-cp311-cp311-manylinux_2_24_aarch64.manylinux_2_28_aarch64.whl", hash = "sha256:fb94245a715b4d6e24689de12772b85329a1f9946cbf6187923a64ecdea39e65", size = 57851, upload-time = "2026-03-11T22:18:06.744Z" },
-    { url = "https://files.pythonhosted.org/packages/04/f6/e7fd283788de73b86e99e08256726bb385923249c21dcd306e59d532a1a1/ujson-5.12.0-cp311-cp311-manylinux_2_24_i686.manylinux_2_28_i686.whl", hash = "sha256:0fe6b8b8968e11dd9b2348bd508f0f57cf49ab3512064b36bc4117328218718e", size = 59906, upload-time = "2026-03-11T22:18:07.791Z" },
-    { url = "https://files.pythonhosted.org/packages/d7/3a/b100735a2b43ee6e8fe4c883768e362f53576f964d4ea841991060aeaf35/ujson-5.12.0-cp311-cp311-manylinux_2_24_x86_64.manylinux_2_28_x86_64.whl", hash = "sha256:89e302abd3749f6d6699691747969a5d85f7c73081d5ed7e2624c7bd9721a2ab", size = 57409, upload-time = "2026-03-11T22:18:08.79Z" },
-    { url = "https://files.pythonhosted.org/packages/5c/fa/f97cc20c99ca304662191b883ae13ae02912ca7244710016ba0cb8a5be34/ujson-5.12.0-cp311-cp311-musllinux_1_2_aarch64.whl", hash = "sha256:0727363b05ab05ee737a28f6200dc4078bce6b0508e10bd8aab507995a15df61", size = 1037339, upload-time = "2026-03-11T22:18:10.424Z" },
-    { url = "https://files.pythonhosted.org/packages/10/7a/53ddeda0ffe1420db2f9999897b3cbb920fbcff1849d1f22b196d0f34785/ujson-5.12.0-cp311-cp311-musllinux_1_2_i686.whl", hash = "sha256:b62cb9a7501e1f5c9ffe190485501349c33e8862dde4377df774e40b8166871f", size = 1196625, upload-time = "2026-03-11T22:18:11.82Z" },
-    { url = "https://files.pythonhosted.org/packages/0d/1a/4c64a6bef522e9baf195dd5be151bc815cd4896c50c6e2489599edcda85f/ujson-5.12.0-cp311-cp311-musllinux_1_2_x86_64.whl", hash = "sha256:a6ec5bf6bc361f2f0f9644907a36ce527715b488988a8df534120e5c34eeda94", size = 1089669, upload-time = "2026-03-11T22:18:13.343Z" },
-    { url = "https://files.pythonhosted.org/packages/18/11/8ccb109f5777ec0d9fb826695a9e2ac36ae94c1949fc8b1e4d23a5bd067a/ujson-5.12.0-cp311-cp311-win32.whl", hash = "sha256:006428d3813b87477d72d306c40c09f898a41b968e57b15a7d88454ecc42a3fb", size = 39648, upload-time = "2026-03-11T22:18:14.785Z" },
-    { url = "https://files.pythonhosted.org/packages/6f/e3/87fc4c27b20d5125cff7ce52d17ea7698b22b74426da0df238e3efcb0cf2/ujson-5.12.0-cp311-cp311-win_amd64.whl", hash = "sha256:40aa43a7a3a8d2f05e79900858053d697a88a605e3887be178b43acbcd781161", size = 43876, upload-time = "2026-03-11T22:18:15.768Z" },
-    { url = "https://files.pythonhosted.org/packages/9e/21/324f0548a8c8c48e3e222eaed15fb6d48c796593002b206b4a28a89e445f/ujson-5.12.0-cp311-cp311-win_arm64.whl", hash = "sha256:561f89cc82deeae82e37d4a4764184926fb432f740a9691563a391b13f7339a4", size = 38553, upload-time = "2026-03-11T22:18:17.251Z" },
-    { url = "https://files.pythonhosted.org/packages/84/f6/ac763d2108d28f3a40bb3ae7d2fafab52ca31b36c2908a4ad02cd3ceba2a/ujson-5.12.0-cp312-cp312-macosx_10_13_x86_64.whl", hash = "sha256:09b4beff9cc91d445d5818632907b85fb06943b61cb346919ce202668bf6794a", size = 56326, upload-time = "2026-03-11T22:18:18.467Z" },
-    { url = "https://files.pythonhosted.org/packages/25/46/d0b3af64dcdc549f9996521c8be6d860ac843a18a190ffc8affeb7259687/ujson-5.12.0-cp312-cp312-macosx_11_0_arm64.whl", hash = "sha256:ca0c7ce828bb76ab78b3991904b477c2fd0f711d7815c252d1ef28ff9450b052", size = 53910, upload-time = "2026-03-11T22:18:19.502Z" },
-    { url = "https://files.pythonhosted.org/packages/9a/10/853c723bcabc3e9825a079019055fc99e71b85c6bae600607a2b9d31d18d/ujson-5.12.0-cp312-cp312-manylinux_2_24_aarch64.manylinux_2_28_aarch64.whl", hash = "sha256:a2d79c6635ccffcbfc1d5c045874ba36b594589be81d50d43472570bb8de9c57", size = 57754, upload-time = "2026-03-11T22:18:20.874Z" },
-    { url = "https://files.pythonhosted.org/packages/f9/c6/6e024830d988f521f144ead641981c1f7a82c17ad1927c22de3242565f5c/ujson-5.12.0-cp312-cp312-manylinux_2_24_i686.manylinux_2_28_i686.whl", hash = "sha256:7e07f6f644d2c44d53b7a320a084eef98063651912c1b9449b5f45fcbdc6ccd2", size = 59936, upload-time = "2026-03-11T22:18:21.924Z" },
-    { url = "https://files.pythonhosted.org/packages/34/c9/c5f236af5abe06b720b40b88819d00d10182d2247b1664e487b3ed9229cf/ujson-5.12.0-cp312-cp312-manylinux_2_24_x86_64.manylinux_2_28_x86_64.whl", hash = "sha256:085b6ce182cdd6657481c7c4003a417e0655c4f6e58b76f26ee18f0ae21db827", size = 57463, upload-time = "2026-03-11T22:18:22.924Z" },
-    { url = "https://files.pythonhosted.org/packages/ae/04/41342d9ef68e793a87d84e4531a150c2b682f3bcedfe59a7a5e3f73e9213/ujson-5.12.0-cp312-cp312-musllinux_1_2_aarch64.whl", hash = "sha256:16b4fe9c97dc605f5e1887a9e1224287291e35c56cbc379f8aa44b6b7bcfe2bb", size = 1037239, upload-time = "2026-03-11T22:18:24.04Z" },
-    { url = "https://files.pythonhosted.org/packages/d4/81/dc2b7617d5812670d4ff4a42f6dd77926430ee52df0dedb2aec7990b2034/ujson-5.12.0-cp312-cp312-musllinux_1_2_i686.whl", hash = "sha256:0d2e8db5ade3736a163906154ca686203acc7d1d30736cbf577c730d13653d84", size = 1196713, upload-time = "2026-03-11T22:18:25.391Z" },
-    { url = "https://files.pythonhosted.org/packages/b6/9c/80acff0504f92459ed69e80a176286e32ca0147ac6a8252cd0659aad3227/ujson-5.12.0-cp312-cp312-musllinux_1_2_x86_64.whl", hash = "sha256:93bc91fdadcf046da37a214eaa714574e7e9b1913568e93bb09527b2ceb7f759", size = 1089742, upload-time = "2026-03-11T22:18:26.738Z" },
-    { url = "https://files.pythonhosted.org/packages/e3/f0/123ffaac17e45ef2b915e3e3303f8f4ea78bb8d42afad828844e08622b1e/ujson-5.12.0-cp312-cp312-win32.whl", hash = "sha256:2a248750abce1c76fbd11b2e1d88b95401e72819295c3b851ec73399d6849b3d", size = 39773, upload-time = "2026-03-11T22:18:28.244Z" },
-    { url = "https://files.pythonhosted.org/packages/b5/20/f3bd2b069c242c2b22a69e033bfe224d1d15d3649e6cd7cc7085bb1412ff/ujson-5.12.0-cp312-cp312-win_amd64.whl", hash = "sha256:1b5c6ceb65fecd28a1d20d1eba9dbfa992612b86594e4b6d47bb580d2dd6bcb3", size = 44040, upload-time = "2026-03-11T22:18:29.236Z" },
-    { url = "https://files.pythonhosted.org/packages/f0/a7/01b5a0bcded14cd2522b218f2edc3533b0fcbccdea01f3e14a2b699071aa/ujson-5.12.0-cp312-cp312-win_arm64.whl", hash = "sha256:9a5fcbe7b949f2e95c47ea8a80b410fcdf2da61c98553b45a4ee875580418b68", size = 38526, upload-time = "2026-03-11T22:18:30.551Z" },
-    { url = "https://files.pythonhosted.org/packages/3f/f1/0ef0eeab1db8493e1833c8b440fe32cf7538f7afa6e7f7c7e9f62cef464d/ujson-5.12.0-cp313-cp313-macosx_10_13_x86_64.whl", hash = "sha256:15d416440148f3e56b9b244fdaf8a09fcf5a72e4944b8e119f5bf60417a2bfc8", size = 56331, upload-time = "2026-03-11T22:18:31.539Z" },
-    { url = "https://files.pythonhosted.org/packages/b0/2f/9159f6f399b3f572d20847a2b80d133e3a03c14712b0da4971a36879fb64/ujson-5.12.0-cp313-cp313-macosx_11_0_arm64.whl", hash = "sha256:e0dd3676ea0837cd70ea1879765e9e9f6be063be0436de9b3ea4b775caf83654", size = 53910, upload-time = "2026-03-11T22:18:32.829Z" },
-    { url = "https://files.pythonhosted.org/packages/e5/a9/f96376818d71495d1a4be19a0ab6acf0cc01dd8826553734c3d4dac685b2/ujson-5.12.0-cp313-cp313-manylinux_2_24_aarch64.manylinux_2_28_aarch64.whl", hash = "sha256:7bbf05c38debc90d1a195b11340cc85cb43ab3e753dc47558a3a84a38cbc72da", size = 57757, upload-time = "2026-03-11T22:18:33.866Z" },
-    { url = "https://files.pythonhosted.org/packages/98/8d/dd4a151caac6fdcb77f024fbe7f09d465ebf347a628ed6dd581a0a7f6364/ujson-5.12.0-cp313-cp313-manylinux_2_24_i686.manylinux_2_28_i686.whl", hash = "sha256:3c2f947e55d3c7cfe124dd4521ee481516f3007d13c6ad4bf6aeb722e190eb1b", size = 59940, upload-time = "2026-03-11T22:18:35.276Z" },
-    { url = "https://files.pythonhosted.org/packages/c7/17/0d36c2fee0a8d8dc37b011ccd5bbdcfaff8b8ec2bcfc5be998661cdc935b/ujson-5.12.0-cp313-cp313-manylinux_2_24_x86_64.manylinux_2_28_x86_64.whl", hash = "sha256:2ea6206043385343aff0b7da65cf73677f6f5e50de8f1c879e557f4298cac36a", size = 57465, upload-time = "2026-03-11T22:18:36.644Z" },
-    { url = "https://files.pythonhosted.org/packages/8c/04/b0ee4a4b643a01ba398441da1e357480595edb37c6c94c508dbe0eb9eb60/ujson-5.12.0-cp313-cp313-musllinux_1_2_aarch64.whl", hash = "sha256:bb349dbba57c76eec25e5917e07f35aabaf0a33b9e67fc13d188002500106487", size = 1037236, upload-time = "2026-03-11T22:18:37.743Z" },
-    { url = "https://files.pythonhosted.org/packages/2d/08/0e7780d0bbb48fe57ded91f550144bcc99c03b5360bf2886dd0dae0ea8f5/ujson-5.12.0-cp313-cp313-musllinux_1_2_i686.whl", hash = "sha256:937794042342006f707837f38d721426b11b0774d327a2a45c0bd389eb750a87", size = 1196717, upload-time = "2026-03-11T22:18:39.101Z" },
-    { url = "https://files.pythonhosted.org/packages/ba/4c/e0e34107715bb4dd2d4dcc1ce244d2f074638837adf38aff85a37506efe4/ujson-5.12.0-cp313-cp313-musllinux_1_2_x86_64.whl", hash = "sha256:6ad57654570464eb1b040b5c353dee442608e06cff9102b8fcb105565a44c9ed", size = 1089748, upload-time = "2026-03-11T22:18:40.473Z" },
-    { url = "https://files.pythonhosted.org/packages/72/43/814f4e2b5374d0d505c254ba4bed43eb25d2d046f19f5fd88555f81a7bd0/ujson-5.12.0-cp313-cp313-win32.whl", hash = "sha256:76bf3e7406cf23a3e1ca6a23fb1fb9ea82f4f6bd226fe226e09146b0194f85dc", size = 39778, upload-time = "2026-03-11T22:18:41.791Z" },
-    { url = "https://files.pythonhosted.org/packages/0f/fe/19310d848ebe93315b6cb171277e4ce29f47ef9d46caabd63ff05d5be548/ujson-5.12.0-cp313-cp313-win_amd64.whl", hash = "sha256:15e555c4caca42411270b2ed2b2ebc7b3a42bb04138cef6c956e1f1d49709fe2", size = 44038, upload-time = "2026-03-11T22:18:43.094Z" },
-    { url = "https://files.pythonhosted.org/packages/3f/e4/7a39103d7634691601a02bd1ca7268fba4da47ed586365e6ee68168f575a/ujson-5.12.0-cp313-cp313-win_arm64.whl", hash = "sha256:bd03472c36fa3a386a6deb887113b9e3fa40efba8203eb4fe786d3c0ccc724f6", size = 38529, upload-time = "2026-03-11T22:18:44.167Z" },
-    { url = "https://files.pythonhosted.org/packages/10/bd/9a8d693254bada62bfea75a507e014afcfdb6b9d047b6f8dd134bfefaf67/ujson-5.12.0-cp314-cp314-macosx_10_15_x86_64.whl", hash = "sha256:85833bca01aa5cae326ac759276dc175c5fa3f7b3733b7d543cf27f2df12d1ef", size = 56499, upload-time = "2026-03-11T22:18:45.431Z" },
-    { url = "https://files.pythonhosted.org/packages/bd/2d/285a83df8176e18dcd675d1a4cff8f7620f003f30903ea43929406e98986/ujson-5.12.0-cp314-cp314-macosx_11_0_arm64.whl", hash = "sha256:d22cad98c2a10bbf6aa083a8980db6ed90d4285a841c4de892890c2b28286ef9", size = 53998, upload-time = "2026-03-11T22:18:47.184Z" },
-    { url = "https://files.pythonhosted.org/packages/bf/8b/e2f09e16dabfa91f6a84555df34a4329fa7621e92ed054d170b9054b9bb2/ujson-5.12.0-cp314-cp314-manylinux_2_24_aarch64.manylinux_2_28_aarch64.whl", hash = "sha256:99cc80facad240b0c2fb5a633044420878aac87a8e7c348b9486450cba93f27c", size = 57783, upload-time = "2026-03-11T22:18:48.271Z" },
-    { url = "https://files.pythonhosted.org/packages/68/fb/ba1d06f3658a0c36d0ab3869ec3914f202bad0a9bde92654e41516c7bb13/ujson-5.12.0-cp314-cp314-manylinux_2_24_i686.manylinux_2_28_i686.whl", hash = "sha256:d1831c07bd4dce53c4b666fa846c7eba4b7c414f2e641a4585b7f50b72f502dc", size = 60011, upload-time = "2026-03-11T22:18:49.284Z" },
-    { url = "https://files.pythonhosted.org/packages/64/2b/3e322bf82d926d9857206cd5820438d78392d1f523dacecb8bd899952f73/ujson-5.12.0-cp314-cp314-manylinux_2_24_x86_64.manylinux_2_28_x86_64.whl", hash = "sha256:0e00cec383eab2406c9e006bd4edb55d284e94bb943fda558326048178d26961", size = 57465, upload-time = "2026-03-11T22:18:50.584Z" },
-    { url = "https://files.pythonhosted.org/packages/e9/fd/af72d69603f9885e5136509a529a4f6d88bf652b457263ff96aefcd3ab7d/ujson-5.12.0-cp314-cp314-musllinux_1_2_aarch64.whl", hash = "sha256:f19b3af31d02a2e79c5f9a6deaab0fb3c116456aeb9277d11720ad433de6dfc6", size = 1037275, upload-time = "2026-03-11T22:18:51.998Z" },
-    { url = "https://files.pythonhosted.org/packages/9c/a7/a2411ec81aef7872578e56304c3e41b3a544a9809e95c8e1df46923fc40b/ujson-5.12.0-cp314-cp314-musllinux_1_2_i686.whl", hash = "sha256:bacbd3c69862478cbe1c7ed4325caedec580d8acf31b8ee1b9a1e02a56295cad", size = 1196758, upload-time = "2026-03-11T22:18:53.548Z" },
-    { url = "https://files.pythonhosted.org/packages/ed/85/aa18ae175dd03a118555aa14304d4f466f9db61b924c97c6f84388ecacb1/ujson-5.12.0-cp314-cp314-musllinux_1_2_x86_64.whl", hash = "sha256:94c5f1621cbcab83c03be46441f090b68b9f307b6c7ec44d4e3f6d5997383df4", size = 1089760, upload-time = "2026-03-11T22:18:55.336Z" },
-    { url = "https://files.pythonhosted.org/packages/d3/d4/4b40b67ac7e916ebffc3041ae2320c5c0b8a045300d4c542b6e50930cca5/ujson-5.12.0-cp314-cp314-win32.whl", hash = "sha256:e6369ac293d2cc40d52577e4fa3d75a70c1aae2d01fa3580a34a4e6eff9286b9", size = 41043, upload-time = "2026-03-11T22:18:56.505Z" },
-    { url = "https://files.pythonhosted.org/packages/24/38/a1496d2a3428981f2b3a2ffbb4656c2b05be6cc406301d6b10a6445f6481/ujson-5.12.0-cp314-cp314-win_amd64.whl", hash = "sha256:31348a0ffbfc815ce78daac569d893349d85a0b57e1cd2cdbba50b7f333784da", size = 45303, upload-time = "2026-03-11T22:18:57.454Z" },
-    { url = "https://files.pythonhosted.org/packages/85/d3/39dbd3159543d9c57ec3a82d36226152cf0d710784894ce5aa24b8220ac1/ujson-5.12.0-cp314-cp314-win_arm64.whl", hash = "sha256:6879aed770557f0961b252648d36f6fdaab41079d37a2296b5649fd1b35608e0", size = 39860, upload-time = "2026-03-11T22:18:58.578Z" },
-    { url = "https://files.pythonhosted.org/packages/c3/71/9b4dacb177d3509077e50497222d39eec04c8b41edb1471efc764d645237/ujson-5.12.0-cp314-cp314t-macosx_10_15_x86_64.whl", hash = "sha256:7ddb08b3c2f9213df1f2e3eb2fbea4963d80ec0f8de21f0b59898e34f3b3d96d", size = 56845, upload-time = "2026-03-11T22:18:59.629Z" },
-    { url = "https://files.pythonhosted.org/packages/24/c2/8abffa3be1f3d605c4a62445fab232b3e7681512ce941c6b23014f404d36/ujson-5.12.0-cp314-cp314t-macosx_11_0_arm64.whl", hash = "sha256:0a3ae28f0b209be5af50b54ca3e2123a3de3a57d87b75f1e5aa3d7961e041983", size = 54463, upload-time = "2026-03-11T22:19:00.697Z" },
-    { url = "https://files.pythonhosted.org/packages/db/2e/60114a35d1d6796eb428f7affcba00a921831ff604a37d9142c3d8bbe5c5/ujson-5.12.0-cp314-cp314t-manylinux_2_24_aarch64.manylinux_2_28_aarch64.whl", hash = "sha256:d30ad4359413c8821cc7b3707f7ca38aa8bc852ba3b9c5a759ee2d7740157315", size = 58689, upload-time = "2026-03-11T22:19:01.739Z" },
-    { url = "https://files.pythonhosted.org/packages/c8/ad/010925c2116c21ce119f9c2ff18d01f48a19ade3ff4c5795da03ce5829fc/ujson-5.12.0-cp314-cp314t-manylinux_2_24_i686.manylinux_2_28_i686.whl", hash = "sha256:02f93da7a4115e24f886b04fd56df1ee8741c2ce4ea491b7ab3152f744ad8f8e", size = 60618, upload-time = "2026-03-11T22:19:03.101Z" },
[89 more diff lines in the event store]
````

</details>

### seq 1383 · `pr:4772:merged`

- time: 2026-05-13T11:21:08Z  ·  kind: **pr_merged**  ·  actor: dependabot[bot] (BOT)  ·  authority: 3
- title: chore(deps): bump ujson from 5.12.0 to 5.12.1
- files: `uv.lock`

<details open><summary>body</summary>

````text
Bumps [ujson](https://github.com/ultrajson/ultrajson) from 5.12.0 to 5.12.1.
<details>
<summary>Release notes</summary>
<p><em>Sourced from <a href="https://github.com/ultrajson/ultrajson/releases">ujson's releases</a>.</em></p>
<blockquote>
<h2>5.12.1</h2>
<h2>Fixed</h2>
<ul>
<li>Fix encoding ref leak with non-English character (<a href="https://redirect.github.com/ultrajson/ultrajson/issues/714">#714</a>) <a href="https://github.com/nhancdt2602"><code>@​nhancdt2602</code></a></li>
<li>Fix memory leak when <code>ujson.dump()</code> is unable to write to its file (0bf630aaef59c0aafd0c8a4fc8bbe2a7bcefa853) <a href="https://github.com/bwoodsend"><code>@​bwoodsend</code></a></li>
</ul>
<p>Note that pre-built wheels for graalpy on macOS have been omitted from this release due to infrastructural issues building them (<a href="https://redirect.github.com/ultrajson/ultrajson/issues/731">#731</a>).</p>
</blockquote>
</details>
<details>
<summary>Commits</summary>
<ul>
<li><a href="https://github.com/ultrajson/ultrajson/commit/7d9036f4896256ac772fdb45d27d45463efe59cb"><code>7d9036f</code></a> Temporarily disable pre-built wheels for graalpy on macOS (<a href="https://redirect.github.com/ultrajson/ultrajson/issues/730">#730</a>)</li>
<li><a href="https://github.com/ultrajson/ultrajson/commit/0bf630aaef59c0aafd0c8a4fc8bbe2a7bcefa853"><code>0bf630a</code></a> Temporarily disable pre-built wheels for graalpy on macOS</li>
<li><a href="https://github.com/ultrajson/ultrajson/commit/46f75969b18e1d37da3ad0fbb1954d146e072c5d"><code>46f7596</code></a> Enable read access for CI/CD</li>
<li><a href="https://github.com/ultrajson/ultrajson/commit/82af1d0ac01d09aa40c887b460d44b9d9f4bccd9"><code>82af1d0</code></a> Fix failure cleanup paths in ujson.dump()</li>
<li><a href="https://github.com/ultrajson/ultrajson/commit/ceae6cd09dd1c29e747fa4041febcd4fdfd33c0a"><code>ceae6cd</code></a> Gitignore .fuse_hidden and .DS_Store files</li>
<li><a href="https://github.com/ultrajson/ultrajson/commit/dd87ed388816eb5a02bc6f752c27cda5df5c1aa1"><code>dd87ed3</code></a> Improve unit test coverage (<a href="https://redirect.github.com/ultrajson/ultrajson/issues/718">#718</a>)</li>
<li><a href="https://github.com/ultrajson/ultrajson/commit/ddbe2da83bd7fe9940eec1766bd75e21e76bc7d7"><code>ddbe2da</code></a> Update release-drafter/release-drafter action to v7.2.1 (<a href="https://redirect.github.com/ultrajson/ultrajson/issues/717">#717</a>)</li>
<li><a href="https://github.com/ultrajson/ultrajson/commit/3be5ae59f5548ec9a1fef56bfa2a005cfa5c6c09"><code>3be5ae5</code></a> Update release-drafter/release-drafter action to v7.2.1</li>
<li><a href="https://github.com/ultrajson/ultrajson/commit/9f90a8c797a20c19a80b78d340ac4251626c7494"><code>9f90a8c</code></a> Fix encoding ref leak with non-English character (<a href="https://redirect.github.com/ultrajson/ultrajson/issues/714">#714</a>)</li>
<li><a href="https://github.com/ultrajson/ultrajson/commit/f1574e57b8a31efaa9b1bfa530c672bc1fe3536d"><code>f1574e5</code></a> Hash pin GitHub Actions (<a href="https://redirect.github.com/ultrajson/ultrajson/issues/715">#715</a>)</li>
<li>Additional commits viewable in <a href="https://github.com/ultrajson/ultrajson/compare/5.12.0...5.12.1">compare view</a></li>
</ul>
</details>
<br />


[![Dependabot compatibility score](https://dependabot-badges.githubapp.com/badges/compatibility_score?dependency-name=ujson&package-manager=uv&previous-version=5.12.0&new-version=5.12.1)](https://docs.github.com/en/github/managing-security-vulnerabilities/about-dependabot-security-updates#about-compatibility-scores)

Dependabot will resolve any conflicts with this PR as long as you don't alter it yourself. You can also trigger a rebase manually by commenting `@dependabot rebase`.

[//]: # (dependabot-automerge-start)
[//]: # (dependabot-automerge-end)

---

<details>
<summary>Dependabot commands and options</summary>
<br />

You can trigger Dependabot actions by commenting on this PR:
- `@dependabot rebase` will rebase this PR
- `@dependabot recreate` will recreate this PR, overwriting any edits that have been made to it
- `@dependabot show <dependency name> ignore conditions` will show all of the ignore conditions of the specified dependency
- `@dependabot ignore this major version` will close this PR and stop Dependabot creating any more for this major version (unless you reopen the PR or upgrade to it yourself)
- `@dependabot ignore this minor version` will close this PR and stop Dependabot creating any more for this minor version (unless you reopen the PR or upgrade to it yourself)
- `@dependabot ignore this dependency` will close this PR and stop Dependabot creating any more for this dependency (unless you reopen the PR or upgrade to it yourself)
You can disable automated security fix PRs for this repo from the [Security Alerts page](https://github.com/litestar-org/litestar/network/alerts).

</details>

<!-- docs-preview -->

<hr>
📚 Documentation preview 📚: <a href="https://litestar-org.github.io/litestar-docs-preview/4772">https://litestar-org.github.io/litestar-docs-preview/4772</a>
````

</details>

<details><summary>diff preview</summary>

````diff
diff --git a/uv.lock b/uv.lock
index 9eaed1b41..104b74184 100644
--- a/uv.lock
+++ b/uv.lock
@@ -4682,76 +4682,74 @@ wheels = [
 
 [[package]]
 name = "ujson"
-version = "5.12.0"
-source = { registry = "https://pypi.org/simple" }
-sdist = { url = "https://files.pythonhosted.org/packages/cb/3e/c35530c5ffc25b71c59ae0cd7b8f99df37313daa162ce1e2f7925f7c2877/ujson-5.12.0.tar.gz", hash = "sha256:14b2e1eb528d77bc0f4c5bd1a7ebc05e02b5b41beefb7e8567c9675b8b13bcf4", size = 7158451, upload-time = "2026-03-11T22:19:30.397Z" }
-wheels = [
-    { url = "https://files.pythonhosted.org/packages/10/22/fd22e2f6766bae934d3050517ca47d463016bd8688508d1ecc1baa18a7ad/ujson-5.12.0-cp311-cp311-macosx_10_9_x86_64.whl", hash = "sha256:58a11cb49482f1a095a2bd9a1d81dd7c8fb5d2357f959ece85db4e46a825fd00", size = 56139, upload-time = "2026-03-11T22:18:04.591Z" },
-    { url = "https://files.pythonhosted.org/packages/c6/fd/6839adff4fc0164cbcecafa2857ba08a6eaeedd7e098d6713cb899a91383/ujson-5.12.0-cp311-cp311-macosx_11_0_arm64.whl", hash = "sha256:9b3cf13facf6f77c283af0e1713e5e8c47a0fe295af81326cb3cb4380212e797", size = 53836, upload-time = "2026-03-11T22:18:05.662Z" },
-    { url = "https://files.pythonhosted.org/packages/f9/b0/0c19faac62d68ceeffa83a08dc3d71b8462cf5064d0e7e0b15ba19898dad/ujson-5.12.0-cp311-cp311-manylinux_2_24_aarch64.manylinux_2_28_aarch64.whl", hash = "sha256:fb94245a715b4d6e24689de12772b85329a1f9946cbf6187923a64ecdea39e65", size = 57851, upload-time = "2026-03-11T22:18:06.744Z" },
-    { url = "https://files.pythonhosted.org/packages/04/f6/e7fd283788de73b86e99e08256726bb385923249c21dcd306e59d532a1a1/ujson-5.12.0-cp311-cp311-manylinux_2_24_i686.manylinux_2_28_i686.whl", hash = "sha256:0fe6b8b8968e11dd9b2348bd508f0f57cf49ab3512064b36bc4117328218718e", size = 59906, upload-time = "2026-03-11T22:18:07.791Z" },
-    { url = "https://files.pythonhosted.org/packages/d7/3a/b100735a2b43ee6e8fe4c883768e362f53576f964d4ea841991060aeaf35/ujson-5.12.0-cp311-cp311-manylinux_2_24_x86_64.manylinux_2_28_x86_64.whl", hash = "sha256:89e302abd3749f6d6699691747969a5d85f7c73081d5ed7e2624c7bd9721a2ab", size = 57409, upload-time = "2026-03-11T22:18:08.79Z" },
-    { url = "https://files.pythonhosted.org/packages/5c/fa/f97cc20c99ca304662191b883ae13ae02912ca7244710016ba0cb8a5be34/ujson-5.12.0-cp311-cp311-musllinux_1_2_aarch64.whl", hash = "sha256:0727363b05ab05ee737a28f6200dc4078bce6b0508e10bd8aab507995a15df61", size = 1037339, upload-time = "2026-03-11T22:18:10.424Z" },
-    { url = "https://files.pythonhosted.org/packages/10/7a/53ddeda0ffe1420db2f9999897b3cbb920fbcff1849d1f22b196d0f34785/ujson-5.12.0-cp311-cp311-musllinux_1_2_i686.whl", hash = "sha256:b62cb9a7501e1f5c9ffe190485501349c33e8862dde4377df774e40b8166871f", size = 1196625, upload-time = "2026-03-11T22:18:11.82Z" },
-    { url = "https://files.pythonhosted.org/packages/0d/1a/4c64a6bef522e9baf195dd5be151bc815cd4896c50c6e2489599edcda85f/ujson-5.12.0-cp311-cp311-musllinux_1_2_x86_64.whl", hash = "sha256:a6ec5bf6bc361f2f0f9644907a36ce527715b488988a8df534120e5c34eeda94", size = 1089669, upload-time = "2026-03-11T22:18:13.343Z" },
-    { url = "https://files.pythonhosted.org/packages/18/11/8ccb109f5777ec0d9fb826695a9e2ac36ae94c1949fc8b1e4d23a5bd067a/ujson-5.12.0-cp311-cp311-win32.whl", hash = "sha256:006428d3813b87477d72d306c40c09f898a41b968e57b15a7d88454ecc42a3fb", size = 39648, upload-time = "2026-03-11T22:18:14.785Z" },
-    { url = "https://files.pythonhosted.org/packages/6f/e3/87fc4c27b20d5125cff7ce52d17ea7698b22b74426da0df238e3efcb0cf2/ujson-5.12.0-cp311-cp311-win_amd64.whl", hash = "sha256:40aa43a7a3a8d2f05e79900858053d697a88a605e3887be178b43acbcd781161", size = 43876, upload-time = "2026-03-11T22:18:15.768Z" },
-    { url = "https://files.pythonhosted.org/packages/9e/21/324f0548a8c8c48e3e222eaed15fb6d48c796593002b206b4a28a89e445f/ujson-5.12.0-cp311-cp311-win_arm64.whl", hash = "sha256:561f89cc82deeae82e37d4a4764184926fb432f740a9691563a391b13f7339a4", size = 38553, upload-time = "2026-03-11T22:18:17.251Z" },
-    { url = "https://files.pythonhosted.org/packages/84/f6/ac763d2108d28f3a40bb3ae7d2fafab52ca31b36c2908a4ad02cd3ceba2a/ujson-5.12.0-cp312-cp312-macosx_10_13_x86_64.whl", hash = "sha256:09b4beff9cc91d445d5818632907b85fb06943b61cb346919ce202668bf6794a", size = 56326, upload-time = "2026-03-11T22:18:18.467Z" },
-    { url = "https://files.pythonhosted.org/packages/25/46/d0b3af64dcdc549f9996521c8be6d860ac843a18a190ffc8affeb7259687/ujson-5.12.0-cp312-cp312-macosx_11_0_arm64.whl", hash = "sha256:ca0c7ce828bb76ab78b3991904b477c2fd0f711d7815c252d1ef28ff9450b052", size = 53910, upload-time = "2026-03-11T22:18:19.502Z" },
-    { url = "https://files.pythonhosted.org/packages/9a/10/853c723bcabc3e9825a079019055fc99e71b85c6bae600607a2b9d31d18d/ujson-5.12.0-cp312-cp312-manylinux_2_24_aarch64.manylinux_2_28_aarch64.whl", hash = "sha256:a2d79c6635ccffcbfc1d5c045874ba36b594589be81d50d43472570bb8de9c57", size = 57754, upload-time = "2026-03-11T22:18:20.874Z" },
-    { url = "https://files.pythonhosted.org/packages/f9/c6/6e024830d988f521f144ead641981c1f7a82c17ad1927c22de3242565f5c/ujson-5.12.0-cp312-cp312-manylinux_2_24_i686.manylinux_2_28_i686.whl", hash = "sha256:7e07f6f644d2c44d53b7a320a084eef98063651912c1b9449b5f45fcbdc6ccd2", size = 59936, upload-time = "2026-03-11T22:18:21.924Z" },
-    { url = "https://files.pythonhosted.org/packages/34/c9/c5f236af5abe06b720b40b88819d00d10182d2247b1664e487b3ed9229cf/ujson-5.12.0-cp312-cp312-manylinux_2_24_x86_64.manylinux_2_28_x86_64.whl", hash = "sha256:085b6ce182cdd6657481c7c4003a417e0655c4f6e58b76f26ee18f0ae21db827", size = 57463, upload-time = "2026-03-11T22:18:22.924Z" },
-    { url = "https://files.pythonhosted.org/packages/ae/04/41342d9ef68e793a87d84e4531a150c2b682f3bcedfe59a7a5e3f73e9213/ujson-5.12.0-cp312-cp312-musllinux_1_2_aarch64.whl", hash = "sha256:16b4fe9c97dc605f5e1887a9e1224287291e35c56cbc379f8aa44b6b7bcfe2bb", size = 1037239, upload-time = "2026-03-11T22:18:24.04Z" },
-    { url = "https://files.pythonhosted.org/packages/d4/81/dc2b7617d5812670d4ff4a42f6dd77926430ee52df0dedb2aec7990b2034/ujson-5.12.0-cp312-cp312-musllinux_1_2_i686.whl", hash = "sha256:0d2e8db5ade3736a163906154ca686203acc7d1d30736cbf577c730d13653d84", size = 1196713, upload-time = "2026-03-11T22:18:25.391Z" },
-    { url = "https://files.pythonhosted.org/packages/b6/9c/80acff0504f92459ed69e80a176286e32ca0147ac6a8252cd0659aad3227/ujson-5.12.0-cp312-cp312-musllinux_1_2_x86_64.whl", hash = "sha256:93bc91fdadcf046da37a214eaa714574e7e9b1913568e93bb09527b2ceb7f759", size = 1089742, upload-time = "2026-03-11T22:18:26.738Z" },
-    { url = "https://files.pythonhosted.org/packages/e3/f0/123ffaac17e45ef2b915e3e3303f8f4ea78bb8d42afad828844e08622b1e/ujson-5.12.0-cp312-cp312-win32.whl", hash = "sha256:2a248750abce1c76fbd11b2e1d88b95401e72819295c3b851ec73399d6849b3d", size = 39773, upload-time = "2026-03-11T22:18:28.244Z" },
-    { url = "https://files.pythonhosted.org/packages/b5/20/f3bd2b069c242c2b22a69e033bfe224d1d15d3649e6cd7cc7085bb1412ff/ujson-5.12.0-cp312-cp312-win_amd64.whl", hash = "sha256:1b5c6ceb65fecd28a1d20d1eba9dbfa992612b86594e4b6d47bb580d2dd6bcb3", size = 44040, upload-time = "2026-03-11T22:18:29.236Z" },
-    { url = "https://files.pythonhosted.org/packages/f0/a7/01b5a0bcded14cd2522b218f2edc3533b0fcbccdea01f3e14a2b699071aa/ujson-5.12.0-cp312-cp312-win_arm64.whl", hash = "sha256:9a5fcbe7b949f2e95c47ea8a80b410fcdf2da61c98553b45a4ee875580418b68", size = 38526, upload-time = "2026-03-11T22:18:30.551Z" },
-    { url = "https://files.pythonhosted.org/packages/3f/f1/0ef0eeab1db8493e1833c8b440fe32cf7538f7afa6e7f7c7e9f62cef464d/ujson-5.12.0-cp313-cp313-macosx_10_13_x86_64.whl", hash = "sha256:15d416440148f3e56b9b244fdaf8a09fcf5a72e4944b8e119f5bf60417a2bfc8", size = 56331, upload-time = "2026-03-11T22:18:31.539Z" },
-    { url = "https://files.pythonhosted.org/packages/b0/2f/9159f6f399b3f572d20847a2b80d133e3a03c14712b0da4971a36879fb64/ujson-5.12.0-cp313-cp313-macosx_11_0_arm64.whl", hash = "sha256:e0dd3676ea0837cd70ea1879765e9e9f6be063be0436de9b3ea4b775caf83654", size = 53910, upload-time = "2026-03-11T22:18:32.829Z" },
-    { url = "https://files.pythonhosted.org/packages/e5/a9/f96376818d71495d1a4be19a0ab6acf0cc01dd8826553734c3d4dac685b2/ujson-5.12.0-cp313-cp313-manylinux_2_24_aarch64.manylinux_2_28_aarch64.whl", hash = "sha256:7bbf05c38debc90d1a195b11340cc85cb43ab3e753dc47558a3a84a38cbc72da", size = 57757, upload-time = "2026-03-11T22:18:33.866Z" },
-    { url = "https://files.pythonhosted.org/packages/98/8d/dd4a151caac6fdcb77f024fbe7f09d465ebf347a628ed6dd581a0a7f6364/ujson-5.12.0-cp313-cp313-manylinux_2_24_i686.manylinux_2_28_i686.whl", hash = "sha256:3c2f947e55d3c7cfe124dd4521ee481516f3007d13c6ad4bf6aeb722e190eb1b", size = 59940, upload-time = "2026-03-11T22:18:35.276Z" },
-    { url = "https://files.pythonhosted.org/packages/c7/17/0d36c2fee0a8d8dc37b011ccd5bbdcfaff8b8ec2bcfc5be998661cdc935b/ujson-5.12.0-cp313-cp313-manylinux_2_24_x86_64.manylinux_2_28_x86_64.whl", hash = "sha256:2ea6206043385343aff0b7da65cf73677f6f5e50de8f1c879e557f4298cac36a", size = 57465, upload-time = "2026-03-11T22:18:36.644Z" },
-    { url = "https://files.pythonhosted.org/packages/8c/04/b0ee4a4b643a01ba398441da1e357480595edb37c6c94c508dbe0eb9eb60/ujson-5.12.0-cp313-cp313-musllinux_1_2_aarch64.whl", hash = "sha256:bb349dbba57c76eec25e5917e07f35aabaf0a33b9e67fc13d188002500106487", size = 1037236, upload-time = "2026-03-11T22:18:37.743Z" },
-    { url = "https://files.pythonhosted.org/packages/2d/08/0e7780d0bbb48fe57ded91f550144bcc99c03b5360bf2886dd0dae0ea8f5/ujson-5.12.0-cp313-cp313-musllinux_1_2_i686.whl", hash = "sha256:937794042342006f707837f38d721426b11b0774d327a2a45c0bd389eb750a87", size = 1196717, upload-time = "2026-03-11T22:18:39.101Z" },
-    { url = "https://files.pythonhosted.org/packages/ba/4c/e0e34107715bb4dd2d4dcc1ce244d2f074638837adf38aff85a37506efe4/ujson-5.12.0-cp313-cp313-musllinux_1_2_x86_64.whl", hash = "sha256:6ad57654570464eb1b040b5c353dee442608e06cff9102b8fcb105565a44c9ed", size = 1089748, upload-time = "2026-03-11T22:18:40.473Z" },
-    { url = "https://files.pythonhosted.org/packages/72/43/814f4e2b5374d0d505c254ba4bed43eb25d2d046f19f5fd88555f81a7bd0/ujson-5.12.0-cp313-cp313-win32.whl", hash = "sha256:76bf3e7406cf23a3e1ca6a23fb1fb9ea82f4f6bd226fe226e09146b0194f85dc", size = 39778, upload-time = "2026-03-11T22:18:41.791Z" },
-    { url = "https://files.pythonhosted.org/packages/0f/fe/19310d848ebe93315b6cb171277e4ce29f47ef9d46caabd63ff05d5be548/ujson-5.12.0-cp313-cp313-win_amd64.whl", hash = "sha256:15e555c4caca42411270b2ed2b2ebc7b3a42bb04138cef6c956e1f1d49709fe2", size = 44038, upload-time = "2026-03-11T22:18:43.094Z" },
-    { url = "https://files.pythonhosted.org/packages/3f/e4/7a39103d7634691601a02bd1ca7268fba4da47ed586365e6ee68168f575a/ujson-5.12.0-cp313-cp313-win_arm64.whl", hash = "sha256:bd03472c36fa3a386a6deb887113b9e3fa40efba8203eb4fe786d3c0ccc724f6", size = 38529, upload-time = "2026-03-11T22:18:44.167Z" },
-    { url = "https://files.pythonhosted.org/packages/10/bd/9a8d693254bada62bfea75a507e014afcfdb6b9d047b6f8dd134bfefaf67/ujson-5.12.0-cp314-cp314-macosx_10_15_x86_64.whl", hash = "sha256:85833bca01aa5cae326ac759276dc175c5fa3f7b3733b7d543cf27f2df12d1ef", size = 56499, upload-time = "2026-03-11T22:18:45.431Z" },
-    { url = "https://files.pythonhosted.org/packages/bd/2d/285a83df8176e18dcd675d1a4cff8f7620f003f30903ea43929406e98986/ujson-5.12.0-cp314-cp314-macosx_11_0_arm64.whl", hash = "sha256:d22cad98c2a10bbf6aa083a8980db6ed90d4285a841c4de892890c2b28286ef9", size = 53998, upload-time = "2026-03-11T22:18:47.184Z" },
-    { url = "https://files.pythonhosted.org/packages/bf/8b/e2f09e16dabfa91f6a84555df34a4329fa7621e92ed054d170b9054b9bb2/ujson-5.12.0-cp314-cp314-manylinux_2_24_aarch64.manylinux_2_28_aarch64.whl", hash = "sha256:99cc80facad240b0c2fb5a633044420878aac87a8e7c348b9486450cba93f27c", size = 57783, upload-time = "2026-03-11T22:18:48.271Z" },
-    { url = "https://files.pythonhosted.org/packages/68/fb/ba1d06f3658a0c36d0ab3869ec3914f202bad0a9bde92654e41516c7bb13/ujson-5.12.0-cp314-cp314-manylinux_2_24_i686.manylinux_2_28_i686.whl", hash = "sha256:d1831c07bd4dce53c4b666fa846c7eba4b7c414f2e641a4585b7f50b72f502dc", size = 60011, upload-time = "2026-03-11T22:18:49.284Z" },
-    { url = "https://files.pythonhosted.org/packages/64/2b/3e322bf82d926d9857206cd5820438d78392d1f523dacecb8bd899952f73/ujson-5.12.0-cp314-cp314-manylinux_2_24_x86_64.manylinux_2_28_x86_64.whl", hash = "sha256:0e00cec383eab2406c9e006bd4edb55d284e94bb943fda558326048178d26961", size = 57465, upload-time = "2026-03-11T22:18:50.584Z" },
-    { url = "https://files.pythonhosted.org/packages/e9/fd/af72d69603f9885e5136509a529a4f6d88bf652b457263ff96aefcd3ab7d/ujson-5.12.0-cp314-cp314-musllinux_1_2_aarch64.whl", hash = "sha256:f19b3af31d02a2e79c5f9a6deaab0fb3c116456aeb9277d11720ad433de6dfc6", size = 1037275, upload-time = "2026-03-11T22:18:51.998Z" },
-    { url = "https://files.pythonhosted.org/packages/9c/a7/a2411ec81aef7872578e56304c3e41b3a544a9809e95c8e1df46923fc40b/ujson-5.12.0-cp314-cp314-musllinux_1_2_i686.whl", hash = "sha256:bacbd3c69862478cbe1c7ed4325caedec580d8acf31b8ee1b9a1e02a56295cad", size = 1196758, upload-time = "2026-03-11T22:18:53.548Z" },
-    { url = "https://files.pythonhosted.org/packages/ed/85/aa18ae175dd03a118555aa14304d4f466f9db61b924c97c6f84388ecacb1/ujson-5.12.0-cp314-cp314-musllinux_1_2_x86_64.whl", hash = "sha256:94c5f1621cbcab83c03be46441f090b68b9f307b6c7ec44d4e3f6d5997383df4", size = 1089760, upload-time = "2026-03-11T22:18:55.336Z" },
-    { url = "https://files.pythonhosted.org/packages/d3/d4/4b40b67ac7e916ebffc3041ae2320c5c0b8a045300d4c542b6e50930cca5/ujson-5.12.0-cp314-cp314-win32.whl", hash = "sha256:e6369ac293d2cc40d52577e4fa3d75a70c1aae2d01fa3580a34a4e6eff9286b9", size = 41043, upload-time = "2026-03-11T22:18:56.505Z" },
-    { url = "https://files.pythonhosted.org/packages/24/38/a1496d2a3428981f2b3a2ffbb4656c2b05be6cc406301d6b10a6445f6481/ujson-5.12.0-cp314-cp314-win_amd64.whl", hash = "sha256:31348a0ffbfc815ce78daac569d893349d85a0b57e1cd2cdbba50b7f333784da", size = 45303, upload-time = "2026-03-11T22:18:57.454Z" },
-    { url = "https://files.pythonhosted.org/packages/85/d3/39dbd3159543d9c57ec3a82d36226152cf0d710784894ce5aa24b8220ac1/ujson-5.12.0-cp314-cp314-win_arm64.whl", hash = "sha256:6879aed770557f0961b252648d36f6fdaab41079d37a2296b5649fd1b35608e0", size = 39860, upload-time = "2026-03-11T22:18:58.578Z" },
-    { url = "https://files.pythonhosted.org/packages/c3/71/9b4dacb177d3509077e50497222d39eec04c8b41edb1471efc764d645237/ujson-5.12.0-cp314-cp314t-macosx_10_15_x86_64.whl", hash = "sha256:7ddb08b3c2f9213df1f2e3eb2fbea4963d80ec0f8de21f0b59898e34f3b3d96d", size = 56845, upload-time = "2026-03-11T22:18:59.629Z" },
-    { url = "https://files.pythonhosted.org/packages/24/c2/8abffa3be1f3d605c4a62445fab232b3e7681512ce941c6b23014f404d36/ujson-5.12.0-cp314-cp314t-macosx_11_0_arm64.whl", hash = "sha256:0a3ae28f0b209be5af50b54ca3e2123a3de3a57d87b75f1e5aa3d7961e041983", size = 54463, upload-time = "2026-03-11T22:19:00.697Z" },
-    { url = "https://files.pythonhosted.org/packages/db/2e/60114a35d1d6796eb428f7affcba00a921831ff604a37d9142c3d8bbe5c5/ujson-5.12.0-cp314-cp314t-manylinux_2_24_aarch64.manylinux_2_28_aarch64.whl", hash = "sha256:d30ad4359413c8821cc7b3707f7ca38aa8bc852ba3b9c5a759ee2d7740157315", size = 58689, upload-time = "2026-03-11T22:19:01.739Z" },
-    { url = "https://files.pythonhosted.org/packages/c8/ad/010925c2116c21ce119f9c2ff18d01f48a19ade3ff4c5795da03ce5829fc/ujson-5.12.0-cp314-cp314t-manylinux_2_24_i686.manylinux_2_28_i686.whl", hash = "sha256:02f93da7a4115e24f886b04fd56df1ee8741c2ce4ea491b7ab3152f744ad8f8e", size = 60618, upload-time = "2026-03-11T22:19:03.101Z" },
[89 more diff lines in the event store]
````

</details>

### seq 1384 · `commit:60d87d2a81d0`

- time: 2026-05-13T22:25:02Z  ·  kind: **commit**  ·  actor: cofin (-)  ·  authority: 4
- parent: `pr:4762`
- title: feat(jinja): migrate litestar.contrib.jinja to litestar.plugins.jinja (#4762)
- files: `docs/conf.py`, `docs/examples/plugins/flash_messages/jinja.py`, `docs/examples/plugins/flash_messages/usage.py`, `docs/examples/templating/engine_instance_jinja.py`, `docs/examples/templating/returning_templates_jinja.py`, `docs/examples/templating/template_engine_jinja.py`, `docs/examples/templating/template_functions_jinja.py`, `docs/migration/flask.rst`, `docs/reference/contrib/index.rst`, `docs/reference/contrib/jinja.rst`, `docs/reference/plugins/index.rst`, `docs/reference/plugins/jinja.rst`, `docs/usage/htmx.rst`, `docs/usage/templating.rst`, `litestar/plugins/jinja.py` … (+10)

<details open><summary>body</summary>

````text
Moves the Jinja2 template engine integration from `litestar.contrib.jinja` to `litestar.plugins.jinja`, and removes the contrib path on `main`. A follow-up PR onto `v2` will add a deprecation shim, giving 2.x users a migration window. Same shape as the OTel split (#4691 + #4759) and the repository split (#4735 + #4758).

Implementation reference: PR #4752 by @xronocode. Every commit carries a co-author trailer.

Salvages the contrib tests into `tests/unit/test_plugins/test_jinja.py`, migrates every internal call site (csrf middleware, flash, template suite, htmx examples), and adds `docs/reference/plugins/jinja.rst`.

Closes #4716.

Co-authored-by: xronocode <myevdokimov@gmail.com>
````

</details>

<details><summary>diff preview</summary>

````diff
diff --git a/docs/conf.py b/docs/conf.py
index cad6c157b..44e40f1b4 100644
--- a/docs/conf.py
+++ b/docs/conf.py
@@ -191,7 +191,7 @@ nitpick_ignore = [
     (PY_CLASS, "litestar.background_tasks.P"),
     (PY_CLASS, "P.args"),
     (PY_CLASS, "P.kwargs"),
-    (PY_CLASS, "litestar.contrib.jinja.P"),
+    (PY_CLASS, "litestar.plugins.jinja.P"),
     (PY_CLASS, "litestar.plugins.mako.P"),
     (PY_CLASS, "MiniJinjaTemplate"),
     (PY_CLASS, "litestar.plugins.minijinja.MiniJinjaTemplate"),
diff --git a/docs/examples/plugins/flash_messages/jinja.py b/docs/examples/plugins/flash_messages/jinja.py
index 27721ddfa..541b1adfd 100644
--- a/docs/examples/plugins/flash_messages/jinja.py
+++ b/docs/examples/plugins/flash_messages/jinja.py
@@ -1,7 +1,7 @@
 from litestar import Litestar
-from litestar.contrib.jinja import JinjaTemplateEngine
 from litestar.middleware.session.server_side import ServerSideSessionConfig
 from litestar.plugins.flash import FlashConfig, FlashPlugin
+from litestar.plugins.jinja import JinjaTemplateEngine
 from litestar.template.config import TemplateConfig
 
 template_config = TemplateConfig(engine=JinjaTemplateEngine, directory="templates")
diff --git a/docs/examples/plugins/flash_messages/usage.py b/docs/examples/plugins/flash_messages/usage.py
index b9cfd71ab..7db00d2bd 100644
--- a/docs/examples/plugins/flash_messages/usage.py
+++ b/docs/examples/plugins/flash_messages/usage.py
@@ -1,7 +1,7 @@
 from litestar import Litestar, Request, get
-from litestar.contrib.jinja import JinjaTemplateEngine
 from litestar.middleware.session.server_side import ServerSideSessionConfig
 from litestar.plugins.flash import FlashConfig, FlashPlugin, flash
+from litestar.plugins.jinja import JinjaTemplateEngine
 from litestar.response import Template
 from litestar.template.config import TemplateConfig
 
diff --git a/docs/examples/templating/engine_instance_jinja.py b/docs/examples/templating/engine_instance_jinja.py
index 8e1880583..bb361323a 100644
--- a/docs/examples/templating/engine_instance_jinja.py
+++ b/docs/examples/templating/engine_instance_jinja.py
@@ -1,4 +1,4 @@
-from litestar.contrib.jinja import JinjaTemplateEngine
+from litestar.plugins.jinja import JinjaTemplateEngine
 from litestar.template.config import TemplateConfig
 
 template_config = TemplateConfig(engine=JinjaTemplateEngine, directory="templates")
diff --git a/docs/examples/templating/returning_templates_jinja.py b/docs/examples/templating/returning_templates_jinja.py
index eaf4ebc5a..25a7eb7a6 100644
--- a/docs/examples/templating/returning_templates_jinja.py
+++ b/docs/examples/templating/returning_templates_jinja.py
@@ -1,7 +1,7 @@
 from pathlib import Path
 
 from litestar import Litestar, get
-from litestar.contrib.jinja import JinjaTemplateEngine
+from litestar.plugins.jinja import JinjaTemplateEngine
 from litestar.response import Template
[388 more diff lines in the event store]
````

</details>

### seq 1385 · `pr:4762:merged`

- time: 2026-05-13T22:25:02Z  ·  kind: **pr_merged**  ·  actor: cofin (-)  ·  authority: 3
- title: feat(jinja): migrate litestar.contrib.jinja to litestar.plugins.jinja
- files: `docs/conf.py`, `docs/examples/plugins/flash_messages/jinja.py`, `docs/examples/plugins/flash_messages/usage.py`, `docs/examples/templating/engine_instance_jinja.py`, `docs/examples/templating/returning_templates_jinja.py`, `docs/examples/templating/template_engine_jinja.py`, `docs/examples/templating/template_functions_jinja.py`, `docs/migration/flask.rst`, `docs/reference/contrib/index.rst`, `docs/reference/contrib/jinja.rst`, `docs/reference/plugins/index.rst`, `docs/reference/plugins/jinja.rst`, `docs/usage/htmx.rst`, `docs/usage/templating.rst`, `litestar/plugins/jinja.py` … (+10)

<details open><summary>body</summary>

````text
Moves the Jinja2 template engine integration from `litestar.contrib.jinja` to `litestar.plugins.jinja`, and removes the contrib path on `main`. A follow-up PR onto `v2` will add a deprecation shim, giving 2.x users a migration window. Same shape as the OTel split (#4691 + #4759) and the repository split (#4735 + #4758).

Implementation reference: PR #4752 by @xronocode. Every commit carries a co-author trailer.

Salvages the contrib tests into `tests/unit/test_plugins/test_jinja.py`, migrates every internal call site (csrf middleware, flash, template suite, htmx examples), and adds `docs/reference/plugins/jinja.rst`.

Closes #4716.


<!-- docs-preview -->

<hr>
📚 Documentation preview 📚: <a href="https://litestar-org.github.io/litestar-docs-preview/4762">https://litestar-org.github.io/litestar-docs-preview/4762</a>
````

</details>

<details><summary>diff preview</summary>

````diff
diff --git a/docs/conf.py b/docs/conf.py
index cad6c157b..44e40f1b4 100644
--- a/docs/conf.py
+++ b/docs/conf.py
@@ -191,7 +191,7 @@ nitpick_ignore = [
     (PY_CLASS, "litestar.background_tasks.P"),
     (PY_CLASS, "P.args"),
     (PY_CLASS, "P.kwargs"),
-    (PY_CLASS, "litestar.contrib.jinja.P"),
+    (PY_CLASS, "litestar.plugins.jinja.P"),
     (PY_CLASS, "litestar.plugins.mako.P"),
     (PY_CLASS, "MiniJinjaTemplate"),
     (PY_CLASS, "litestar.plugins.minijinja.MiniJinjaTemplate"),
diff --git a/docs/examples/plugins/flash_messages/jinja.py b/docs/examples/plugins/flash_messages/jinja.py
index 27721ddfa..541b1adfd 100644
--- a/docs/examples/plugins/flash_messages/jinja.py
+++ b/docs/examples/plugins/flash_messages/jinja.py
@@ -1,7 +1,7 @@
 from litestar import Litestar
-from litestar.contrib.jinja import JinjaTemplateEngine
 from litestar.middleware.session.server_side import ServerSideSessionConfig
 from litestar.plugins.flash import FlashConfig, FlashPlugin
+from litestar.plugins.jinja import JinjaTemplateEngine
 from litestar.template.config import TemplateConfig
 
 template_config = TemplateConfig(engine=JinjaTemplateEngine, directory="templates")
diff --git a/docs/examples/plugins/flash_messages/usage.py b/docs/examples/plugins/flash_messages/usage.py
index b9cfd71ab..7db00d2bd 100644
--- a/docs/examples/plugins/flash_messages/usage.py
+++ b/docs/examples/plugins/flash_messages/usage.py
@@ -1,7 +1,7 @@
 from litestar import Litestar, Request, get
-from litestar.contrib.jinja import JinjaTemplateEngine
 from litestar.middleware.session.server_side import ServerSideSessionConfig
 from litestar.plugins.flash import FlashConfig, FlashPlugin, flash
+from litestar.plugins.jinja import JinjaTemplateEngine
 from litestar.response import Template
 from litestar.template.config import TemplateConfig
 
diff --git a/docs/examples/templating/engine_instance_jinja.py b/docs/examples/templating/engine_instance_jinja.py
index 8e1880583..bb361323a 100644
--- a/docs/examples/templating/engine_instance_jinja.py
+++ b/docs/examples/templating/engine_instance_jinja.py
@@ -1,4 +1,4 @@
-from litestar.contrib.jinja import JinjaTemplateEngine
+from litestar.plugins.jinja import JinjaTemplateEngine
 from litestar.template.config import TemplateConfig
 
 template_config = TemplateConfig(engine=JinjaTemplateEngine, directory="templates")
diff --git a/docs/examples/templating/returning_templates_jinja.py b/docs/examples/templating/returning_templates_jinja.py
index eaf4ebc5a..25a7eb7a6 100644
--- a/docs/examples/templating/returning_templates_jinja.py
+++ b/docs/examples/templating/returning_templates_jinja.py
@@ -1,7 +1,7 @@
 from pathlib import Path
 
 from litestar import Litestar, get
-from litestar.contrib.jinja import JinjaTemplateEngine
+from litestar.plugins.jinja import JinjaTemplateEngine
 from litestar.response import Template
[388 more diff lines in the event store]
````

</details>

### seq 1386 · `issue:4716:closed:25503427470`

- time: 2026-05-13T22:25:04Z  ·  kind: **issue_closed**  ·  actor: cofin (-)  ·  authority: 1
- parent: `issue:4716`
- title: feat(jinja): deprecate litestar.contrib.jinja and migrate to litestar.plugins.jinja

### seq 1387 · `pr:4750:review_comment:3242871656`

- time: 2026-05-14T16:44:04Z  ·  kind: **comment**  ·  actor: Kumzy (MEMBER)  ·  authority: 2
- parent: `pr:4750`
- edited: yes (only the final text is available)
- files: `docs/usage/routing/handlers.rst`

<details open><summary>body</summary>

````text
Should be ``handler_name`` instead of ``name`` no?
````

</details>

### seq 1388 · `pr:4750:review_comment:3242892183`

- time: 2026-05-14T16:47:27Z  ·  kind: **comment**  ·  actor: Kumzy (MEMBER)  ·  authority: 2
- parent: `pr:4750`
- edited: yes (only the final text is available)
- files: `litestar/_kwargs/kwargs_model.py`

<details open><summary>body</summary>

````text
``Parameter`` instead of ``Param``?
````

</details>

### seq 1389 · `pr:4750:review_comment:3243070998`

- time: 2026-05-14T17:19:36Z  ·  kind: **comment**  ·  actor: provinzkraut (MEMBER)  ·  authority: 2
- parent: `pr:4750`
- edited: yes (only the final text is available)
- files: `docs/usage/routing/handlers.rst`

<details open><summary>body</summary>

````text
Yeah. Should also be `FromPath` :)
````

</details>

### seq 1390 · `pr:4773:opened`

- time: 2026-05-14T18:35:00Z  ·  kind: **pr_opened**  ·  actor: cofin (MEMBER)  ·  authority: 1
- title: feat(jinja): deprecate contrib module on v2

<details open><summary>body</summary>

````text
Summary:
- Add litestar.plugins.jinja and deprecate litestar.contrib.jinja imports.
- Add v2 deprecation tests in tests/unit/test_contrib/test_jinja.py.
- No manual changelog entry.

Tests:
- uv run --python 3.12 pytest tests/unit/test_contrib/test_jinja.py -v
- uv run --python 3.12 ruff check litestar/plugins/jinja.py litestar/contrib/jinja.py tests/unit/test_contrib/test_jinja.py
- uv run --python 3.12 ruff format --check litestar/plugins/jinja.py litestar/contrib/jinja.py tests/unit/test_contrib/test_jinja.py
- uv run --python 3.12 pyright litestar/plugins/jinja.py litestar/contrib/jinja.py tests/unit/test_contrib/test_jinja.py

<!-- docs-preview -->

<hr>
📚 Documentation preview 📚: <a href="https://litestar-org.github.io/litestar-docs-preview/4773">https://litestar-org.github.io/litestar-docs-preview/4773</a>
````

</details>

### seq 1391 · `pr:4774:opened`

- time: 2026-05-14T18:35:11Z  ·  kind: **pr_opened**  ·  actor: cofin (MEMBER)  ·  authority: 1
- title: feat(mako): deprecate contrib module on v2

<details open><summary>body</summary>

````text
Summary:
- Add litestar.plugins.mako and deprecate litestar.contrib.mako imports.
- Add v2 deprecation tests in tests/unit/test_contrib/test_mako.py.
- No manual changelog entry.

Tests:
- uv run --python 3.12 pytest tests/unit/test_contrib/test_mako.py -v
- uv run --python 3.12 ruff check litestar/plugins/mako.py litestar/contrib/mako.py tests/unit/test_contrib/test_mako.py
- uv run --python 3.12 ruff format --check litestar/plugins/mako.py litestar/contrib/mako.py tests/unit/test_contrib/test_mako.py
- uv run --python 3.12 pyright litestar/plugins/mako.py litestar/contrib/mako.py tests/unit/test_contrib/test_mako.py

<!-- docs-preview -->

<hr>
📚 Documentation preview 📚: <a href="https://litestar-org.github.io/litestar-docs-preview/4774">https://litestar-org.github.io/litestar-docs-preview/4774</a>
````

</details>

### seq 1392 · `pr:4775:opened`

- time: 2026-05-14T18:35:24Z  ·  kind: **pr_opened**  ·  actor: cofin (MEMBER)  ·  authority: 1
- title: feat(minijinja): deprecate contrib module on v2

<details open><summary>body</summary>

````text
Summary:
- Add litestar.plugins.minijinja and deprecate litestar.contrib.minijinja imports.
- Add v2 deprecation tests in tests/unit/test_contrib/test_minijinja.py.
- Preserve v2 MiniJinja behavior, including url_for_static_asset.
- No manual changelog entry.

Tests:
- uv run --python 3.12 pytest tests/unit/test_contrib/test_minijinja.py -v
- uv run --python 3.12 ruff check litestar/plugins/minijinja.py litestar/contrib/minijinja.py tests/unit/test_contrib/test_minijinja.py
- uv run --python 3.12 ruff format --check litestar/plugins/minijinja.py litestar/contrib/minijinja.py tests/unit/test_contrib/test_minijinja.py
- uv run --python 3.12 pyright litestar/plugins/minijinja.py litestar/contrib/minijinja.py tests/unit/test_contrib/test_minijinja.py

<!-- docs-preview -->

<hr>
📚 Documentation preview 📚: <a href="https://litestar-org.github.io/litestar-docs-preview/4775">https://litestar-org.github.io/litestar-docs-preview/4775</a>
````

</details>

### seq 1393 · `pr:4758:review:4292496674`

- time: 2026-05-14T18:39:56Z  ·  kind: **pr_review**  ·  actor: provinzkraut (MEMBER)  ·  authority: 2
- parent: `pr:4758`
- title: [APPROVED]

### seq 1394 · `pr:4759:review:4292503075`

- time: 2026-05-14T18:41:03Z  ·  kind: **pr_review**  ·  actor: provinzkraut (MEMBER)  ·  authority: 2
- parent: `pr:4759`
- title: [APPROVED]

### seq 1395 · `pr:4773:review:4292507737`

- time: 2026-05-14T18:41:55Z  ·  kind: **pr_review**  ·  actor: provinzkraut (MEMBER)  ·  authority: 2
- parent: `pr:4773`
- title: [APPROVED]

### seq 1396 · `pr:4759:merged`

- time: 2026-05-14T18:44:35Z  ·  kind: **pr_merged**  ·  actor: cofin (-)  ·  authority: 3
- title: feat(otel): backport litestar.plugins.opentelemetry + deprecate contrib namespace

<details open><summary>body</summary>

````text
This moves the OpenTelemetry integration to `litestar.plugins.opentelemetry` and turns `litestar.contrib.opentelemetry` into a deprecation shim. The same move landed on main as #4691; this is the v2 side, so 2.x users get both a real migration target on their current version and a `DeprecationWarning` pointing them at it. They can update imports while still on 2.x and upgrade cleanly to 3.0.0.

Three symbols are covered: `OpenTelemetryConfig`, `OpenTelemetryInstrumentationMiddleware`, and `OpenTelemetryPlugin`. The contrib location — which was the real implementation on v2 until now — becomes a thin PEP 562 `__getattr__` shim that re-exports from the plugin namespace.

```python
# before
from litestar.contrib.opentelemetry import OpenTelemetryPlugin

# after
from litestar.plugins.opentelemetry import OpenTelemetryPlugin
```

Two upstream bug fixes ride along with the move:

- A `route_handler is None` guard in the middleware helper, fixing a `KeyError` when the OTel middleware runs as the outermost layer before route resolution (#4468)
- Corrected client request/response hook signatures — three params instead of two, matching `opentelemetry-instrumentation-asgi` (#4466)

The config also exposes `tracer` and `http_capture_headers_*` fields that #4691 added on main.

Tests split cleanly: `tests/unit/test_contrib/test_opentelemetry.py` is now the deprecation suite (each access fires `DeprecationWarning` and resolves to the same object as the plugin namespace), and `tests/unit/test_plugins/test_opentelemetry.py` carries the behavior tests for the new namespace.

Deprecated in 2.22.0, removed in 3.0.0. Changelog entry added under the new 2.22.0 block.

<!-- docs-preview -->

<hr>
📚 Documentation preview 📚: <a href="https://litestar-org.github.io/litestar-docs-preview/4759">https://litestar-org.github.io/litestar-docs-preview/4759</a>
````

</details>

### seq 1397 · `pr:4776:opened`

- time: 2026-05-15T11:29:22Z  ·  kind: **pr_opened**  ·  actor: cbscsm (CONTRIBUTOR)  ·  authority: 1
- title: chore: add Python 3.14 classifier to pyproject.toml

<details open><summary>body</summary>

````text
<!--
By submitting this pull request, you agree to:
- follow [Litestar's Code of Conduct](https://github.com/litestar-org/.github/blob/main/CODE_OF_CONDUCT.md)
- follow [Litestar's contribution guidelines](https://github.com/litestar-org/.github/blob/main/CONTRIBUTING.md)
- follow the [PSFs's Code of Conduct](https://www.python.org/psf/conduct/)
- follow [Litestar's AI Policy](https://github.com/litestar-org/.github/blob/main/AI_POLICY.md)

If the pull request is not yet ready for review (e.g. tests or other checks are still failing),
please submit it as a draft PR, to avoid noise for reviewers.
-->

## Description
Python 3.14 support was added in #4649, but the corresponding classifier in `pyproject.toml` appears to have been missed.
This PR adds it so that PyPI metadata reflects the actual supported versions.

<!--
Please add in issue numbers this pull request will close, if applicable
Examples: Fixes #4321 or Closes #1234

Ensure you are using a supported keyword to properly link an issue:
https://docs.github.com/en/issues/tracking-your-work-with-issues/linking-a-pull-request-to-an-issue#linking-a-pull-request-to-an-issue-using-a-keyword
-->


<!-- docs-preview -->

<hr>
📚 Documentation preview 📚: <a href="https://litestar-org.github.io/litestar-docs-preview/4776">https://litestar-org.github.io/litestar-docs-preview/4776</a>
````

</details>

### seq 1398 · `pr:4776:review:4297798260`

- time: 2026-05-15T11:39:08Z  ·  kind: **pr_review**  ·  actor: provinzkraut (MEMBER)  ·  authority: 2
- parent: `pr:4776`
- title: [APPROVED]

### seq 1399 · `commit:0cdd6895bf49`

- time: 2026-05-15T11:39:15Z  ·  kind: **commit**  ·  actor: cbscsm (-)  ·  authority: 4
- parent: `pr:4776`
- title: chore: add Python 3.14 classifier to pyproject.toml (#4776)
- files: `pyproject.toml`

<details open><summary>body</summary>

````text
Add support for Python 3.14 in pyproject.toml classifiers
````

</details>

<details><summary>diff preview</summary>

````diff
diff --git a/pyproject.toml b/pyproject.toml
index afb87dde2..fed762741 100644
--- a/pyproject.toml
+++ b/pyproject.toml
@@ -22,6 +22,7 @@ classifiers = [
   "Programming Language :: Python :: 3.11",
   "Programming Language :: Python :: 3.12",
   "Programming Language :: Python :: 3.13",
+  "Programming Language :: Python :: 3.14",
   "Programming Language :: Python",
   "Topic :: Internet :: WWW/HTTP",
   "Topic :: Software Development :: Libraries",
````

</details>

### seq 1400 · `pr:4776:merged`

- time: 2026-05-15T11:39:15Z  ·  kind: **pr_merged**  ·  actor: cbscsm (-)  ·  authority: 3
- title: chore: add Python 3.14 classifier to pyproject.toml
- files: `pyproject.toml`

<details open><summary>body</summary>

````text
<!--
By submitting this pull request, you agree to:
- follow [Litestar's Code of Conduct](https://github.com/litestar-org/.github/blob/main/CODE_OF_CONDUCT.md)
- follow [Litestar's contribution guidelines](https://github.com/litestar-org/.github/blob/main/CONTRIBUTING.md)
- follow the [PSFs's Code of Conduct](https://www.python.org/psf/conduct/)
- follow [Litestar's AI Policy](https://github.com/litestar-org/.github/blob/main/AI_POLICY.md)

If the pull request is not yet ready for review (e.g. tests or other checks are still failing),
please submit it as a draft PR, to avoid noise for reviewers.
-->

## Description
Python 3.14 support was added in #4649, but the corresponding classifier in `pyproject.toml` appears to have been missed.
This PR adds it so that PyPI metadata reflects the actual supported versions.

<!--
Please add in issue numbers this pull request will close, if applicable
Examples: Fixes #4321 or Closes #1234

Ensure you are using a supported keyword to properly link an issue:
https://docs.github.com/en/issues/tracking-your-work-with-issues/linking-a-pull-request-to-an-issue#linking-a-pull-request-to-an-issue-using-a-keyword
-->


<!-- docs-preview -->

<hr>
📚 Documentation preview 📚: <a href="https://litestar-org.github.io/litestar-docs-preview/4776">https://litestar-org.github.io/litestar-docs-preview/4776</a>
````

</details>

<details><summary>diff preview</summary>

````diff
diff --git a/pyproject.toml b/pyproject.toml
index afb87dde2..fed762741 100644
--- a/pyproject.toml
+++ b/pyproject.toml
@@ -22,6 +22,7 @@ classifiers = [
   "Programming Language :: Python :: 3.11",
   "Programming Language :: Python :: 3.12",
   "Programming Language :: Python :: 3.13",
+  "Programming Language :: Python :: 3.14",
   "Programming Language :: Python",
   "Topic :: Internet :: WWW/HTTP",
   "Topic :: Software Development :: Libraries",
````

</details>

### seq 1401 · `pr:4777:opened`

- time: 2026-05-15T11:57:13Z  ·  kind: **pr_opened**  ·  actor: cbscsm (CONTRIBUTOR)  ·  authority: 1
- title: chore: clean up leftover Python 3.9/3.10 references

<details open><summary>body</summary>

````text
<!--
By submitting this pull request, you agree to:
- follow [Litestar's Code of Conduct](https://github.com/litestar-org/.github/blob/main/CODE_OF_CONDUCT.md)
- follow [Litestar's contribution guidelines](https://github.com/litestar-org/.github/blob/main/CONTRIBUTING.md)
- follow the [PSFs's Code of Conduct](https://www.python.org/psf/conduct/)
- follow [Litestar's AI Policy](https://github.com/litestar-org/.github/blob/main/AI_POLICY.md)

If the pull request is not yet ready for review (e.g. tests or other checks are still failing),
please submit it as a draft PR, to avoid noise for reviewers.
-->

## Description
Follow-up to #4644.

- `pyproject.toml`: drop the now-obsolete `:: 3.9` and `:: 3.10`
  classifiers (other version metadata was already updated in #4644).
- `CONTRIBUTING.rst`: bump the minimum Python version mentioned in the
  contributor guide from 3.9 to 3.11.

<!--
Please add in issue numbers this pull request will close, if applicable
Examples: Fixes #4321 or Closes #1234

Ensure you are using a supported keyword to properly link an issue:
https://docs.github.com/en/issues/tracking-your-work-with-issues/linking-a-pull-request-to-an-issue#linking-a-pull-request-to-an-issue-using-a-keyword
-->


<!-- docs-preview -->

<hr>
📚 Documentation preview 📚: <a href="https://litestar-org.github.io/litestar-docs-preview/4777">https://litestar-org.github.io/litestar-docs-preview/4777</a>
````

</details>

### seq 1402 · `pr:4777:review:4297944265`

- time: 2026-05-15T12:03:39Z  ·  kind: **pr_review**  ·  actor: provinzkraut (MEMBER)  ·  authority: 2
- parent: `pr:4777`
- title: [APPROVED]

### seq 1403 · `commit:d6690dee708c`

- time: 2026-05-15T12:07:25Z  ·  kind: **commit**  ·  actor: cbscsm (-)  ·  authority: 4
- parent: `pr:4777`
- title: chore: clean up leftover Python 3.9/3.10 references (#4777)
- files: `CONTRIBUTING.rst`, `pyproject.toml`

<details open><summary>body</summary>

````text
Apply dropping Python 3.9 and 3.10
````

</details>

<details><summary>diff preview</summary>

````diff
diff --git a/CONTRIBUTING.rst b/CONTRIBUTING.rst
index 1365c8f0d..6967ff1ec 100644
--- a/CONTRIBUTING.rst
+++ b/CONTRIBUTING.rst
@@ -7,8 +7,8 @@ Getting Started
 Supported Python Versions
 +++++++++++++++++++++++++
 
-The lowest currently supported version is Python 3.9.
-At a minimum you will need Python 3.9 for code changes and 3.13 if you plan on doing documentation building / changes.
+The lowest currently supported version is Python 3.11.
+At a minimum you will need Python 3.11 for code changes and 3.13 if you plan on doing documentation building / changes.
 
 You can use various tools to manage multiple Python versions on your system including:
 
@@ -142,7 +142,7 @@ enforce type safety. You can run them with:
 - ``make type-check`` to run both
 - ``make lint`` to run pre-commit hooks and type checkers.
 
-Our type checkers are run on Python 3.9 in CI, so you should make sure to run them on the same version locally as well.
+Our type checkers are run on Python 3.11 in CI, so you should make sure to run them on the same version locally as well.
 
 Project documentation
 ---------------------
diff --git a/pyproject.toml b/pyproject.toml
index fed762741..036c2603d 100644
--- a/pyproject.toml
+++ b/pyproject.toml
@@ -17,8 +17,6 @@ classifiers = [
   "License :: OSI Approved :: MIT License",
   "Natural Language :: English",
   "Operating System :: OS Independent",
-  "Programming Language :: Python :: 3.9",
-  "Programming Language :: Python :: 3.10",
   "Programming Language :: Python :: 3.11",
   "Programming Language :: Python :: 3.12",
   "Programming Language :: Python :: 3.13",
````

</details>

### seq 1404 · `pr:4777:merged`

- time: 2026-05-15T12:07:25Z  ·  kind: **pr_merged**  ·  actor: cbscsm (-)  ·  authority: 3
- title: chore: clean up leftover Python 3.9/3.10 references
- files: `CONTRIBUTING.rst`, `pyproject.toml`

<details open><summary>body</summary>

````text
<!--
By submitting this pull request, you agree to:
- follow [Litestar's Code of Conduct](https://github.com/litestar-org/.github/blob/main/CODE_OF_CONDUCT.md)
- follow [Litestar's contribution guidelines](https://github.com/litestar-org/.github/blob/main/CONTRIBUTING.md)
- follow the [PSFs's Code of Conduct](https://www.python.org/psf/conduct/)
- follow [Litestar's AI Policy](https://github.com/litestar-org/.github/blob/main/AI_POLICY.md)

If the pull request is not yet ready for review (e.g. tests or other checks are still failing),
please submit it as a draft PR, to avoid noise for reviewers.
-->

## Description
Follow-up to #4644.

- `pyproject.toml`: drop the now-obsolete `:: 3.9` and `:: 3.10`
  classifiers (other version metadata was already updated in #4644).
- `CONTRIBUTING.rst`: bump the minimum Python version mentioned in the
  contributor guide from 3.9 to 3.11.

<!--
Please add in issue numbers this pull request will close, if applicable
Examples: Fixes #4321 or Closes #1234

Ensure you are using a supported keyword to properly link an issue:
https://docs.github.com/en/issues/tracking-your-work-with-issues/linking-a-pull-request-to-an-issue#linking-a-pull-request-to-an-issue-using-a-keyword
-->


<!-- docs-preview -->

<hr>
📚 Documentation preview 📚: <a href="https://litestar-org.github.io/litestar-docs-preview/4777">https://litestar-org.github.io/litestar-docs-preview/4777</a>
````

</details>

<details><summary>diff preview</summary>

````diff
diff --git a/CONTRIBUTING.rst b/CONTRIBUTING.rst
index 1365c8f0d..6967ff1ec 100644
--- a/CONTRIBUTING.rst
+++ b/CONTRIBUTING.rst
@@ -7,8 +7,8 @@ Getting Started
 Supported Python Versions
 +++++++++++++++++++++++++
 
-The lowest currently supported version is Python 3.9.
-At a minimum you will need Python 3.9 for code changes and 3.13 if you plan on doing documentation building / changes.
+The lowest currently supported version is Python 3.11.
+At a minimum you will need Python 3.11 for code changes and 3.13 if you plan on doing documentation building / changes.
 
 You can use various tools to manage multiple Python versions on your system including:
 
@@ -142,7 +142,7 @@ enforce type safety. You can run them with:
 - ``make type-check`` to run both
 - ``make lint`` to run pre-commit hooks and type checkers.
 
-Our type checkers are run on Python 3.9 in CI, so you should make sure to run them on the same version locally as well.
+Our type checkers are run on Python 3.11 in CI, so you should make sure to run them on the same version locally as well.
 
 Project documentation
 ---------------------
diff --git a/pyproject.toml b/pyproject.toml
index fed762741..036c2603d 100644
--- a/pyproject.toml
+++ b/pyproject.toml
@@ -17,8 +17,6 @@ classifiers = [
   "License :: OSI Approved :: MIT License",
   "Natural Language :: English",
   "Operating System :: OS Independent",
-  "Programming Language :: Python :: 3.9",
-  "Programming Language :: Python :: 3.10",
   "Programming Language :: Python :: 3.11",
   "Programming Language :: Python :: 3.12",
   "Programming Language :: Python :: 3.13",
````

</details>

### seq 1405 · `pr:4776:comment:4459688331`

- time: 2026-05-15T12:19:50Z  ·  kind: **comment**  ·  actor: cbscsm (CONTRIBUTOR)  ·  authority: 1
- parent: `pr:4776`

<details open><summary>body</summary>

````text
@provinzkraut 
I think this can be cherry-picked into v2 too — #4524 added 3.14 support there but missed the classifier.
````

</details>

### seq 1406 · `pr:4778:opened`

- time: 2026-05-15T16:21:23Z  ·  kind: **pr_opened**  ·  actor: cbscsm (CONTRIBUTOR)  ·  authority: 1
- title: test: simplify test_recursive_schema_generation

<details open><summary>body</summary>

````text
<!--
By submitting this pull request, you agree to:
- follow [Litestar's Code of Conduct](https://github.com/litestar-org/.github/blob/main/CODE_OF_CONDUCT.md)
- follow [Litestar's contribution guidelines](https://github.com/litestar-org/.github/blob/main/CONTRIBUTING.md)
- follow the [PSFs's Code of Conduct](https://www.python.org/psf/conduct/)
- follow [Litestar's AI Policy](https://github.com/litestar-org/.github/blob/main/AI_POLICY.md)

If the pull request is not yet ready for review (e.g. tests or other checks are still failing),
please submit it as a draft PR, to avoid noise for reviewers.
-->

## Description
Follow-up to #4644 (Python 3.9/3.10 drop).

The enclosing `parametrize` originally ran two syntax variants (#2869); when the 3.8 variant was removed in #4010, the remaining variant stayed under `skipif(sys.version_info < (3, 10))`. With 3.11+ as the minimum, the skipif is dead — and once removed, the `parametrize` wraps a single unconditional entry.

- Remove the `skipif` and `parametrize`.
- Replace the fixture with a module-level constant.
- Remove `import sys` and the `request` fixture parameter.
 
<!--
Please add in issue numbers this pull request will close, if applicable
Examples: Fixes #4321 or Closes #1234

Ensure you are using a supported keyword to properly link an issue:
https://docs.github.com/en/issues/tracking-your-work-with-issues/linking-a-pull-request-to-an-issue#linking-a-pull-request-to-an-issue-using-a-keyword
-->


<!-- docs-preview -->

<hr>
📚 Documentation preview 📚: <a href="https://litestar-org.github.io/litestar-docs-preview/4778">https://litestar-org.github.io/litestar-docs-preview/4778</a>
````

</details>

### seq 1407 · `pr:4779:opened`

- time: 2026-05-15T16:42:02Z  ·  kind: **pr_opened**  ·  actor: cbscsm (CONTRIBUTOR)  ·  authority: 1
- title: docs: remove STOK from sponsors

<details open><summary>body</summary>

````text
<!--
By submitting this pull request, you agree to:
- follow [Litestar's Code of Conduct](https://github.com/litestar-org/.github/blob/main/CODE_OF_CONDUCT.md)
- follow [Litestar's contribution guidelines](https://github.com/litestar-org/.github/blob/main/CONTRIBUTING.md)
- follow the [PSFs's Code of Conduct](https://www.python.org/psf/conduct/)
- follow [Litestar's AI Policy](https://github.com/litestar-org/.github/blob/main/AI_POLICY.md)

If the pull request is not yet ready for review (e.g. tests or other checks are still failing),
please submit it as a draft PR, to avoid noise for reviewers.
-->

## Description
- `STOK` is no longer an active sponsor.
- Originally removed in #3915, but reintroduced in #4012 during the landing page rewrite.


<!--
Please add in issue numbers this pull request will close, if applicable
Examples: Fixes #4321 or Closes #1234

Ensure you are using a supported keyword to properly link an issue:
https://docs.github.com/en/issues/tracking-your-work-with-issues/linking-a-pull-request-to-an-issue#linking-a-pull-request-to-an-issue-using-a-keyword
-->


<!-- docs-preview -->

<hr>
📚 Documentation preview 📚: <a href="https://litestar-org.github.io/litestar-docs-preview/4779">https://litestar-org.github.io/litestar-docs-preview/4779</a>
````

</details>

### seq 1408 · `pr:4779:review:4300165923`

- time: 2026-05-15T17:49:14Z  ·  kind: **pr_review**  ·  actor: provinzkraut (MEMBER)  ·  authority: 2
- parent: `pr:4779`
- title: [APPROVED]

### seq 1409 · `commit:7b368aa44b54`

- time: 2026-05-15T17:49:21Z  ·  kind: **commit**  ·  actor: cbscsm (-)  ·  authority: 4
- parent: `pr:4779`
- title: docs: remove STOK from sponsors (#4779)
- files: `docs/index.rst`

<details open><summary>body</summary>

````text
docs: remove inactive Stok sponsor entry
````

</details>

<details><summary>diff preview</summary>

````diff
diff --git a/docs/index.rst b/docs/index.rst
index 064e76e0a..85f84885f 100644
--- a/docs/index.rst
+++ b/docs/index.rst
@@ -134,15 +134,6 @@ A huge thank you to our current sponsors:
 
          `Telemetry Sports <https://telemetrysports.com/>`_
 
-      .. grid-item-card::
-         :link: https://www.stok.kr/
-
-         .. image:: https://avatars.githubusercontent.com/u/144093421
-            :alt: Stok
-            :class: sponsor
-
-         `Stok <https://www.stok.kr/>`_
-
 We invite organizations and individuals to join our sponsorship program.
 By becoming a sponsor on platforms like `Polar <sponsor-polar_>`_, `GitHub <sponsor-github_>`_
 and `Open Collective <sponsor-oc_>`_, you can play a pivotal role in our project's growth.
````

</details>

### seq 1410 · `pr:4779:merged`

- time: 2026-05-15T17:49:21Z  ·  kind: **pr_merged**  ·  actor: cbscsm (-)  ·  authority: 3
- title: docs: remove STOK from sponsors
- files: `docs/index.rst`

<details open><summary>body</summary>

````text
<!--
By submitting this pull request, you agree to:
- follow [Litestar's Code of Conduct](https://github.com/litestar-org/.github/blob/main/CODE_OF_CONDUCT.md)
- follow [Litestar's contribution guidelines](https://github.com/litestar-org/.github/blob/main/CONTRIBUTING.md)
- follow the [PSFs's Code of Conduct](https://www.python.org/psf/conduct/)
- follow [Litestar's AI Policy](https://github.com/litestar-org/.github/blob/main/AI_POLICY.md)

If the pull request is not yet ready for review (e.g. tests or other checks are still failing),
please submit it as a draft PR, to avoid noise for reviewers.
-->

## Description
- `STOK` is no longer an active sponsor.
- Originally removed in #3915, but reintroduced in #4012 during the landing page rewrite.


<!--
Please add in issue numbers this pull request will close, if applicable
Examples: Fixes #4321 or Closes #1234

Ensure you are using a supported keyword to properly link an issue:
https://docs.github.com/en/issues/tracking-your-work-with-issues/linking-a-pull-request-to-an-issue#linking-a-pull-request-to-an-issue-using-a-keyword
-->


<!-- docs-preview -->

<hr>
📚 Documentation preview 📚: <a href="https://litestar-org.github.io/litestar-docs-preview/4779">https://litestar-org.github.io/litestar-docs-preview/4779</a>
````

</details>

<details><summary>diff preview</summary>

````diff
diff --git a/docs/index.rst b/docs/index.rst
index 064e76e0a..85f84885f 100644
--- a/docs/index.rst
+++ b/docs/index.rst
@@ -134,15 +134,6 @@ A huge thank you to our current sponsors:
 
          `Telemetry Sports <https://telemetrysports.com/>`_
 
-      .. grid-item-card::
-         :link: https://www.stok.kr/
-
-         .. image:: https://avatars.githubusercontent.com/u/144093421
-            :alt: Stok
-            :class: sponsor
-
-         `Stok <https://www.stok.kr/>`_
-
 We invite organizations and individuals to join our sponsorship program.
 By becoming a sponsor on platforms like `Polar <sponsor-polar_>`_, `GitHub <sponsor-github_>`_
 and `Open Collective <sponsor-oc_>`_, you can play a pivotal role in our project's growth.
````

</details>

### seq 1411 · `pr:4778:review:4300168061`

- time: 2026-05-15T17:49:38Z  ·  kind: **pr_review**  ·  actor: provinzkraut (MEMBER)  ·  authority: 2
- parent: `pr:4778`
- title: [APPROVED]

### seq 1412 · `commit:11e9731f0158`

- time: 2026-05-15T17:53:50Z  ·  kind: **commit**  ·  actor: cbscsm (-)  ·  authority: 4
- parent: `pr:4778`
- title: test: simplify test_recursive_schema_generation (#4778)
- files: `tests/unit/test_openapi/test_spec_generation.py`

<details open><summary>body</summary>

````text
Simplify test_recursive_schema_generation
````

</details>

<details><summary>diff preview</summary>

````diff
diff --git a/tests/unit/test_openapi/test_spec_generation.py b/tests/unit/test_openapi/test_spec_generation.py
index fc8132d63..1a7a6eae3 100644
--- a/tests/unit/test_openapi/test_spec_generation.py
+++ b/tests/unit/test_openapi/test_spec_generation.py
@@ -1,4 +1,3 @@
-import sys
 from collections.abc import Callable
 from types import ModuleType
 from typing import Any
@@ -104,9 +103,7 @@ def test_msgspec_schema() -> None:
         }
 
 
-@pytest.fixture()
-def py_310_module_content() -> str:
-    return """
+MODULE_CONTENT = """
 from __future__ import annotations
 
 from msgspec import Struct
@@ -135,23 +132,8 @@ async def test() -> A:
 """
 
 
-@pytest.mark.parametrize(
-    ("fixture_name",),
-    [
-        pytest.param(
-            "py_310_module_content",
-            marks=pytest.mark.skipif(
-                sys.version_info < (3, 10),
-                reason="requires python 3.10",
-            ),
-        ),
-    ],
-)
-def test_recursive_schema_generation(
-    fixture_name: str, create_module: Callable[[str], ModuleType], request: pytest.FixtureRequest
-) -> None:
-    module_content = request.getfixturevalue(fixture_name)
-    module = create_module(module_content)
+def test_recursive_schema_generation(create_module: Callable[[str], ModuleType]) -> None:
+    module = create_module(MODULE_CONTENT)
     with create_test_client(module.test, debug=True) as client:
         schema = client.app.openapi_schema
         assert schema
````

</details>

### seq 1413 · `pr:4778:merged`

- time: 2026-05-15T17:53:50Z  ·  kind: **pr_merged**  ·  actor: cbscsm (-)  ·  authority: 3
- title: test: simplify test_recursive_schema_generation
- files: `tests/unit/test_openapi/test_spec_generation.py`

<details open><summary>body</summary>

````text
<!--
By submitting this pull request, you agree to:
- follow [Litestar's Code of Conduct](https://github.com/litestar-org/.github/blob/main/CODE_OF_CONDUCT.md)
- follow [Litestar's contribution guidelines](https://github.com/litestar-org/.github/blob/main/CONTRIBUTING.md)
- follow the [PSFs's Code of Conduct](https://www.python.org/psf/conduct/)
- follow [Litestar's AI Policy](https://github.com/litestar-org/.github/blob/main/AI_POLICY.md)

If the pull request is not yet ready for review (e.g. tests or other checks are still failing),
please submit it as a draft PR, to avoid noise for reviewers.
-->

## Description
Follow-up to #4644 (Python 3.9/3.10 drop).

The enclosing `parametrize` originally ran two syntax variants (#2869); when the 3.8 variant was removed in #4010, the remaining variant stayed under `skipif(sys.version_info < (3, 10))`. With 3.11+ as the minimum, the skipif is dead — and once removed, the `parametrize` wraps a single unconditional entry.

- Remove the `skipif` and `parametrize`.
- Replace the fixture with a module-level constant.
- Remove `import sys` and the `request` fixture parameter.
 
<!--
Please add in issue numbers this pull request will close, if applicable
Examples: Fixes #4321 or Closes #1234

Ensure you are using a supported keyword to properly link an issue:
https://docs.github.com/en/issues/tracking-your-work-with-issues/linking-a-pull-request-to-an-issue#linking-a-pull-request-to-an-issue-using-a-keyword
-->


<!-- docs-preview -->

<hr>
📚 Documentation preview 📚: <a href="https://litestar-org.github.io/litestar-docs-preview/4778">https://litestar-org.github.io/litestar-docs-preview/4778</a>
````

</details>

<details><summary>diff preview</summary>

````diff
diff --git a/tests/unit/test_openapi/test_spec_generation.py b/tests/unit/test_openapi/test_spec_generation.py
index fc8132d63..1a7a6eae3 100644
--- a/tests/unit/test_openapi/test_spec_generation.py
+++ b/tests/unit/test_openapi/test_spec_generation.py
@@ -1,4 +1,3 @@
-import sys
 from collections.abc import Callable
 from types import ModuleType
 from typing import Any
@@ -104,9 +103,7 @@ def test_msgspec_schema() -> None:
         }
 
 
-@pytest.fixture()
-def py_310_module_content() -> str:
-    return """
+MODULE_CONTENT = """
 from __future__ import annotations
 
 from msgspec import Struct
@@ -135,23 +132,8 @@ async def test() -> A:
 """
 
 
-@pytest.mark.parametrize(
-    ("fixture_name",),
-    [
-        pytest.param(
-            "py_310_module_content",
-            marks=pytest.mark.skipif(
-                sys.version_info < (3, 10),
-                reason="requires python 3.10",
-            ),
-        ),
-    ],
-)
-def test_recursive_schema_generation(
-    fixture_name: str, create_module: Callable[[str], ModuleType], request: pytest.FixtureRequest
-) -> None:
-    module_content = request.getfixturevalue(fixture_name)
-    module = create_module(module_content)
+def test_recursive_schema_generation(create_module: Callable[[str], ModuleType]) -> None:
+    module = create_module(MODULE_CONTENT)
     with create_test_client(module.test, debug=True) as client:
         schema = client.app.openapi_schema
         assert schema
````

</details>

### seq 1414 · `pr:4750:review:4303653035`

- time: 2026-05-16T12:47:27Z  ·  kind: **pr_review**  ·  actor: sobolevn (MEMBER)  ·  authority: 2
- parent: `pr:4750`
- title: [COMMENTED]

<details open><summary>body</summary>

````text
I haven't reviewed all 3000 changed lines 🙈, but I like the design.

I have a pretty similar one in DMR.
Thanks a lot for working on this!

Question: 

```python
@put("/{item_title:str}")
async def update_item(item_title: FromPath[str]): ...
```

we still define the type twice. What do others think: is that a problem? Can we solve this with `FromPath` now?
````

</details>

### seq 1415 · `pr:4750:comment:4466950836`

- time: 2026-05-16T13:13:44Z  ·  kind: **comment**  ·  actor: provinzkraut (MEMBER)  ·  authority: 2
- parent: `pr:4750`

<details open><summary>body</summary>

````text
> I haven't reviewed all 3000 changed lines 🙈, but I like the design.
Yeah it's a lot, I know :sweat_smile: 
But most of it is quite trivial (about 90% of the code changes were made with a few `sed` calls).


> Question:
> 
> ```python
> @put("/{item_title:str}")
> async def update_item(item_title: FromPath[str]): ...
> ```
> 
> we still define the type twice. What do others think: is that a problem? Can we solve this with `FromPath` now?

Nothing really changed in that regard. We *could* make that typing optional, but then you'd have less consistency. The issue is, what happens in cases where the path parameter isn't consumed? We still need to generate an OpenAPI schema for it, so then you would have to specify it there.
````

</details>

### seq 1416 · `issue:4601:closed:25612803168`

- time: 2026-05-16T18:13:56Z  ·  kind: **issue_closed**  ·  actor: fannigurt (-)  ·  authority: 1
- parent: `issue:4601`
- title: Can't find Litestar on https://skills.sh 🦾

### seq 1417 · `issue:4601:comment:4469545662`

- time: 2026-05-17T06:05:18Z  ·  kind: **comment**  ·  actor: euri10 (CONTRIBUTOR)  ·  authority: 1
- parent: `issue:4601`

<details open><summary>body</summary>

````text
there is https://github.com/litestar-org/litestar-skills/ @fannigurt
````

</details>

### seq 1418 · `pr:4758:merged`

- time: 2026-05-17T12:24:38Z  ·  kind: **pr_merged**  ·  actor: cofin (-)  ·  authority: 3
- title: feat: deprecate litestar.repository in favor of advanced_alchemy

<details open><summary>body</summary>

````text
This deprecates `litestar.repository` in favor of `advanced_alchemy`. The `litestar.repository` module — including its `filters`, `exceptions`, `handlers`, `abc`, and `testing` submodules — will be removed before 3.0.0, and this lands the deprecation on the v2 line so users have a release to migrate against.

The new home for everything is `advanced_alchemy`:

- `advanced_alchemy.filters` for the filter types
- `advanced_alchemy.exceptions` for the repository exceptions
- `advanced_alchemy.repository.SQLAlchemyAsyncRepository` / `SQLAlchemySyncRepository` for the abstract base classes
- `advanced_alchemy.repository.memory.SQLAlchemyAsyncMockRepository` / `SQLAlchemySyncMockRepository` for the generic mock under `litestar.repository.testing`

Each public symbol's warning text spells out exactly what to import instead, so users get a one-line fix from the `DeprecationWarning` itself.

Under the hood this is PEP 562 `__getattr__` shims at every submodule entry point. Importing `litestar.repository` is silent; only attribute access fires the warning, so test runs that touch the package transitively don't get spammed.

Documentation gets a `.. deprecated:: 2.22.0` notice on each of the three reference pages, and there's a changelog entry under a new `2.22.0` block. A parametrized test in `tests/unit/test_deprecations.py` asserts every public symbol fires `DeprecationWarning` and that the message names the `advanced_alchemy` target.

### Note on `nitpick_ignore`

The deprecation notes cross-reference `advanced_alchemy` classes via `:class:` directives. Those can't be resolved through intersphinx right now — advanced-alchemy's `objects.inv` is missing `py:class` entries for everything under `advanced_alchemy.repository` and `advanced_alchemy.repository.memory` (only `py:parameter` entries are indexed). Filed upstream as [advanced-alchemy#729](https://github.com/litestar-org/advanced-alchemy/issues/729).

As a temporary workaround, this PR adds three entries to `nitpick_ignore` in `docs/conf.py`, matching the existing entry for `SQLAlchemyAsyncRepository`:

- `advanced_alchemy.repository.SQLAlchemySyncRepository`
- `advanced_alchemy.repository.memory.SQLAlchemyAsyncMockRepository`
- `advanced_alchemy.repository.memory.SQLAlchemySyncMockRepository`

Once the upstream fix ships and the v3.x line picks up the new inventory, those entries can be removed.

Closes #4721 once merged. The main-side migration of in-tree callers landed in #4735.


<!-- docs-preview -->

<hr>
📚 Documentation preview 📚: <a href="https://litestar-org.github.io/litestar-docs-preview/4758">https://litestar-org.github.io/litestar-docs-preview/4758</a>
````

</details>

### seq 1419 · `pr:4775:review:4305441926`

- time: 2026-05-17T12:37:55Z  ·  kind: **pr_review**  ·  actor: provinzkraut (MEMBER)  ·  authority: 2
- parent: `pr:4775`
- title: [APPROVED]

### seq 1420 · `pr:4773:merged`

- time: 2026-05-17T12:38:03Z  ·  kind: **pr_merged**  ·  actor: cofin (-)  ·  authority: 3
- title: feat(jinja): deprecate contrib module on v2

<details open><summary>body</summary>

````text
Summary:
- Add litestar.plugins.jinja and deprecate litestar.contrib.jinja imports.
- Add v2 deprecation tests in tests/unit/test_contrib/test_jinja.py.
- No manual changelog entry.

Tests:
- uv run --python 3.12 pytest tests/unit/test_contrib/test_jinja.py -v
- uv run --python 3.12 ruff check litestar/plugins/jinja.py litestar/contrib/jinja.py tests/unit/test_contrib/test_jinja.py
- uv run --python 3.12 ruff format --check litestar/plugins/jinja.py litestar/contrib/jinja.py tests/unit/test_contrib/test_jinja.py
- uv run --python 3.12 pyright litestar/plugins/jinja.py litestar/contrib/jinja.py tests/unit/test_contrib/test_jinja.py

<!-- docs-preview -->

<hr>
📚 Documentation preview 📚: <a href="https://litestar-org.github.io/litestar-docs-preview/4773">https://litestar-org.github.io/litestar-docs-preview/4773</a>
````

</details>

### seq 1421 · `pr:4774:merged`

- time: 2026-05-17T12:49:12Z  ·  kind: **pr_merged**  ·  actor: cofin (-)  ·  authority: 3
- title: feat(mako): deprecate contrib module on v2

<details open><summary>body</summary>

````text
Summary:
- Add litestar.plugins.mako and deprecate litestar.contrib.mako imports.
- Add v2 deprecation tests in tests/unit/test_contrib/test_mako.py.
- No manual changelog entry.

Tests:
- uv run --python 3.12 pytest tests/unit/test_contrib/test_mako.py -v
- uv run --python 3.12 ruff check litestar/plugins/mako.py litestar/contrib/mako.py tests/unit/test_contrib/test_mako.py
- uv run --python 3.12 ruff format --check litestar/plugins/mako.py litestar/contrib/mako.py tests/unit/test_contrib/test_mako.py
- uv run --python 3.12 pyright litestar/plugins/mako.py litestar/contrib/mako.py tests/unit/test_contrib/test_mako.py

<!-- docs-preview -->

<hr>
📚 Documentation preview 📚: <a href="https://litestar-org.github.io/litestar-docs-preview/4774">https://litestar-org.github.io/litestar-docs-preview/4774</a>
````

</details>


---

## ⟶ checkpoint 2 (as_of 2026-05-17T12:49:12Z)

---
