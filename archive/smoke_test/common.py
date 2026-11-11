"""Shared helpers for the feasibility smoke tests (GSM8K prompt + answer checking)."""
import re

SYSTEM_PROMPT = (
    "Solve the math problem step by step. "
    "End your response with the final answer on its own line as: #### <number>"
)

_NUM = r"-?\d[\d,]*\.?\d*"


def gold_answer(gsm8k_answer: str) -> str:
    return normalize(gsm8k_answer.split("####")[-1])


def extract_answer(completion: str) -> str | None:
    """Prefer the '#### x' marker; fall back to the last number in the text."""
    m = re.findall(r"####\s*(" + _NUM + ")", completion)
    if not m:
        m = re.findall(_NUM, completion)
    return normalize(m[-1]) if m else None


def normalize(s: str) -> str:
    s = s.strip().replace(",", "").replace("$", "")
    try:
        f = float(s)
        return str(int(f)) if f == int(f) else str(f)
    except ValueError:
        return s


def is_correct(completion: str, gold: str) -> bool:
    return extract_answer(completion) == gold


def pass_at_k(n: int, c: int, k: int) -> float:
    """Unbiased pass@k estimator (Chen et al. 2021)."""
    if n - c < k:
        return 1.0
    prod = 1.0
    for i in range(n - c + 1, n + 1):
        prod *= 1.0 - k / i
    return 1.0 - prod
