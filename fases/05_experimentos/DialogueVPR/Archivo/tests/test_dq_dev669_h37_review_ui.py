import hashlib,json
from pathlib import Path
import pytest
from importlib import import_module

validate_dq_dev669_h37_review = import_module("fases.05_experimentos.DialogueVPR.scripts.validate_dq_dev669_h37_review")
validate = validate_dq_dev669_h37_review.validate
# Los ejemplos del contrato solo necesitan una huella estable y distinta del caso inválido.
PACKAGE_SHA = hashlib.sha256(b"fixture-dq-dev669").hexdigest()


@pytest.fixture(scope="module")
def blind_package():
    import os

    root = Path(os.environ.get("TFG_DQ_DEV668_BLIND", "/tmp/opencode/dq-dev668-h37-review-v1/blind"))
    if not root.exists() and "TFG_DQ_DEV668_BLIND" not in os.environ:
        pytest.skip("El contraste de imágenes requiere el expediente histórico DQ-DEV 6.68")
    return root


def difference(complete=True):
 row={'difference_id':'D01','evidence_A_es':'Arco permanente visible' if complete else None,'evidence_B_es':'Escalera permanente visible' if complete else None,'same_referent_es':'Acceso peatonal inmediato' if complete else None,'incompatibility_es':'Son configuraciones distintas del mismo acceso' if complete else None,'permanent_A':'yes' if complete else None,'permanent_B':'yes' if complete else None,'observable_A':'yes' if complete else None,'observable_B':'yes' if complete else None,'perspective_safe':'safe' if complete else None,'may_coexist':'no' if complete else None,'uncertainty':'low' if complete else None,'potentially_discriminative':'yes' if complete else None,'notes_es':None};return row
def document(status='draft',decision=None,differences=None,notes=None):return {'schema_version':'1.0','contract_version':'dq-dev669-h37-human-review-export-v1','form_version':'dq-dev669-blind-two-view-form-v1','package_sha256':PACKAGE_SHA,'status':status,'reviewer':'reviewer' if status=='reviewed' else None,'reviewed_at_utc':'2026-11-19T00:00:00Z' if status=='reviewed' else None,'technical_adequacy':{'VIEW-A':'adequate','VIEW-B':'adequate'},'candidate_differences':differences if differences is not None else [],'overall_decision':decision,'notes_es':notes,'automatic_approval':False}
def test_html_is_ready_local_and_contains_dynamic_export_controls(blind_package):
 text=(blind_package/'review.html').read_text();assert 'data-ready' in text and 'Añadir otra diferencia' in text and 'Exportar revisión JSON' in text and 'VIEW-A.jpg' in text and 'VIEW-B.jpg' in text
def test_html_and_blind_package_contain_no_private_values(blind_package):
 payload=((blind_package/'review.html').read_text()+ (blind_package/'package.json').read_text()).casefold();private=json.loads((blind_package.parent/'private-lineage.json').read_text())
 for row in private['mappings'].values(blind_package):assert row['candidate_id'].casefold() not in payload and row['image_id'] not in payload
 assert all(x not in payload for x in ('cosine_similarity','ground_truth','persona caminando','oxo museo'))
def test_images_match_blind_package(blind_package):
 package=json.loads((blind_package/'package.json').read_text())
 for row in package['views']:assert hashlib.sha256((blind_package/row['logical_path']).read_bytes()).hexdigest()==row['sha256']
def test_partial_form_exports_as_valid_draft():assert validate(document(differences=[difference(False)]),PACKAGE_SHA)['status']=='VALID_DRAFT'
def test_decision_a_requires_complete_positive_exclusive_difference():
 assert validate(document('reviewed','A_CLEAR_PERMANENT_DIFFERENCE',[difference(True)]),PACKAGE_SHA)['decision']=='A_CLEAR_PERMANENT_DIFFERENCE'
 with pytest.raises(ValueError):validate(document('reviewed','A_CLEAR_PERMANENT_DIFFERENCE',[difference(False)]),PACKAGE_SHA)
@pytest.mark.parametrize('decision',["B_NO_SUFFICIENT_DIFFERENCE","C_INSUFFICIENT_TO_DECIDE"])
def test_decisions_b_and_c_do_not_force_difference(decision):assert validate(document('reviewed',decision,[],notes='No hay evidencia suficiente.'),PACKAGE_SHA)['decision']==decision
def test_wrong_package_or_automatic_approval_is_rejected():
 bad=document();bad['package_sha256']='0'*64
 with pytest.raises(ValueError):validate(bad,PACKAGE_SHA)
 bad=document();bad['automatic_approval']=True
 with pytest.raises(ValueError):validate(bad,PACKAGE_SHA)
