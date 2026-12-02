"""Registro inmutable de políticas FreeText públicas y variantes autorizables."""
from __future__ import annotations
import hashlib,json
from pathlib import Path
from typing import Any,Mapping
ROOT=Path(__file__).resolve().parents[2]
class FreeTextPolicyError(ValueError):pass
def sha(path:Path)->str:return hashlib.sha256(path.read_bytes()).hexdigest()
class FreeTextPolicyRegistry:
 def __init__(self,*,identity_path:Path,variant_manifest_path:Path):
  self.identity_path=identity_path;self.variant_manifest_path=variant_manifest_path;identity=json.loads(identity_path.read_text());manifest=json.loads(variant_manifest_path.read_text())
  if identity.get('contract_version')!='dialogue-freetext-policy-identity-v1' or identity.get('variant_manifest_sha256')!=sha(variant_manifest_path):raise FreeTextPolicyError('identidad medium divergente')
  variants={x['variant_id']:x for x in manifest.get('variants',[])};allowed=identity['allowed_variant_ids']
  if set(allowed)!={f'{query}-medium' for query in ('H26','H27','H28','H29','H31','H33','H36','H37')}:raise FreeTextPolicyError('scope medium inválido')
  if any(value not in variants or variants[value]['length']!='medium' or hashlib.sha256(variants[value]['text_es'].encode()).hexdigest()!=variants[value]['text_sha256'] for value in allowed):raise FreeTextPolicyError('variante medium inválida')
  self.identity=identity;self.variants={key:variants[key] for key in allowed}
 @property
 def identity_sha256(self):return sha(self.identity_path)
 def catalogue(self,legacy_pilot:Mapping[str,Any]|None=None)->dict[str,Any]:
  policies=[]
  if legacy_pilot:policies.append({**dict(legacy_pilot),'policy_id':'dialogue-vpr-freetext-v1','enabled':bool(legacy_pilot.get('available')),'provisional':False,'description_length':'long','variant_id':None})
  policies.append({'schema_version':'1.0','contract_version':'atlas-dialogue-freetext-policy-public-v1','policy_id':self.identity['policy_id'],'version':self.identity['version'],'status':self.identity['status'],'available':False,'enabled':False,'provisional':True,'description_length':'medium','authorization_status':'not_configured','activation_requires_separate_authorization':True,'variant_manifest_sha256':self.identity['variant_manifest_sha256'],'identity_sha256':self.identity_sha256,'variants':[{'variant_id':x['variant_id'],'source_query_id':x['source_query_id'],'length':x['length'],'text_sha256':x['text_sha256'],'word_count':x['word_count']} for x in self.variants.values()]});return {'schema_version':'1.0','contract_version':'atlas-dialogue-freetext-policy-catalogue-v1','policies':policies}
 def resolve(self,policy_id:str,variant_id:str)->Mapping[str,Any]:
  if policy_id!=self.identity['policy_id'] or self.identity.get('enabled') is not True:raise FreeTextPolicyError('política medium deshabilitada')
  try:return self.variants[variant_id]
  except KeyError as error:raise FreeTextPolicyError('variant_id medium no autorizado') from error
