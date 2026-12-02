"""Comando efectivo V11 con contrato compartido de autorización."""
from pathlib import Path
from scripts.dq_dev638_visual_runtime import command as previous_command
def command(*,mode:str,package:Path,authorization:Path,output_root:Path,cache:Path,model:Path,xgrammar_site:Path,runtime_manifest_sha256:str,execution_supervisor_sha256:str)->list[str]:
 result=previous_command(mode=mode,package=package,authorization=authorization,output_root=output_root,cache=cache,model=model,xgrammar_site=xgrammar_site)
 insertion=result.index('--validate-only') if '--validate-only' in result else len(result)
 result[insertion:insertion]=['--runtime-manifest-sha256',runtime_manifest_sha256,'--execution-supervisor-sha256',execution_supervisor_sha256]
 return result
