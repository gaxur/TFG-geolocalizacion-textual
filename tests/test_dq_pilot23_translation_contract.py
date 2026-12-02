import copy,hashlib,json
import pytest
from research.dq_pilot_translation_v1 import TranslationContractError,UnavailableSpanishTranslator,validate_translation
IDENTITY={"translator_id":"fixture-en-es","version":"1.0","artifact_manifest_sha256":"a"*64,"runtime":"cpu-fixture","local":True}
SOURCE="Is the entrance arched?";TRANSLATED="¿La entrada tiene forma de arco?"
def valid():return {"schema_version":"1.0","contract_version":"dq-pilot-translation-result-v1","status":"translated_pending_human_review","round_index":0,"source_language":"en","target_language":"es","source_question":SOURCE,"source_question_sha256":hashlib.sha256(SOURCE.encode()).hexdigest(),"translated_question":TRANSLATED,"translated_question_sha256":hashlib.sha256(TRANSLATED.encode()).hexdigest(),"translator":IDENTITY,"semantic_repair_performed":False,"automatic_retries":0,"fallback_used":False,"network_used":False,"validation":{"structural":"passed","semantic":"pending_human_review","source_question_preserved":True,"human_review_required":True}}
def test_valid_contract_pending_human_review():assert validate_translation(valid(),round_index=0,source_question=SOURCE,translator_identity=IDENTITY)["translated_question"]==TRANSLATED
@pytest.mark.parametrize("change",[
 lambda d:d.__setitem__("source_question","Other?"),lambda d:d.__setitem__("source_question_sha256","0"*64),lambda d:d.__setitem__("translated_question",SOURCE),lambda d:d.__setitem__("translated_question","La entrada tiene forma de arco."),lambda d:d.__setitem__("translated_question","Is the entrance arched?"),lambda d:d.__setitem__("semantic_repair_performed",True),lambda d:d.__setitem__("fallback_used",True),lambda d:d.__setitem__("network_used",True),lambda d:d.__setitem__("automatic_retries",1),lambda d:d.__setitem__("translator",{**IDENTITY,"local":False}),lambda d:d.__setitem__("validation",{**d["validation"],"semantic":"passed"})])
def test_invalid_translation_fails_closed(change):
 document=copy.deepcopy(valid());change(document)
 if document.get("translated_question")!=TRANSLATED:document["translated_question_sha256"]=hashlib.sha256(document.get("translated_question","").encode()).hexdigest()
 with pytest.raises(TranslationContractError):validate_translation(document,round_index=0,source_question=SOURCE,translator_identity=IDENTITY)
def test_unavailable_translator_never_falls_back():
 translator=UnavailableSpanishTranslator();assert translator.identity["status"]=="TRANSLATION_UNAVAILABLE" and translator.identity["local"] is False
 with pytest.raises(TranslationContractError,match="TRANSLATION_UNAVAILABLE"):translator.translate(round_index=0,question=SOURCE)
