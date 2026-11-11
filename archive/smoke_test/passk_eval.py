"""Smoke test 1: sample n completions per GSM8K problem and report pass@k."""
import argparse
import json
import time

import torch
from datasets import load_dataset
from transformers import AutoModelForCausalLM, AutoTokenizer

from common import SYSTEM_PROMPT, gold_answer, is_correct, pass_at_k

p = argparse.ArgumentParser()
p.add_argument("--model", default="Qwen/Qwen2.5-0.5B-Instruct")
p.add_argument("--problems", type=int, default=20)
p.add_argument("--n", type=int, default=8)
p.add_argument("--max-new-tokens", type=int, default=384)
p.add_argument("--out", default="smoke_test/passk_results.json")
args = p.parse_args()

device = "mps" if torch.backends.mps.is_available() else "cpu"
tok = AutoTokenizer.from_pretrained(args.model, padding_side="left")
model = AutoModelForCausalLM.from_pretrained(args.model, dtype=torch.bfloat16).to(device).eval()
ds = load_dataset("openai/gsm8k", "main", split="test").select(range(args.problems))

per_problem, t0, gen_tokens = [], time.time(), 0
for i, ex in enumerate(ds):
    msgs = [{"role": "system", "content": SYSTEM_PROMPT}, {"role": "user", "content": ex["question"]}]
    enc = tok.apply_chat_template(msgs, add_generation_prompt=True, return_tensors="pt", return_dict=True).to(device)
    with torch.no_grad():
        out = model.generate(**enc, do_sample=True, temperature=0.8, top_p=0.95,
                             max_new_tokens=args.max_new_tokens, num_return_sequences=args.n)
    comps = tok.batch_decode(out[:, enc["input_ids"].shape[1]:], skip_special_tokens=True)
    gen_tokens += int((out[:, enc["input_ids"].shape[1]:] != tok.pad_token_id).sum())
    gold = gold_answer(ex["answer"])
    c = sum(is_correct(x, gold) for x in comps)
    per_problem.append({"idx": i, "gold": gold, "correct": c, "sample": comps[0]})
    print(f"[{i+1}/{len(ds)}] {c}/{args.n} correct  ({time.time()-t0:.0f}s)", flush=True)

elapsed = time.time() - t0
ks = [k for k in (1, 2, 4, 8, 16, 32, 64) if k <= args.n]
summary = {f"pass@{k}": sum(pass_at_k(args.n, r["correct"], k) for r in per_problem) / len(per_problem) for k in ks}
summary.update(model=args.model, problems=len(ds), n=args.n, seconds=round(elapsed, 1),
               tokens_per_sec=round(gen_tokens / elapsed, 1))
print(json.dumps(summary, indent=2))
json.dump({"summary": summary, "per_problem": per_problem}, open(args.out, "w"), indent=2)
