import pytest
from research.dialoguevpr_holistic_perception_v1 import HolisticPerceptionError,compare,prompt,schema,validate
def p(alias,value,status='OBSERVED',coverage='LOCAL_SPACE_SUFFICIENT'):
 return validate({'observations':[{'value':value,'status':status,'permanent':True,'perspective_dependency':'NONE','confidence':'HIGH','scope':'observer_space','coverage':coverage,'visual_basis_es':'Configuración estructural visible en el tramo inmediato'}],'limitations_es':[]},alias)
def test_ontology_schema_and_prompt_are_positive_and_scoped():assert schema()['properties']['observations']['maxItems']==2 and 'observer_space' in prompt('I1') and 'no infieras ramas ausentes' in prompt('I1')
def test_conservative_incompatibility_matrix():
 assert len(compare(left=p('I1','covered_pedestrian_passage'),right=p('I2','open_air_pedestrian_corridor'))['admitted'])==1
 assert len(compare(left=p('I1','multi_arm_intersection'),right=p('I2','linear_street_corridor'))['admitted'])==1
 assert compare(left=p('I1','enclosed_street_canyon'),right=p('I2','pedestrian_space_opening_into_square'))['admitted']==[]
def test_partial_uncertain_and_missing_are_neutral():
 assert compare(left=p('I1','covered_pedestrian_passage',coverage='PARTIAL'),right=p('I2','open_air_pedestrian_corridor'))['admitted']==[]
 assert compare(left=p('I1','covered_pedestrian_passage',status='NOT_VERIFIABLE'),right=p('I2','open_air_pedestrian_corridor'))['admitted']==[]
def test_schema_rejects_unknown_or_missing_scope():
 with pytest.raises(HolisticPerceptionError):validate({'observations':[{'value':'unknown','status':'OBSERVED','permanent':True,'perspective_dependency':'NONE','confidence':'HIGH','scope':'observer_space','coverage':'LOCAL_SPACE_SUFFICIENT','visual_basis_es':'visible'}],'limitations_es':[]},'I1')
