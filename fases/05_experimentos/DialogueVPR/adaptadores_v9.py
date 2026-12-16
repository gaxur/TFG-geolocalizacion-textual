"""Adaptadores experimentales de comparación V9b y V9c, sin despacho operativo."""
from __future__ import annotations

import hashlib
from typing import Any, Callable, Mapping, Sequence

from research.dialoguevpr_visual_v9c import formulate_question, select_comparison
from src.tfg_phase0.question_policy import ACTIONS, QuestionPolicyDecision, canonical, normalize_visual_outcome_v2


class _VisualPolicy:
    def __init__(self, identity, context_builder):
        self._identity = dict(identity)
        self.context_builder = context_builder

    @property
    def identity(self):
        return dict(self._identity)


class VisualV9bQuestionPolicyAdapter(_VisualPolicy):

    def __init__(self, *, identity: Mapping[str, Any], context_builder: Callable[..., Mapping[str, Any]], invoke: Callable[[Mapping[str, Any]], Mapping[str, Any]]):
        super().__init__(identity, context_builder)
        self.invoke = invoke

    def decide(self, *, original_description: str, literal_history: Sequence[Mapping[str, Any]], ranking: Mapping[str, Any], stage: str, remaining_questions: int) -> QuestionPolicyDecision:
        context = self.context_builder(original_description=original_description, literal_history=literal_history, ranking=ranking, stage=stage, remaining_questions=remaining_questions)
        request = {'schema_version': '1.0', 'contract_version': 'freetext-v1-visual-question-policy-request-v9b', 'policy_identity': self.identity, 'stage': stage, 'remaining_questions': remaining_questions, 'original_description': original_description, 'literal_history': list(literal_history), 'ranking': ranking, 'visual_context': context}
        invoked = self.invoke(request)
        projected = normalize_visual_outcome_v2(invoked)
        action = projected.get('action')
        if action not in ACTIONS:
            raise ValueError('salida V9b sin acción común')
        response = invoked.get('response') or {}
        decision = response.get('decision') or {}
        evidence = decision.get('selected_evidence', projected.get('evidence', ()))
        lineage = {'adapter': 'visual_v9b_worker_v12', 'request_sha256': hashlib.sha256(canonical(request)).hexdigest(), 'context': context, **dict(projected.get('lineage', {})), **dict(invoked.get('lineage', {}))}
        if decision.get('stable_feature'):
            lineage['stable_feature'] = decision['stable_feature']
        if decision.get('candidate_groups'):
            lineage['candidate_groups'] = decision['candidate_groups']
        return QuestionPolicyDecision(action=action, policy_id=str(self._identity.get('policy_id', 'dialoguevpr_visual_v9b')), question=projected.get('question'), reason=projected.get('reason'), question_origin=projected.get('question_origin'), question_type=decision.get('question_type'), evidence=tuple(evidence), raw=invoked.get('raw'), telemetry=invoked.get('telemetry'), lineage=lineage, error=projected.get('error')).validate()


class VisualV9cQuestionPolicyAdapter(_VisualPolicy):

    def __init__(self, *, identity: Mapping[str, Any], context_builder: Callable[..., Mapping[str, Any]], perception_provider: Callable[[Mapping[str, Any]], Mapping[str, Mapping[str, Any]]]):
        super().__init__(identity, context_builder)
        self.perception_provider = perception_provider

    def decide(self, *, original_description: str, literal_history: Sequence[Mapping[str, Any]], ranking: Mapping[str, Any], stage: str, remaining_questions: int) -> QuestionPolicyDecision:
        context = self.context_builder(original_description=original_description, literal_history=literal_history, ranking=ranking, stage=stage, remaining_questions=remaining_questions)
        perceptions = self.perception_provider(context)
        comparison = select_comparison(observations=context['associate'](perceptions), original_description=original_description, history=[{'answer_literal': row['answer']['literal']} for row in literal_history])
        result = formulate_question(comparison)
        lineage = {'adapter': 'visual_v9c_independent_perception', 'context': context['public_context'], 'comparison': comparison, 'request_sha256': hashlib.sha256(canonical({'stage': stage, 'ranking_sha256': context['ranking_sha256'], 'perception_ids': [row['perception_id'] for row in perceptions.values()]})).hexdigest()}
        if result['action'] == 'STOP':
            return QuestionPolicyDecision(action='STOP', policy_id=self._identity.get('policy_id', 'dialoguevpr_visual_v9c'), reason=result['reason'], question_origin='deterministic_v9c_stop', lineage=lineage).validate()
        return QuestionPolicyDecision(action='ASK', policy_id=self._identity.get('policy_id', 'dialoguevpr_visual_v9c'), question=result['question'], question_origin=result['question_origin'], question_type='deterministic_visual_contrast', evidence=tuple(result['evidence']), lineage={**lineage, 'alternatives': result['alternatives'], 'candidate_groups': result['groups'], 'family': result['family'], 'potentially_discriminative': True, 'perceptual_review_required': True}).validate()
