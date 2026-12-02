"""Rutas development aisladas; nunca ejecutan modelos."""
from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, ConfigDict, Field

from ..dialogue_development_sessions import DevelopmentDialogueError


router=APIRouter(prefix="/api/v1/dialogue-development")
class Strict(BaseModel):model_config=ConfigDict(extra="forbid")
class Prepare(Strict):query_id:str
class Answer(Strict):turn_index:int=Field(ge=1,le=3);question_sha256:str=Field(pattern=r"^[0-9a-f]{64}$");answer_literal:str=Field(min_length=1,max_length=1200);client_operation_id:str=Field(min_length=1,max_length=200)
class Checkpoint(Strict):checkpoint:dict;checkpoint_sha256:str=Field(pattern=r"^[0-9a-f]{64}$")
class ArmBundle(Strict):bundle:dict;bundle_sha256:str=Field(pattern=r"^[0-9a-f]{64}$")
def service(request:Request):
    value=getattr(request.app.state,"dialogue_development_service",None)
    if value is None:raise HTTPException(status_code=404,detail={"code":"DEVELOPMENT_NOT_CONFIGURED","message":"Estación development no configurada."})
    return value
def fail(error):raise HTTPException(status_code=409,detail={"code":"DEVELOPMENT_CONFLICT","message":str(error)})
@router.get("/queries")
async def queries(request:Request):return service(request).catalogue()
@router.post("/sessions")
async def prepare(payload:Prepare,request:Request):
    try:return service(request).public(service(request).prepare(payload.query_id))
    except DevelopmentDialogueError as error:fail(error)
@router.get("/sessions/{session_id}")
async def get(session_id:str,request:Request,operator_view:bool=True):
    try:return service(request).public(service(request).load(session_id),operator_view=operator_view)
    except DevelopmentDialogueError as error:fail(error)
@router.post("/sessions/{session_id}/answers")
async def answer(session_id:str,payload:Answer,request:Request):
    try:return service(request).public(service(request).submit_answer(session_id,turn_index=payload.turn_index,question_sha256=payload.question_sha256,answer_literal=payload.answer_literal,operation_id=payload.client_operation_id),operator_view=False)
    except DevelopmentDialogueError as error:fail(error)
@router.post("/sessions/{session_id}/checkpoints")
async def checkpoint(session_id:str,payload:Checkpoint,request:Request):
    try:return service(request).public(service(request).import_checkpoint(session_id,payload.checkpoint,checkpoint_sha256=payload.checkpoint_sha256),operator_view=True)
    except DevelopmentDialogueError as error:fail(error)
@router.post("/sessions/{session_id}/arms")
async def arms(session_id:str,payload:ArmBundle,request:Request):
    try:return service(request).public(service(request).import_arm_bundle(session_id,payload.bundle,bundle_sha256=payload.bundle_sha256),operator_view=True)
    except DevelopmentDialogueError as error:fail(error)
