# Feasibility smoke test (2026-10-13)

Goal: check that the two pipelines behind the project idea ("does RLVR expand a model's reasoning
boundary, or only sharpen sampling?") run end to end, before writing the proposal.

Machine: Apple M2 Pro, 32 GB, no CUDA. Model: `Qwen/Qwen2.5-0.5B-Instruct`. Data: GSM8K.

## 1. pass@k evaluation — works

`.venv/bin/python smoke_test/passk_eval.py --problems 20 --n 8 --max-new-tokens 512`

| pass@1 | pass@2 | pass@4 | pass@8 |
|---|---|---|---|
| 0.22 | 0.34 | 0.49 | 0.65 |

20 test problems x 8 samples, 162 s, ~320 tok/s (HF `generate` on MPS). The large pass@1 / pass@8
gap is the headroom RL is supposed to exploit. Full output: `passk_results.json`.

## 2. GRPO + LoRA training loop — works (on CPU)

`.venv/bin/python smoke_test/grpo_smoke.py --cpu --steps 4 --max-completion-length 512`

Step 4: reward mean 0.75 (std 0.46), loss -0.22, grad_norm 0.36: a non-zero, finite learning
signal reaches the LoRA weights. ~60-90 s per step (2 prompts x 4 generations) on CPU.

## Problems found

- **TRL 1.15 needs Triton** for its fused log-prob kernel (Linux + CUDA only). `mac_shim.py`
  swaps in a plain-PyTorch equivalent; not needed on a Linux GPU.
- **MPS gives NaN / exploding gradients** in GRPO training (grad_norm ~2e7 with zero loss, then
  NaN at step 2). The same code on CPU is numerically fine. MPS is OK for inference (part 1).
- With `max_completion_length` <= 256, ~88% of completions are truncated, so every reward is 0
  and there is no learning signal. Use >= 512.

## Takeaway

Both pipelines are sound. A Mac is enough to develop and debug, not to train: real runs (1.5B
model, hundreds of GRPO steps, pass@k with k up to 256) need a CUDA GPU with vLLM for generation.
