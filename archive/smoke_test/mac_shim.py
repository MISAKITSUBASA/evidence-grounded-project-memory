"""Mac-only shim: TRL's fused LM-head log-prob kernel needs Triton (Linux + CUDA).

On macOS we swap in a plain-PyTorch equivalent so the GRPO loop can be smoke-tested locally.
It materializes the full logits, so it is slower and uses more memory; not needed on a Linux GPU box.
"""
import torch
import trl.trainer.utils as trl_utils


class _TorchLogProb:
    @staticmethod
    def apply(hidden, weight, bias, targets, temperature, chunk_size,
              final_logit_softcapping=None, logit_scale=1.0, outputs=("entropy",)):
        logits = torch.nn.functional.linear(hidden, weight, bias).float() * logit_scale
        if final_logit_softcapping is not None:
            logits = torch.tanh(logits / final_logit_softcapping) * final_logit_softcapping
        logits = logits / temperature
        logp_all = torch.log_softmax(logits, dim=-1)
        log_probs = logp_all.gather(-1, targets.unsqueeze(-1)).squeeze(-1)
        p = logp_all.exp()
        entropy = -(p * logp_all).sum(-1) if "entropy" in outputs else None
        log_sum_sq = torch.logsumexp(2 * logp_all, -1) if "log_sum_sq_probs" in outputs else None
        mean_logits = logits.mean(-1) if "mean_logits" in outputs else None
        is_top1 = (logits.argmax(-1) == targets) if "is_top1" in outputs else None
        return log_probs, entropy, log_sum_sq, mean_logits, is_top1


if trl_utils._ChunkedLogProbFunction is None:
    trl_utils._ChunkedLogProbFunction = _TorchLogProb
