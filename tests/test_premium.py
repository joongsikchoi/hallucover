import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import cli
import premium as P

CITE, SUMMARY = "판례·법령 검색 후 소장·준비서면에 직접 인용", "판례·판결문 요약 및 리서치"


def test_example_premium():
    t = P.task_weight([CITE, SUMMARY])
    assert t["final"] == 1.1
    assert P.initial_premium(248_300, 1.3, t["final"], 0.20, 0.10) == 383_500


def test_same_result_as_cli():
    for keys in (["1"], ["1", "5"], ["5", "8"], ["1", "2", "3", "8"]):
        names = [list(P.TASK_WEIGHT)[int(k) - 1] for k in keys]
        a = cli.calculate_premium(dict(base=346_800, job_w=1.2, task_keys=keys, ai_sur=0.1, skill_disc=0.15, under_inv=True))
        assert a["final"] == P.initial_premium(346_800, 1.2, P.task_weight(names)["final"], 0.1, 0.15, True)


def test_no_task():
    assert P.task_weight([]) is None


def test_claim_verdict():
    ok, part, none = [True] * 3, [True, False, True], [False] * 3
    assert P.claim_verdict(True, ok, "ai") == "전액 보상"
    assert P.claim_verdict(True, part, "ai") == "부분 보상"
    assert P.claim_verdict(True, ok, "human") == "면책"
    assert P.claim_verdict(True, none, "ai") == "면책"
    assert P.claim_verdict(False, ok, "ai") == "부분 보상 (상한)"
    assert P.claim_verdict(False, part, "ai") == "감액"


def test_renewal():
    assert P.renewal_premium(248_300, [0.15, 0.10, -0.05]) == (1.2, 298_000)
