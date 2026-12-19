# Zero-cost deployment design

Budget: **$0**. No credit-based trial dependencies, paid API keys, GPU services, subscriptions, automatic paid overage settings or custom domains. Do not provision anything that can charge the user without explicit approval.

## Verified provider documentation (reviewed December 18, 2026)

- [NASA TAP](https://exoplanetarchive.ipac.caltech.edu/docs/TAP/usingTAP.html) supports public HTTP queries with CSV and JSON results. Use bounded periodic queries, not a query per visitor. No paid AI/data endpoint is needed.
- [GitHub Actions billing](https://docs.github.com/en/actions/concepts/billing-and-usage) states standard hosted runners for public repositories are free; keep jobs bounded and avoid larger runners, unnecessary artifact storage or paid usage. Recheck if visibility changes.
- [Supabase Free billing](https://supabase.com/docs/guides/platform/billing-on-supabase) documents two active free projects across owned/administered organizations. [Free project pausing](https://supabase.com/docs/guides/platform/free-project-pausing) means low-activity projects can be paused. Do not rely on an unused third project or upgrade to stay online.
- [Vercel Hobby](https://vercel.com/docs/plans/hobby) is a free personal-project plan with finite quotas; features may become unavailable until limits reset. [FastAPI deployment](https://vercel.com/docs/frameworks/backend/fastapi) and [Python runtime limits](https://vercel.com/docs/functions/runtimes/python) support a candidate stateless backend, with a finite deployment bundle limit. The Python bundle must exclude training and static plotting dependencies if unnecessary.

Free plans can change, and documentation does not establish that an unbuilt Atlas V2 meets all limits. Recheck availability, account plan and actual quotas at the time of deployment. No hosting account was provisioned in Stage 1.

## Proposed operating model

1. Run ETL, PostgreSQL-backed transformations, statistical analysis, model fitting and evaluation on a local CPU or bounded standard public-repo Actions runner. No request-time model fitting. Set job timeout/concurrency limits; schedule at most weekly initially.
2. Use a local Docker PostgreSQL database or an ephemeral CI PostgreSQL service. If a confirmed free Supabase slot is available, use it as an optional persistent database. The project must work without provisioning a hosted database.
3. Publish a coherent, compressed full-data snapshot plus metadata: source query, content hash, fetched timestamp, algorithm/configuration versions, models' results, quality reports and retained run history. Update the manifest only after validations pass. Avoid pushing large raw artifacts every run; only publish changed valid snapshots and bound historical storage.
4. Serve the same complete catalog and analysis output via a lightweight FastAPI deployment on a verified free plan; use a bundled read-only snapshot instead of a live database round trip. Next.js on Vercel Hobby can fetch cached outputs and run deterministic lightweight filtering and configurable similarity calculations in the browser from the same full snapshot.
5. If the API is unavailable, read the last published snapshot. This is normal full-functionality delivery, not a reduced demo. Maintain parity with tests for API vs snapshot inputs/results, including ranking weights, cluster results, data-quality records and exports. Display last successful refresh and stale status. If hosting limits are exhausted, availability cannot be guaranteed; never pay to conceal the outage.
6. Only allow read operations publicly. Keep ingestion credentials server-side if used, no unauthenticated training endpoints or user-generated expensive jobs. Bound payloads, request timeouts, query limits and caching; avoid needless background requests.

The public dataset is small enough to evaluate this architecture without requiring inference services. Algorithm complexity, memory/bundle sizes, runtime costs and access limits still need measurement. The final deploy gate requires a verified **$0** billable configuration and completed feature parity checks.

## Stage gates

- Stage 2: confirm schema/migrations work with local PostgreSQL and no hosted dependency.
- Stage 3: test full and repeated ingestion plus outage recovery; define portable artifact format.
- Stage 5: measure CPU training time, memory, output sizes and model evaluation.
- Stage 6: smoke deploy the bounded read API only if a free plan is available, test read-only snapshot parity and check bundle size.
- Stage 10: verify both hosting projects remain on free plans, no overage or paid add-ons are enabled, monitor quotas, and test cold starts/stale snapshot fallback. Preserve V1 until the full V2 application passes.

There is no guarantee of unlimited free uptime or usage. Feature parity is a product requirement; zero-cost is a non-negotiable infrastructure constraint.

## Stage 10 outcome

The complete static application is built and tested. Local full refresh took 14.3 seconds, the CPU model batch approximately one second, the portable serving bundle under 0.9 MB, and total static export approximately 1.79 MB. No request-time ML, inference, external service, database account, function or paid API is required. Forced API outage passed the full-data E2E check. Vercel Hobby account and deployment are not verified; do not activate billing. See [DEPLOYMENT.md](DEPLOYMENT.md).
