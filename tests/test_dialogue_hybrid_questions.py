import unittest
from src.tfg_phase0.dialogue_hybrid_questions import select_hybrid_question
from src.tfg_phase0.interactive_dialogue import CandidateFeature,DialoguePolicyConfig,SpatialHypothesis
def hypothesis(index,*features):return SpatialHypothesis(f'h{index}',(f'c{index}',),index,0,0,tuple(CandidateFeature(x,f'label {x}',(f'n/{index}/{x}',),False) for x in features))
class HybridQuestionTests(unittest.TestCase):
 def setUp(self):self.policy=DialoguePolicyConfig(reserve_size=20,cluster_radius_m=75,minimum_hypotheses=2,minimum_supported_hypotheses=1,maximum_supported_fraction=.75)
 def test_filters_used_winner_and_selects_next(self):
  rows=(hypothesis(1,'monument','church'),hypothesis(2),hypothesis(3,'church'));result=select_hybrid_question('una calle',rows,self.policy,used_intent_keys=['closed_presence:monument']);self.assertEqual(result['selected_intent_key'],'closed_presence:church');self.assertEqual(next(x for x in result['options'] if x['intent_key']=='closed_presence:monument')['discard_reason'],'already_used')
 def test_open_spatial_requires_human_mentions_and_grounding(self):
  rows=(hypothesis(1,'church','square'),hypothesis(2,'church'),hypothesis(3,'square'));result=select_hybrid_question('veo una iglesia y una plaza',rows,self.policy);self.assertTrue(any(x['question_type']=='open_spatial' and x['status']=='eligible' for x in result['options']))
 def test_no_direction_derived_from_hypothesis_position(self):
  rows=(hypothesis(1,'church'),hypothesis(2));result=select_hybrid_question('una calle',rows,self.policy);self.assertNotIn('derecha',result['selected_intent'].deterministic_question)
 def test_orientation_clarification_is_grounded_but_not_selected_without_heading(self):
  result=select_hybrid_question('una iglesia a mi derecha', (hypothesis(1,'church'),hypothesis(2)),self.policy);option=next(x for x in result['options'] if x['question_type']=='clarification');self.assertEqual(option['human_span'],'a mi derecha');self.assertEqual(option['discard_reason'],'not_answerable_from_image_without_heading_metadata')
 def test_intersection_requires_geometry_not_street_coassociation(self):
  result=select_hybrid_question('una calle',(hypothesis(1,'intersection'),hypothesis(2)),self.policy);option=next(x for x in result['options'] if x['feature']=='intersection');self.assertEqual(option['discard_reason'],'unsupported_f3_semantics')
 def test_unknown_blocks_feature(self):
  result=select_hybrid_question('una calle',(hypothesis(1,'church'),hypothesis(2)),self.policy,blocked_features=['church']);self.assertNotEqual(result['selected_intent_key'],'closed_presence:church')
 def test_selection_audit_deterministic(self):
  rows=(hypothesis(1,'church'),hypothesis(2,'square'),hypothesis(3));a=select_hybrid_question('una calle',rows,self.policy);b=select_hybrid_question('una calle',tuple(reversed(rows)),self.policy);self.assertEqual(a['selected_intent_key'],b['selected_intent_key']);self.assertEqual(a['options'],b['options'])
if __name__=='__main__':unittest.main()
