# Evidence-Grounded Project Memory for Long-Horizon LLM Agents

**Miaomiao Zhang, Qian Tang**
CSCI-GA 3033-091 — Fall 2026

### 1. Motivation and Research Objectives

LLM coding agents increasingly work on the same project across many sessions, while requirements change, decisions are reversed, and code is merged or reverted. Common memory approaches handle this poorly: rolling summaries lose the fact that a decision was superseded, and retrieval-augmented generation (RAG) returns whichever text is most similar to the query, often an outdated decision [1, 2]. Recent work confirms that agent memory struggles with evolving state [3, 4]. The result is an agent that acts on stale requirements or attributes changes to the wrong person. Our target users are developers who rely on agents for multi-session work and need them to resume a project accurately and explain why they believe something.

**Research question.** Does evidence-grounded reconciliation, in which every memory update must be justified by repository evidence, reduce stale and unsupported memory on real software projects, and at what token cost?
- **H1:** It improves project-state accuracy over summaries, RAG, and append-only structured memory, most on questions whose answer changed over time.
- **H2:** Rule-gated reconciliation makes fewer incorrect overwrites than LLM-only reconciliation.
- **H3:** It approaches the accuracy of full history in context at a much lower token cost.

**Contribution.** Unlike memory systems that leave overwrite decisions to the model [1], we gate reconciliation and actor attribution on verifiable repository metadata (commits, diffs, PR state), and evaluate on real, noisy project histories where part of the ground truth can be derived from git.

### 2. Proposed Methodology

**Data model.** An append-only *execution history* of events (commits, PRs, issues, comments) with timestamp, source ID, actor, and content serves as the evidence base. A *structured memory* (SQLite) holds a few record types (decisions, requirements, implementation status), each with value, status (*proposed / active / superseded / flagged*), evidence IDs, confidence, and a validity interval.

**Reconciliation and conflict detection.** Each new event passes through four steps:
1. **Extraction:** an LLM extracts claims as schema-validated JSON (entity, attribute, value, evidence span).
2. **Candidate retrieval:** possible conflicts are found by exact entity key, then by embedding similarity (top-k) to catch rephrased references.
3. **Relation classification:** the LLM labels each claim-record pair *consistent / contradicts / supersedes / unrelated*; confidence is the agreement across 3 samples.
4. **Rule-based decision:** a record is superseded only if the new evidence is later, of equal or higher source authority (merged code > merged PR > maintainer comment > open issue), and above a confidence threshold τ. Otherwise the contradiction is flagged for review. Superseded records are closed with `valid_to`, never deleted, so the memory can explain what changed and why.

**Guardrails.** (i) Who added or removed what is read deterministically from git metadata; the LLM never assigns actors. (ii) Every claim must cite an event ID that a verifier checks (diff match for code, entailment check for text); unsupported claims are rejected. (iii) Malformed JSON is retried once, then rejected and logged. (iv) Changes in open PRs or issues stay *proposed* until merged.

**Configurations.** (0) no memory (measures prior knowledge of the repository); (1) full history in context (upper bound where it fits); (2) rolling summary; (3) RAG over raw history; (4) structured memory without reconciliation; (5) full system. **Ablations:** LLM-only vs. rule-gated reconciliation, removing evidence verification, and a sweep of τ.

**Course alignment.** RAG and retrieval (Class 5), tool-assisted agents and function calling (Class 6), LLM evaluation methodology (Class 4), and MCP (Class 11); the optional open-model extension uses vLLM serving (Class 9).

### 3. Experimental Design and Evaluation

**Real projects.** We replay the histories of 3 public GitHub repositories, selected for active issue/PR discussion, documented decision reversals, histories long enough that full context is costly, and recent or low-profile activity to limit pretraining exposure (checked by configuration 0). Data is fetched once and cached.

**Questions and ground truth.** At fixed checkpoints we ask English questions about workflows, current decisions, implementation status, and who changed what. Factual questions ("Who last modified the auth module?", "Is feature Y merged?") are labeled automatically from git. 50–80 decision questions ("Which database does the project currently plan to use?") are labeled manually, with a second annotator on a subset. Synthetic histories with injected contradictions give exact labels for conflict detection.

**Metrics.** Primary: project-state accuracy at checkpoints, scored by an LLM judge validated against human grading on a subset. Secondary: stale-answer rate, conflict-detection precision/recall, incorrect-overwrite rate, actor-attribution accuracy, evidence faithfulness, and tokens/latency per update and query. Results are averaged over 3 runs with confidence intervals; errors are grouped by cause (extraction miss, entity mismatch, wrong relation label, rule rejection).

**Demo.** The memory is exposed as an MCP server to a coding agent that resumes a real project in a new session, showing answers from current state, a stale decision superseded by new evidence, and the provenance behind each answer. A recorded backup will be prepared.

### 4. Scope, Resources, Timeline, and Risks

**Scope.** In: single-repository projects, English text, read-only public data. Out: private data, autonomous code writing, and formal user studies.
**Resources.** GitHub API; one small API model for all main experiments to bound cost (optionally Qwen2.5-7B on vLLM); Python, SQLite, an embedding model, and the MCP Python SDK. API spending is capped, and the pilot measures cost per event before scaling.
**Minimum deliverable:** a prototype evaluated on 3 repositories against all configurations, the MCP demo, reproducible scripts, and a report. **Extensions:** open-model comparison, more repositories, comparison with MemGPT/Letta.

- **Nov 6:** pilot on 1 repository (100 events, 20 questions) to measure labeling time, entity-matching accuracy, and cost.
- **Nov 17:** data pipeline, question set, configurations (0)–(4).
- **Nov 28:** reconciliation and guardrails; results on synthetic data.
- **Dec 8:** real-repository evaluation, ablations, error analysis.
- **Dec 15:** final report, repository, demo.

**Risks.** Slow labeling: cut to 2 repositories and rely more on automatic labels. Missed conflicts: narrow record types and add entity aliases. Unreliable relation labels: raise τ and flag more updates. Full context matches our accuracy: the cost trade-off is still a valid finding for H3.

**Revisions after TA feedback.** (1) Real GitHub repositories are now the primary benchmark, with English workflow questions. (2) Reconciliation is specified as a four-step pipeline with explicit rules, source authority, and a sample-agreement confidence threshold. (3) Attribution comes from git metadata, claims require verified evidence, invalid outputs are rejected, and unmerged changes stay *proposed*.

### References

[1] Packer et al. *MemGPT: Towards LLMs as Operating Systems*, 2024.
[2] Wu et al. *LongMemEval: Benchmarking Chat Assistants on Long-Term Interactive Memory*, 2025.
[3] Fan et al. *Can Agent Memory Systems Track Evolving State?*, 2026.
[4] Chen et al. *Beyond Semantic Organization: Memory as Execution State Management for Long-Horizon Agents*, 2026.
