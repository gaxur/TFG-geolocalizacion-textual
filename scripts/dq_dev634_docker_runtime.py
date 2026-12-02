"""Generador único de comandos Docker CT2L/V10 para DQ-DEV.6.34."""
from __future__ import annotations
from pathlib import Path
from scripts.dq_dev622_environment import IMAGE,environment_arguments,tmpfs_arguments
from scripts.run_dq_dev622_visual_campaign import dependency_mounts
ROOT=Path(__file__).resolve().parents[1]
def base(*,mode:str,uid:int=1000,gid:int=1000)->list[str]:
 if mode not in {'validate','execute'}:raise ValueError('modo Docker DQ-DEV.6.34 inválido')
 command=['docker','run','--rm','--user',f'{uid}:{gid}']
 if mode=='execute':command+=['--gpus','all']
 command+=['--network','none','--read-only','--cap-drop','ALL']
 return command
def ct2l_command(*,mode:str,request:Path,output:Path,resources:Path,clip:Path)->list[str]:
 return [*base(mode=mode),'--tmpfs','/tmp:rw,noexec,nosuid,nodev,size=4g','-e','HOME=/tmp/ct2l-home','-e','PYTHONPATH=/workspace/code','-e','GIT_CONFIG_COUNT=1','-e','GIT_CONFIG_KEY_0=safe.directory','-e','GIT_CONFIG_VALUE_0=/workspace/resources/external/CVG-Text','-v',f'{ROOT.resolve()}:/workspace/code:ro','-v',f'{resources.resolve()}:/workspace/resources:ro','-v',f'{clip.resolve()}:/opt/clip/ViT-L-14-336px.pt:ro','-v',f'{output.parent.resolve()}:/run-output:rw','-w','/workspace/code','--entrypoint','python',IMAGE,'/workspace/code/scripts/run_dq_dev634_ct2l_e0_worker.py','--mode',mode,'--request',f'/run-output/{request.name}','--project-root','/workspace/resources','--runtime-config','/workspace/code/config/madrid_f46_retriever.json','--region-config','/workspace/code/config/madrid.yaml','--clip','/opt/clip/ViT-L-14-336px.pt','--cvg-utils-sha256','18dad4696c205dba5f934f9382ff5bd7d380c502680e462612bbdc49229ba597','--output',f'/run-output/{output.name}']
def visual_command(*,mode:str,package:Path,authorization:Path,output_root:Path,cache:Path,model:Path,xgrammar_site:Path)->list[str]:
 environment=environment_arguments();filtered=[]
 for index,value in enumerate(environment):
  if value=='-e' and index+1<len(environment) and environment[index+1].startswith('PYTHONPATH='):continue
  if index>0 and environment[index-1]=='-e' and value.startswith('PYTHONPATH='):continue
  filtered.append(value)
 command=base(mode=mode);command.extend(tmpfs_arguments());command.extend(filtered);command+=['-e','PYTHONPATH=/workspace/code:/opt/dq622-deps','-v',f'{ROOT.resolve()}:/workspace/code:ro','-v',f'{package.resolve()}:/pilot:ro','-v',f'{authorization.resolve()}:/authorization/authorization.json:ro','-v',f'{cache.resolve()}:/authorized-images:ro','-v',f'{model.resolve()}:/model:ro'];command.extend(dependency_mounts(xgrammar_site));command+=['-v',f'{output_root.resolve()}:/run-output:rw','-w','/workspace/code','--entrypoint','python',IMAGE,'/workspace/code/scripts/run_dq_dev634_visual_container.py','--profile','/pilot/profile.json','--authorization','/authorization/authorization.json','--root','/pilot','--authorized-images','/authorized-images','--model-root','/model','--output-root','/run-output/worker']
 if mode=='validate':command+=['--validate-only']
 return command
