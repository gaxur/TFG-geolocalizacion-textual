"""Comando único Worker V11 validate/execute para DQ-DEV.6.38."""
from pathlib import Path
from scripts.dq_dev622_environment import IMAGE,environment_arguments,tmpfs_arguments
from scripts.run_dq_dev622_visual_campaign import dependency_mounts
ROOT=Path(__file__).resolve().parents[1]
def command(*,mode:str,package:Path,authorization:Path,output_root:Path,cache:Path,model:Path,xgrammar_site:Path)->list[str]:
 if mode not in {'validate','execute'}:raise ValueError('modo V11 inválido')
 result=['docker','run','--rm','--user','1000:1000']
 if mode=='execute':result+=['--gpus','all']
 result+=['--network','none','--read-only','--cap-drop','ALL'];result.extend(tmpfs_arguments());env=environment_arguments();filtered=[]
 for i,x in enumerate(env):
  if x=='-e' and i+1<len(env) and env[i+1].startswith('PYTHONPATH='):continue
  if i and env[i-1]=='-e' and x.startswith('PYTHONPATH='):continue
  filtered.append(x)
 result.extend(filtered);result+=['-e','PYTHONPATH=/workspace/code:/opt/dq622-deps','-v',f'{ROOT.resolve()}:/workspace/code:ro','-v',f'{package.resolve()}:/pilot:ro','-v',f'{authorization.resolve()}:/authorization/authorization.json:ro','-v',f'{cache.resolve()}:/authorized-images:ro','-v',f'{model.resolve()}:/model:ro'];result.extend(dependency_mounts(xgrammar_site));result+=['-v',f'{output_root.resolve()}:/run-output:rw','-w','/workspace/code','--entrypoint','python',IMAGE,'/workspace/code/scripts/run_dq_dev638_visual_container.py','--profile','/pilot/profile.json','--authorization','/authorization/authorization.json','--root','/pilot','--authorized-images','/authorized-images','--model-root','/model','--output-root','/run-output/worker']
 if mode=='validate':result+=['--validate-only']
 return result
