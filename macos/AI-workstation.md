# AI development workstation

The goal is to make agent work repeatable, observable, and bounded, while keeping a native local model lab available. The only new AI-workstation package selected for initial installation is Worktrunk, included in the core manifest. Everything else below is deferred reference material, not an install list. No additional agent hooks, daemon, GitHub integration, model inference or remote access are enabled by the manifests. The optional [local agent board](agents/msgboard/README.md) is a separately installed user service. Set up each integration separately only if needed.

## Parallel development

- T3 Code, Codex, Claude Code and the Antigravity CLI remain the primary interfaces. Worktrunk (`wt`) is an optional way to inspect and manage independent Git worktrees. Start with its read-only listing and a disposable test repo; choose one tool to own creation/removal for each workflow. Don't turn on its automatic agent permission hooks or copy ignored secrets into worktrees. Check for committed and unpublished data before removing one.
- Keep short, version-controlled repository instructions (AGENTS.md and any provider-specific pointers); explicit allowed data, setup commands, acceptance tests, external side-effect gates, and what not to do. Store portable skills in a reviewed repository without secrets. Machine-specific approvals and credentials stay local.
- Use a Justfile or existing equivalent for predictable setup/test/lint/benchmark commands and separate ports and databases for concurrent tasks. Avoid adding a second task runner to projects that already have one. git-delta improves human review of diffs. Gitleaks from core supports local secret scanning.
- If adding roborev later, configure reviews only per repository, with an approved inference route and budget. Review hook commands before enabling them. Do not permit an automatic merge or deployment merely because an AI review passes. CodexBar can display selected provider limits; prefer CLI/local sources over browser-cookie import or unnecessary access.
- Use MCP Inspector for a test server with synthetic inputs, and Playwright on a per-project lockfile when browser-based verification matters. Pin tool versions used in evals. Do not grant public network exposure to an inspection server.

## Native local-model lab

Use MLX/MLX-LM first for Apple Silicon inference and experimentation. Create a separate uv-managed project (normal CPython), add a pinned MLX-LM dependency and lock it. Check the actual compatible package versions before installing. A small public or synthetic smoke test should precede larger model downloads.

When local model work begins, install Hugging Face CLI (`hf`) to inspect models and their cache. Capture model ID, exact revision, quantization, runtime version, prompt/task version, input/output tokens, wall time, throughput, memory pressure and quality; record whether the workload stayed entirely local. Model size alone does not determine realistic performance. For a 64 GB unified-memory machine, start with an 8–14B quantized model, then compare a 24–32B quantized model once the small run is understood. These are planning ranges, not guaranteed fit or speed.

Optional: choose Ollama for a convenient local API (disable cloud features if local-only is intended), or llama.cpp for GGUF/backend comparisons. Install whichever has an actual use case; do not bring over stale caches or install multiple equivalent servers by default. On macOS keep inference native rather than in a Docker Desktop container, which does not expose Apple GPU acceleration to the Linux guest. Use Docker for disposable CPU/service test environments, not as the native inference backend.

Keep inference and debugging endpoints bound to loopback. MLX-LM's server is intended for local development, not a hardened public service. Do not expose a port or install an unattended service without a specific need and separately reviewed access control.

## Observability and storage

- Reserve a deliberate model/cache budget (on a 1 TB internal disk, start with at most 100–150 GB of downloaded weights and retain ample free space for swap and builds). Inspect actual usage periodically. Move re-downloadable model caches to an external SSD only if needed; keep authoritative source and irreplaceable results backed up separately.
- Record evaluation run manifests and test artifacts locally. Use existing project evaluation harnesses and OpenTelemetry tracing where relevant; collect model, latency, token usage, exit/error state and tool timing. Do not collect payloads or send traces to a hosted collector by default. Avoid building another logging platform before confirming what the existing stack lacks.
- Local execution is not the same as a local inference route. A locally running agent can still send source, prompts, tool results or artifacts to a remote model. Allow only the data and providers explicitly approved for the repository. Treat prompts, model downloads and third-party hooks/config as untrusted inputs. Prefer scoped workspace permissions with explicit approval for elevated commands, external data, or destructive operations.
- For remote work, use a deliberate authenticated private connection; keep FileVault enabled. Test access off the home network without exposing model or agent service ports. No always-on remote service is configured here.

## Preserve active agent history before retiring another machine

T3 Code history is not just a cache. If there are threads or handoffs worth preserving, stop the old T3 server when it is safe to do so, then make an encrypted recovery copy of the actual userdata directory (by default ~/.t3/userdata, or the configured base directory's userdata). See the [official recovery note](https://github.com/pingdotgg/t3code/blob/main/docs/user/thread-migration.md#keeping-a-recovery-copy). This is a recovery archive, not a guarantee of seamless live-session migration. Preserve short handoff notes and actual linked worktrees separately: a Git clone or bundle alone does not capture uncommitted/index/ignored files. Keep new provider sign-ins fresh and do not commit the recovery copy or credentials. Verify a representative archived transcript read-only and restore a working file before surrendering the old machine.

## Acceptance test

1. Verify versions, architecture and available space.
2. Create one disposable worktree; confirm the two primary coding agents target separate paths and won't alter the main checkout.
3. Run a test and review a diff; confirm no automatic model call, push, merge or deployment occurs without the intended setup and permission.
4. Run a small public-model inference test on the native GPU with synthetic prompts; record quality, latency, and peak memory. Add a second backend only if the comparison is useful.
5. Verify the existing project test/evaluation and local cache backup boundaries before migrating any real data.

References: [Worktrunk](https://worktrunk.dev/), [roborev](https://www.roborev.io/docs/), [CodexBar](https://formulae.brew.sh/cask/codexbar), [MCP Inspector](https://github.com/modelcontextprotocol/inspector), [MLX-LM](https://github.com/ml-explore/mlx-lm), [Ollama local FAQ](https://docs.ollama.com/faq), [Hugging Face cache](https://huggingface.co/docs/huggingface_hub/en/guides/manage-cache), [OpenTelemetry GenAI conventions](https://opentelemetry.io/docs/specs/semconv/gen-ai/).
