# Default Stacks and Decision Matrices

Defaults apply only when ranks 0 to 3 of the hierarchy (01) are silent. Do not pin tool versions in prose: toolchains are pinned in `mise.toml` or the project's lockfile and verified by scheduled CI.

## 1. Default stacks by archetype

| Archetype | Default stack | Escalate when |
| :-- | :-- | :-- |
| Web app/API (TypeScript) | `pnpm`, Biome, Vitest, Playwright, zod, PostgreSQL with Prisma or Drizzle, Renovate | Type-aware lint rules Biome lacks: add ESLint. Queue depth or fan-out: pg-boss, BullMQ or Temporal. |
| Web app/API (Python) | `uv`, Ruff, `mypy --strict`, `import-linter`, `bandit`, pytest + Hypothesis, FastAPI, PostgreSQL with SQLAlchemy + Alembic | Heavy synchronous work: worker queue. Batteries-included admin: Django. |
| Web app/API (JVM) | Gradle/Maven wrapper, current LTS Java, Spring Boot, Spring Security, Flyway, Testcontainers, JUnit, ArchUnit | Multi-team identity federation: Keycloak. |
| Web service (Go) | `golangci-lint`, `go test -race`, `govulncheck`, chi or stdlib `net/http`, sqlc, GoReleaser | Cross-platform signing: GoReleaser or cosign pipeline. |
| Web service (Rust) | `clippy`, `cargo nextest`, `cargo-deny`, axum, sqlx | Supply-chain policy at scale: `cargo-vet`. |
| CLI/daemon | Go: golangci-lint, `go test -race`, govulncheck, GoReleaser. Rust: clippy, nextest, cargo-deny | Packaging and signing: GoReleaser or cargo-dist. |
| Library/SDK | Language-native build and test, Conventional Commits, release-please or changesets, generated API docs | Multiple packages: changesets or release-please manifests. |
| Data and ML | `uv`, Ruff, mypy, DVC, MLflow, dbt, Dagster or Airflow, Great Expectations, sqlfluff, pytest | Serving at scale: vLLM or KServe. Streaming: Kafka + Flink. |
| Embedded | Vendor SDK, Zephyr or ESP-IDF, CMake/PlatformIO, Unity + CMock + Ceedling, Renode, cppcheck, clang-format | Field updates: MCUboot. Connectivity: MQTT. |
| Infrastructure | OpenTofu, tflint, Checkov, SHA-pinned Trivy config scans, OPA or Kyverno, Argo CD or Flux | Developer portal: Backstage. |
| Mobile | React Native with Expo, or Flutter; Maestro for UI flows; Fastlane for releases | Native-only features: Kotlin or Swift toolchains. |
| Smart contracts | Foundry or Hardhat, OpenZeppelin Contracts, pinned Solidity compiler, Slither, independent audit | Formal verification: specialist tooling and review. |
| LLM app / agent | Provider SDK behind a thin interface, `promptfoo` or `deepeval` evals in CI, token and cost budgets, tracing (Langfuse or Phoenix), least-privilege tools, PI canaries (06) | Gateway and multi-model routing: LiteLLM after the incident-watchlist check (07). |
| Monorepo | `pnpm` workspaces + Turborepo or Nx, changesets, affected-only CI, per-package gate profile (08) | Very large repos: remote cache, Bazel. |
| Docs site | Starlight or Docusaurus, markdownlint-cli2, Vale, lychee, typos | Versioned multi-product docs: Docusaurus versioning. |

## 2. Architectural decision guidelines

| Concern | Default | Choose otherwise when |
| :-- | :-- | :-- |
| TS ORM | Drizzle (SQL-like, light cold starts) | Prisma for schema-first modeling and generated clients |
| Client state | TanStack Query for server state; Zustand for minimal global state | Jotai for atomic fine-grained state |
| Queues | `pg-boss` when PostgreSQL already runs (no early Redis) | BullMQ for high-throughput Redis jobs; Temporal for durable long-running workflows |
| Cache | Valkey (BSD-3-Clause) | Managed Redis if the platform mandates it; check its current license |
| Search | PostgreSQL FTS + `pgvector` | Meilisearch for typo-tolerant UI search; OpenSearch for large distributed analytics |
| Auth | `better-auth` for TypeScript apps | Keycloak for enterprise SSO and federation |
| Lint/format | Biome (TS/JS), Ruff (Python) | ESLint plugins or mypy strictness when type-aware rules matter |
| Browser tests | Playwright (E2E, traces, `toHaveScreenshot`) | Component tests in Vitest browser mode for isolated UI |
| Secrets | gitleaks in pre-commit and CI | trufflehog for verified-live-key audits |
| Vulnerabilities | OSV-Scanner for lockfiles; Trivy (SHA-pinned) for images and IaC | Grype against a Syft SBOM in release pipelines |
| IaC | OpenTofu (MPL-2.0) | Pulumi when general-purpose languages are required |

## 3. Reuse before building

Apply the reuse ladder (01 §2) before choosing any library: existing code, standard library, platform feature, installed dependency, one line. A new dependency also passes the adoption gate (06).

## 4. Developer tooling matrix

The full catalog with repositories, purposes, "use when", license seeds and the incident watchlist is generated in [07](07_developer_tools_and_ecosystem_catalog.md). Highlights:

| Need | Tool | Alternative |
| :-- | :-- | :-- |
| Local K8s | `kind`, `k3d` | Minikube; cloud dev clusters for GPU |
| K8s inspection | `k9s` (read-only context first) | `kubectl` for scripts; Lens for GUI |
| Image layers | `dive` | `trivy image` for vulnerabilities |
| API client | `bruno`, `httpie` | `mitmproxy` for live traffic |
| gRPC/proto | `buf` + `grpcurl` | raw `protoc` |
| Micro-benchmarks | `hyperfine` | language-native criterion suites |
| Load tests | `k6` | `locust`, `artillery` |
| CPU profiling | `py-spy`, `clinicjs` | `perf`, eBPF/parca |
| Structural search/refactor | `ast-grep` | `semgrep` for security rules; `comby` for text |
| Dead code | `knip` (TS/JS), `vulture` (Python) | linters for file-local unused names |
| MCP diagnostics | `mcp-inspector` | raw JSON-RPC |
