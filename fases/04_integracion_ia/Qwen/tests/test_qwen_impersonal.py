"""La posibilidad de observar sin complemento no identifica el objeto."""
import pytest
from src.tfg_phase0.qwen_evidence_recovery import recover_evidence, evidence_prompt


@pytest.mark.parametrize("word,verb,participle", [("observar","observe","observed"), ("ver","see","seen")])
def test_impersonal_end_keeps_object_open(word, verb, participle):
    es = f"Hay varios bancos desde los que se puede {word}."
    en = f"There are several benches from which it can be {participle}."
    repair = recover_evidence(es,[en])
    fixed, = repair["units"]
    assert fixed == f"There are several benches from which one can {verb}."
    assert f"from which one can {verb}" in evidence_prompt("base",es)
    assert recover_evidence(es,[fixed]) is None
    detail, = repair["changes"]
    i,j = detail["source"]["span"]
    a,b = detail["span"]
    assert detail["reason"] == "unspecified_view"
    assert es[i:j] == detail["source"]["literal"] == f"desde los que se puede {word}"
    assert en[a:b] == detail["from"] and en[:a] + detail["to"] + en[b:] == fixed


@pytest.mark.parametrize("ending,translated", [
    ("observar el agua", "it can be observed"), ("observarla", "it can be observed"),
    ("ver", "it can be observed"), ("observar", "it can be seen"),
    ("observar", "water can be observed"), ("ver", "it can be seen from above"),
    ("observar", "it cannot be observed"), ("observar", "one can observe"),
])
def test_never_erase_a_complement_or_change_modality(ending,translated):
    assert not recover_evidence(f"Hay bancos desde los que se puede {ending}.",
                                [f"There are benches from which {translated}."])
