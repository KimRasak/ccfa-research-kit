# Research Workflow & Context Guardrails

1. **Read-Only Diagnosis First (先查因、禁擅改底层代码)**:
   - When investigating metric drops, benchmark regressions, or unexpected outputs, **NEVER** modify model, training, or core inference implementation files before confirming the root cause.
   - First inspect launch scripts, configuration files, environment variables, and effective runtime parameters in logs. Report concrete evidence to the user and agree on a fix before editing core implementation code.

2. **Checkpoint & Raw Artifact Protection (权重与原始评测结果防误删)**:
   - **NEVER** delete model checkpoints (`.pt`, `.pth`, `.ckpt`, `.safetensors`, `.bin`), raw evaluation outputs (`results/`), or dataset directories during cleanup, refactoring, or git operations without explicit user confirmation.

3. **Physical Module Boundaries & Sharded Memory (目录职责边界与记忆分片)**:
   - Place standalone diagnostic or hypothesis-testing scripts strictly inside `scripts/probes/` rather than modifying core model modules.
   - Keep task-scoped notes in individual files (`docs/tasks/<task>.md`) and cross-task invariants in `docs/shared.md`; avoid dumping unrelated context into a single monolithic memory document.
