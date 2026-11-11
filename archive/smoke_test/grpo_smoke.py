"""Smoke test 2: a few GRPO + LoRA steps on GSM8K to check the training loop runs end to end."""
import argparse
import time

from datasets import load_dataset
from peft import LoraConfig
from transformers import TrainerCallback
import mac_shim  # noqa: F401  (no-op on Linux)
from trl import GRPOConfig, GRPOTrainer

from common import SYSTEM_PROMPT, gold_answer, is_correct

p = argparse.ArgumentParser()
p.add_argument("--model", default="Qwen/Qwen2.5-0.5B-Instruct")
p.add_argument("--steps", type=int, default=15)
p.add_argument("--num-generations", type=int, default=4)
p.add_argument("--max-completion-length", type=int, default=256)
p.add_argument("--cpu", action="store_true", help="debug: bypass the MPS backend")
args = p.parse_args()

ds = load_dataset("openai/gsm8k", "main", split="train").shuffle(seed=0).select(range(200))
ds = ds.map(lambda ex: {
    "prompt": [{"role": "system", "content": SYSTEM_PROMPT}, {"role": "user", "content": ex["question"]}],
    "gold": gold_answer(ex["answer"]),
})


def correctness_reward(completions, gold, **_):
    """Verifiable reward: 1 if the extracted final answer matches GSM8K's, else 0."""
    return [1.0 if is_correct(c[0]["content"], g) else 0.0 for c, g in zip(completions, gold)]


class StepTimer(TrainerCallback):
    def on_step_begin(self, *_, **__):
        self.t = time.time()

    def on_step_end(self, a, state, *_, **__):
        print(f"step {state.global_step} took {time.time() - self.t:.1f}s", flush=True)


cfg = GRPOConfig(
    output_dir="smoke_test/grpo_out",
    max_steps=args.steps,
    per_device_train_batch_size=args.num_generations * 2,  # 2 prompts per step
    num_generations=args.num_generations,
    max_completion_length=args.max_completion_length,
    learning_rate=1e-5,
    logging_steps=1,
    save_strategy="no",
    report_to="none",
    bf16=False,
    use_cpu=args.cpu,
)
trainer = GRPOTrainer(
    model=args.model,
    reward_funcs=correctness_reward,
    args=cfg,
    train_dataset=ds,
    peft_config=LoraConfig(r=16, lora_alpha=32, target_modules="all-linear", task_type="CAUSAL_LM"),
    callbacks=[StepTimer()],
)
trainer.train()
