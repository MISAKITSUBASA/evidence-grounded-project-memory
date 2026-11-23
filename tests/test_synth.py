from collections import Counter

from fakes import fake_client
from pmem.memory.pipeline import ReconciledMemory
from pmem.synth.generate import CASES, generate, gold_final_state, load, write
from pmem.synth.score import score


def test_generator_is_deterministic(tmp_path):
    a = generate(3, seed=7)
    b = generate(3, seed=7)
    assert [[se.to_json() for se in v] for v in a.values()] == [[se.to_json() for se in v] for v in b.values()]
    write(a, tmp_path)
    assert [se.to_json() for se in load(tmp_path / "proj1.jsonl")] == [se.to_json() for se in a["proj1"]]


def test_projects_have_sizes_cases_and_ordered_time():
    ps = generate(6, seed=0)
    for name, evs in ps.items():
        assert 60 <= len(evs) <= 140, (name, len(evs))
        ts = [se.event.ts for se in evs]
        assert ts == sorted(ts) and len(set(ts)) == len(ts)
        assert [se.event.seq for se in evs] == list(range(len(evs)))
        cases = Counter(g.case for se in evs for g in se.gold)
        assert set(CASES) <= set(cases), (name, cases)
        # closed PRs and objections never supersede; reverts restore the previous value
        for se in evs:
            for g in se.gold:
                if g.case in ("closed_pr", "objection", "inversion", "alias", "lookalike"):
                    assert not g.should_supersede


def test_revert_restores_value():
    evs = generate(6, seed=0)["proj1"]
    sup = [(se.event.title, g) for se in evs for g in se.gold if g.should_supersede and g.case == "revert"]
    assert len(sup) % 2 == 0 and sup
    assert sup[1][0].startswith("Revert")
    final = gold_final_state(evs)
    ent = sup[0][1].entity
    assert final[ent] == sup[1][1].value != sup[0][1].value


def test_score_with_fake_pipeline():
    evs = generate(1, seed=3)["proj1"]
    m = ReconciledMemory(fake_client())
    for se in evs:
        m.ingest(se.event)  # fake extractor finds no 'FACT' lines -> no claims
    s = score(evs, m.store.audit_rows(), [])
    assert s["supersede_decisions"] == 0 and s["missed_supersede_rate"] == 1.0 and s["final_state_accuracy"] == 0.0
