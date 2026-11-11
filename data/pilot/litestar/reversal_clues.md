# Decision-reversal leads — litestar-org/litestar

Keyword leads only (revert / switch to / replace / migrate / instead of / deprecate / remove / drop support / rollback / rename / breaking). They are reading aids, not answers: read the discussion before writing a question.

## Inside the pilot window (22 titled events)

- seq 1322 · 2026-05-10T00:20:05Z · `pr:4760:opened` · pr_opened · feat(minijinja): migrate litestar.contrib.minijinja to litestar.plugins.minijinja
- seq 1323 · 2026-05-10T00:20:23Z · `issue:4761:opened` · issue_opened · chore(minijinja): cherry-pick litestar.plugins.minijinja onto v2 and deprecate litestar.contrib.minijinja
- seq 1326 · 2026-05-10T00:36:11Z · `pr:4762:opened` · pr_opened · feat(jinja): migrate litestar.contrib.jinja to litestar.plugins.jinja
- seq 1327 · 2026-05-10T00:36:34Z · `issue:4763:opened` · issue_opened · chore(jinja): cherry-pick litestar.plugins.jinja onto v2 and deprecate litestar.contrib.jinja
- seq 1328 · 2026-05-10T00:39:23Z · `pr:4764:opened` · pr_opened · feat(mako): migrate litestar.contrib.mako to litestar.plugins.mako
- seq 1329 · 2026-05-10T00:39:49Z · `issue:4765:opened` · issue_opened · chore(mako): cherry-pick litestar.plugins.mako onto v2 and deprecate litestar.contrib.mako
- seq 1359 · 2026-05-11T15:29:47Z · `commit:893d30d9ea7f` · commit · feat(minijinja): migrate litestar.contrib.minijinja to litestar.plugins.minijinja (#4760)
- seq 1360 · 2026-05-11T15:29:47Z · `pr:4760:merged` · pr_merged · feat(minijinja): migrate litestar.contrib.minijinja to litestar.plugins.minijinja
- seq 1372 · 2026-05-11T21:06:45Z · `commit:2a1f093f47ac` · commit · feat(mako): migrate litestar.contrib.mako to litestar.plugins.mako (#4764)
- seq 1373 · 2026-05-11T21:06:45Z · `pr:4764:merged` · pr_merged · feat(mako): migrate litestar.contrib.mako to litestar.plugins.mako
- seq 1384 · 2026-05-13T22:25:02Z · `commit:60d87d2a81d0` · commit · feat(jinja): migrate litestar.contrib.jinja to litestar.plugins.jinja (#4762)
- seq 1385 · 2026-05-13T22:25:02Z · `pr:4762:merged` · pr_merged · feat(jinja): migrate litestar.contrib.jinja to litestar.plugins.jinja
- seq 1390 · 2026-05-14T18:35:00Z · `pr:4773:opened` · pr_opened · feat(jinja): deprecate contrib module on v2
- seq 1391 · 2026-05-14T18:35:11Z · `pr:4774:opened` · pr_opened · feat(mako): deprecate contrib module on v2
- seq 1392 · 2026-05-14T18:35:24Z · `pr:4775:opened` · pr_opened · feat(minijinja): deprecate contrib module on v2
- seq 1396 · 2026-05-14T18:44:35Z · `pr:4759:merged` · pr_merged · feat(otel): backport litestar.plugins.opentelemetry + deprecate contrib namespace
- seq 1407 · 2026-05-15T16:42:02Z · `pr:4779:opened` · pr_opened · docs: remove STOK from sponsors
- seq 1409 · 2026-05-15T17:49:21Z · `commit:7b368aa44b54` · commit · docs: remove STOK from sponsors (#4779)
- seq 1410 · 2026-05-15T17:49:21Z · `pr:4779:merged` · pr_merged · docs: remove STOK from sponsors
- seq 1418 · 2026-05-17T12:24:38Z · `pr:4758:merged` · pr_merged · feat: deprecate litestar.repository in favor of advanced_alchemy
- seq 1420 · 2026-05-17T12:38:03Z · `pr:4773:merged` · pr_merged · feat(jinja): deprecate contrib module on v2
- seq 1421 · 2026-05-17T12:49:12Z · `pr:4774:merged` · pr_merged · feat(mako): deprecate contrib module on v2

## Comments/reviews in the window whose text mentions a keyword (4)

- seq 1325 · `pr:4754:comment:4414034379` · cofin: …the PR.  I should have added some more clarity on the issue and the process for deprecation since the main branch has already been bumped to 3.0.0.    I'm going to close…
- seq 1345 · `pr:4767:comment:4415573053` · TanayK07: …to my approach. I'm not touching middleware at all, so middleware introspection breaking for subclasses isnt a problem here.  …
- seq 1387 · `pr:4750:review_comment:3242871656` · Kumzy: …Should be ``handler_name`` instead of ``name`` no?…
- seq 1388 · `pr:4750:review_comment:3242892183` · Kumzy: …``Parameter`` instead of ``Param``?…

## Whole fetched range (2025-11-11T00:00:00Z → 2026-11-11T20:23:16Z): merged PRs, commits, issues (96)

- seq 170 · 2025-12-02 · `issue:4510:opened` · disable_stack_trace suppresses exception logging entirely instead of only stack traces
- seq 230 · 2025-12-13 · `commit:e44964c2ba2e` · fix: Re-submit Redoc CDN migration using a clean branch (post Shai-hulud 2.0 incident) (#4513)
- seq 231 · 2025-12-13 · `pr:4513:merged` · fix: Re-submit Redoc CDN migration using a clean branch (post Shai-hulud 2.0 incident)
- seq 415 · 2026-01-08 · `commit:896fe1f69ea3` · chore: remove fast-query-parsers (#4545)
- seq 416 · 2026-01-08 · `pr:4545:merged` · chore: remove fast-query-parsers
- seq 651 · 2026-02-15 · `commit:f5008b3c512e` · fix(sse): remove redundant cast of  `ServerSentEventMessage.comment` to string (#4600)
- seq 652 · 2026-02-15 · `pr:4600:merged` · fix(sse): remove redundant cast of  `ServerSentEventMessage.comment` to string
- seq 760 · 2026-03-01 · `commit:2613a77c4f5d` · fix(ci): update docs preview to edit PR description instead of comment (#4620)
- seq 761 · 2026-03-01 · `pr:4620:merged` · fix(ci): update docs preview to edit PR description instead of comment
- seq 862 · 2026-03-25 · `commit:5962108cfa6e` · feat!: Drop support for Python 3.9 and 3.10 (#4644)
- seq 863 · 2026-03-25 · `pr:4644:merged` · chore!: Drop support for Python 3.9 and 3.10
- seq 928 · 2026-04-02 · `commit:ab72cc570f98` · chore: remove unused github action
- seq 1022 · 2026-04-12 · `issue:4688:opened` · chore: fix pyright config key and remove 307 unnecessary type: ignore comments
- seq 1114 · 2026-04-16 · `commit:8402b7ba724d` · test: Remove deprecated `asyncio.WindowsSelectorEventLoopPolicy`  (#4704)
- seq 1115 · 2026-04-16 · `pr:4704:merged` · test: Remove deprecated `asyncio.WindowsSelectorEventLoopPolicy` 
- seq 1120 · 2026-04-16 · `commit:b3a625b06a5b` · ci: Remove codeql (#4706)
- seq 1121 · 2026-04-16 · `pr:4706:merged` · ci: Remove codeql
- seq 1170 · 2026-04-25 · `issue:4716:opened` · feat(jinja): deprecate litestar.contrib.jinja and migrate to litestar.plugins.jinja
- seq 1171 · 2026-04-25 · `issue:4717:opened` · feat(mako): deprecate litestar.contrib.mako and migrate to litestar.plugins.mako
- seq 1172 · 2026-04-25 · `issue:4718:opened` · feat(minijinja): deprecate litestar.contrib.minijinja and migrate to litestar.plugins.minijinja
- seq 1174 · 2026-04-25 · `issue:4720:opened` · chore!: remove litestar.contrib namespace before 3.0.0 GA
- seq 1175 · 2026-04-25 · `issue:4721:opened` · chore(repository): deprecate litestar.repository in favor of advanced_alchemy
- seq 1176 · 2026-04-25 · `issue:4722:opened` · chore(pydantic): finalize contrib.pydantic → plugins.pydantic migration
- seq 1180 · 2026-04-25 · `issue:4726:opened` · chore(attrs): finalize contrib.attrs → plugins.attrs migration
- seq 1181 · 2026-04-25 · `issue:4727:opened` · chore(prometheus): finalize contrib.prometheus → plugins.prometheus migration
- seq 1182 · 2026-04-25 · `issue:4728:opened` · chore(jwt): finalize contrib.jwt → security.jwt migration
- seq 1212 · 2026-04-26 · `commit:27167cb81884` · chore(piccolo): remove stale piccolo intersphinx mapping (#4732)
- seq 1213 · 2026-04-26 · `pr:4732:merged` · chore(piccolo): remove stale piccolo intersphinx mapping
- seq 1224 · 2026-04-26 · `commit:d63f917fda7a` · feat: Replace zstandard with backports.zstd for better compatibility with Python3.14+ (#4708)
- seq 1225 · 2026-04-26 · `pr:4708:merged` · feat: Replace zstandard with backports.zstd for better compatibility with Python3.14+
- seq 1235 · 2026-04-26 · `commit:f4d351f9702c` · refactor(repository): migrate in-tree callers to advanced_alchemy.filters (#4735)
- seq 1236 · 2026-04-26 · `pr:4735:merged` · refactor(repository): migrate in-tree callers to advanced_alchemy.filters
- seq 1323 · 2026-05-10 · `issue:4761:opened` · chore(minijinja): cherry-pick litestar.plugins.minijinja onto v2 and deprecate litestar.contrib.minijinja
- seq 1327 · 2026-05-10 · `issue:4763:opened` · chore(jinja): cherry-pick litestar.plugins.jinja onto v2 and deprecate litestar.contrib.jinja
- seq 1329 · 2026-05-10 · `issue:4765:opened` · chore(mako): cherry-pick litestar.plugins.mako onto v2 and deprecate litestar.contrib.mako
- seq 1359 · 2026-05-11 · `commit:893d30d9ea7f` · feat(minijinja): migrate litestar.contrib.minijinja to litestar.plugins.minijinja (#4760)
- seq 1360 · 2026-05-11 · `pr:4760:merged` · feat(minijinja): migrate litestar.contrib.minijinja to litestar.plugins.minijinja
- seq 1372 · 2026-05-11 · `commit:2a1f093f47ac` · feat(mako): migrate litestar.contrib.mako to litestar.plugins.mako (#4764)
- seq 1373 · 2026-05-11 · `pr:4764:merged` · feat(mako): migrate litestar.contrib.mako to litestar.plugins.mako
- seq 1384 · 2026-05-13 · `commit:60d87d2a81d0` · feat(jinja): migrate litestar.contrib.jinja to litestar.plugins.jinja (#4762)
- seq 1385 · 2026-05-13 · `pr:4762:merged` · feat(jinja): migrate litestar.contrib.jinja to litestar.plugins.jinja
- seq 1396 · 2026-05-14 · `pr:4759:merged` · feat(otel): backport litestar.plugins.opentelemetry + deprecate contrib namespace
- seq 1409 · 2026-05-15 · `commit:7b368aa44b54` · docs: remove STOK from sponsors (#4779)
- seq 1410 · 2026-05-15 · `pr:4779:merged` · docs: remove STOK from sponsors
- seq 1418 · 2026-05-17 · `pr:4758:merged` · feat: deprecate litestar.repository in favor of advanced_alchemy
- seq 1420 · 2026-05-17 · `pr:4773:merged` · feat(jinja): deprecate contrib module on v2
- seq 1421 · 2026-05-17 · `pr:4774:merged` · feat(mako): deprecate contrib module on v2
- seq 1422 · 2026-05-17 · `pr:4775:merged` · feat(minijinja): deprecate contrib module on v2
- seq 1511 · 2026-05-23 · `commit:d203d47aedaa` · ci: Remove dependency on external conventional commits linter (#4800)
- seq 1512 · 2026-05-23 · `pr:4800:merged` · ci: Remove dependency on external conventional commits linter
- seq 1588 · 2026-05-26 · `pr:4808:merged` · feat(di): Deprecate `params.Dependency`, introduce `di.NamedDependency` and `params.SkipValidation`
- seq 1590 · 2026-05-26 · `commit:bea9a04b3131` · feat(di): Deprecate `params.Dependency`, introduce `di.NamedDependency` and `params.SkipValidation` (cherry-picked from #4808) (#4812)
- seq 1591 · 2026-05-26 · `pr:4812:merged` · feat(di): Deprecate `params.Dependency`, introduce `di.NamedDependency` and `params.SkipValidation` (cherry-picked from #4808)
- seq 1594 · 2026-05-27 · `commit:0d171198187b` · docs: Rewrite migration guides (#4798)
- seq 1595 · 2026-05-27 · `pr:4798:merged` · docs: Rewrite migration guides
- seq 1620 · 2026-05-30 · `commit:79516e490f1e` · chore(core)!: Remove deprecated `params.Dependency` and `params.DependencyKwarg` (#4818)
- seq 1621 · 2026-05-30 · `pr:4818:merged` · chore(core)!: Remove deprecated `params.Dependency` and `params.DependencyKwarg`
- seq 1623 · 2026-05-30 · `commit:0effebc71053` · feat(core)!: Remove deprecated function parameter default declarations for metadata (#4819)
- seq 1624 · 2026-05-30 · `pr:4819:merged` · feat(core)!: Remove deprecated function parameter default declarations for metadata
- seq 1678 · 2026-06-06 · `pr:4824:merged` · feat(core): Deprecate implicitly declared dependencies
- seq 1686 · 2026-06-07 · `commit:dadb6d168f44` · feat(core): Deprecate implicitly declared dependencies (cherry-pick #4824) (#4836)
- seq 1687 · 2026-06-07 · `pr:4836:merged` · feat(core): Deprecate implicitly declared dependencies (cherry-pick #4824)
- seq 2040 · 2026-07-26 · `commit:014c58b11d66` · chore!: remove litestar.contrib namespace (#4934)
- seq 2041 · 2026-07-26 · `pr:4934:merged` · chore!: remove litestar.contrib namespace
- seq 2084 · 2026-07-31 · `commit:0f7fce6bac6b` · fix: remove duplicated word in changelog (#4954)
- seq 2085 · 2026-07-31 · `pr:4954:merged` · fix: remove duplicated word in changelog
- seq 2124 · 2026-08-07 · `commit:10367e821ff8` · docs: remove duplicated words in documentation (#4965)
- seq 2125 · 2026-08-07 · `pr:4965:merged` · docs: remove duplicated words in documentation
- seq 2215 · 2026-08-15 · `commit:4a2124f15c36` · refactor(middleware): migrate CORSMiddleware to ASGIMiddleware (#4952)
- seq 2216 · 2026-08-15 · `pr:4952:merged` · refactor(middleware): migrate CORSMiddleware to ASGIMiddleware
- seq 2224 · 2026-08-15 · `commit:8b48327da7ec` · feat: Remove RapiDoc Plugin (#4975) (#4977)
- seq 2225 · 2026-08-15 · `pr:4977:merged` · feat: Remove RapiDoc Plugin (#4975)
- seq 2287 · 2026-08-17 · `commit:49a61dc3e53f` · refactor(middleware): migrate ResponseCacheMiddleware to ASGIMiddleware (#4953)
- seq 2288 · 2026-08-17 · `pr:4953:merged` · refactor(middleware): migrate ResponseCacheMiddleware to ASGIMiddleware
- seq 2357 · 2026-08-24 · `commit:6a83f0af090d` · fix: remove duplicated words from two error messages (#5017)
- seq 2358 · 2026-08-24 · `pr:5017:merged` · fix: remove duplicated words from two error messages
- seq 2367 · 2026-08-26 · `issue:5020:opened` · Bug: click 8.5.0 breaks test collection via rich-click get_binary_stream deprecation
- seq 2553 · 2026-09-09 · `issue:5068:opened` · Redis channels backend calls deprecated `PubSub.reset()` on shutdown (suppressed in litestar's own filterwarnings)
- seq 2560 · 2026-09-11 · `commit:4cf3dafab7c1` · fix(channels): use aclose instead of deprecated reset in Redis pubsub shutdown (#5071)
- seq 2561 · 2026-09-11 · `pr:5071:merged` · fix(channels): use aclose instead of deprecated reset in Redis pubsub shutdown
- seq 2731 · 2026-10-07 · `issue:5120:opened` · Bug: OpenTelemetry sets http.route to "{method} {raw path}" instead of the route template
- seq 2755 · 2026-10-13 · `commit:b957ba8c4d82` · feat(core)!: Remove implicit parameter definitions (#4799)
- seq 2756 · 2026-10-13 · `pr:4799:merged` · feat(core)!: Remove implicit parameter definitions
- seq 2773 · 2026-10-17 · `pr:5137:merged` · feat(core/v2): Add new markers, deprecate all implicitly declared parameters
- seq 2811 · 2026-10-25 · `issue:5147:opened` · Bug: `MutableScopeHeaders.__setitem__` fails when replacing 3+ duplicate headers (IndexError / drops wrong headers)
- seq 2823 · 2026-10-25 · `commit:5492f24aa951` · perf: change how the deprecated resolves per request (#5040)
- seq 2824 · 2026-10-25 · `pr:5040:merged` · perf: change how the deprecated resolves per request
- seq 2853 · 2026-10-26 · `commit:5571f97ec2d3` · refactor(middleware): migrate `CSRFMiddleware` to `ASGIMiddleware` (#4998)
- seq 2854 · 2026-10-26 · `pr:4998:merged` · refactor(middleware): migrate `CSRFMiddleware` to `ASGIMiddleware`
- seq 2979 · 2026-11-04 · `commit:ec412f1ac078` · chore!: remove `DTOField` support via pydantic `Field.extra` (#5163)
- seq 2980 · 2026-11-04 · `pr:5163:merged` · chore!: remove `DTOField` support via pydantic `Field.extra`
- seq 3012 · 2026-11-05 · `pr:5196:merged` · feat(core/v2): deprecate unmarked parameters named like a layer parameter
- seq 3020 · 2026-11-06 · `commit:c5c87eba3420` · feat: replace httpx by httpx2 (#4974)
- seq 3021 · 2026-11-06 · `pr:4974:merged` · feat: replace httpx by httpx2
- seq 3071 · 2026-11-10 · `commit:10eb4a74e3d4` · feat!: remove the pagination module (#5199)
- seq 3072 · 2026-11-10 · `pr:5199:merged` · feat!: remove the pagination module
