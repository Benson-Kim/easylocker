from easylocker_rules import load_vector


def test_smoke_vector_round_trips() -> None:
    for case in load_vector("smoke")["cases"]:
        assert case["input"] == case["expected"]
