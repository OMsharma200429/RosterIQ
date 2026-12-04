from datetime import date, datetime, time
from typing import Optional, Any
from fastapi import FastAPI, Depends, HTTPException, Query, Body
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict, EmailStr, Field
from sqlalchemy.orm import Session, joinedload
from sqlalchemy import select
from pathlib import Path
from app.core.security import get_db, current_user, manager, hash_password, verify_password, create_token
from app.models import *
from app.models.enums import *
from app.services.scheduler import generate_month, validate_roster, revalidate_roster

app=FastAPI(title='RosterIQ API',version='1.0.0',description='Smart roster management and coverage validation')
app.add_middleware(CORSMiddleware,allow_origins=['*'],allow_credentials=True,allow_methods=['*'],allow_headers=['*'])

class Login(BaseModel): email: EmailStr; password:str
class PodIn(BaseModel): name:str; description:Optional[str]=None; lead_employee_id:Optional[int]=None; is_active:bool=True
class EmployeeIn(BaseModel): employee_code:str; full_name:str; email:EmailStr; phone:Optional[str]=None; designation:str='Associate'; pod_id:int; joining_date:date; employment_status:str='ACTIVE'
class BrandIn(BaseModel): code:str; name:str; description:Optional[str]=None; pod_id:int; status:str='ACTIVE'
class ProcessIn(BaseModel): code:str; name:str; description:Optional[str]=None; default_min_staff:int=1; default_operating_weekdays:list[int]=Field(default_factory=lambda:list(range(7))); default_operates_on_public_holidays:bool=True; status:str='ACTIVE'
class BPIn(BaseModel): brand_id:int; process_id:int; min_staff:int=1; operating_weekdays:list[int]=Field(default_factory=lambda:list(range(7))); operates_on_public_holidays:bool=True; shift_start:Optional[time]=None; shift_end:Optional[time]=None
class AssignmentIn(BaseModel): employee_id:int; brand_process_id:int; role:str='PRIMARY'; priority:int=100; is_active:bool=True
class AvailabilityIn(BaseModel): employee_id:int; kind:str; weekday:Optional[int]=None; start_date:Optional[date]=None; end_date:Optional[date]=None; is_mandatory:bool=True; reason:Optional[str]=None
class LeaveIn(BaseModel): employee_id:int; type:str='LEAVE'; start_date:date; end_date:date; reason:Optional[str]=None
class LeaveDecision(BaseModel): status:str; decision_note:Optional[str]=None
class HolidayIn(BaseModel): holiday_date:date; name:str; brand_id:Optional[int]=None
class CoverageIn(BaseModel): brand_process_id:int; weekday:Optional[int]=None; specific_date:Optional[date]=None; min_staff:int
class GenerateIn(BaseModel): year:int; month:int
class EditEntry(BaseModel): day_status:str; note:Optional[str]=None; is_locked:bool=True
class EditAssignment(BaseModel): brand_process_id:int; kind:str='PRIMARY'; shift_start:Optional[time]=None; shift_end:Optional[time]=None
class AckIn(BaseModel): reason:str=Field(min_length=3)
class SystemSettingIn(BaseModel): value:Any; description:Optional[str]=None
class PasswordChange(BaseModel):
    current_password: str
    new_password: str = Field(min_length=8, max_length=128) 

@app.get('/api/health')
def health(): return {'status':'ok','service':'RosterIQ','version':'1.0.0'}

@app.post('/api/auth/login')
def login(payload: Login, db: Session = Depends(get_db)):
    u = db.scalar(select(User).where(User.email == payload.email))

    if not u or not u.is_active or not verify_password(payload.password, u.password_hash):
        raise HTTPException(401, 'Incorrect email or password')

    return {
        'access_token': create_token(u),
        'token_type': 'bearer',
        'user': {
            'id': u.id,
            'name': u.full_name,
            'email': u.email,
            'role': u.role.value
        }
    }


@app.get('/api/auth/me')
def me(user=Depends(current_user)):
    return {
        'id': user.id,
        'name': user.full_name,
        'email': user.email,
        'role': user.role.value,
        'employee_id': user.employee_id
    }


@app.post('/api/auth/change-password')
def change_password(
    payload: PasswordChange,
    db: Session = Depends(get_db),
    user=Depends(current_user)
):
    if not verify_password(payload.current_password, user.password_hash):
        raise HTTPException(400, 'Current password is incorrect')

    if payload.current_password == payload.new_password:
        raise HTTPException(400, 'New password must be different')

    user.password_hash = hash_password(payload.new_password)
    db.commit()

    return {'message': 'Password changed successfully'}

# Read endpoints are available to authenticated team members; writes are manager-only.
def dump(obj):
    out={}
    for c in obj.__table__.columns:
        v=getattr(obj,c.name); out[c.name]=v.isoformat() if hasattr(v,'isoformat') else (v.value if hasattr(v,'value') else v)
    return out

def crud_list(db,model): return [dump(x) for x in db.scalars(select(model).order_by(model.id)).all()]
def audit(db,user,action,entity_type,entity_id,after=None,before=None):
    db.add(AuditLog(actor_id=user.id if user else None,action=action,entity_type=entity_type,entity_id=entity_id,before=before,after=after))

def create(db,model,payload,actor=None):
    obj=model(**payload.model_dump()); db.add(obj)
    try:
        db.flush(); audit(db,actor,'create',model.__tablename__,obj.id,after=dump(obj)); db.commit(); db.refresh(obj)
    except Exception as e: db.rollback(); raise HTTPException(409,'Could not save record: '+str(e.orig if hasattr(e,'orig') else e))
    return dump(obj)

def list_route(model):
    def route(db:Session=Depends(get_db),u=Depends(current_user)):
        if model is Employee and u.role==UserRole.EMPLOYEE:
            return [dump(db.get(Employee,u.employee_id))] if u.employee_id and db.get(Employee,u.employee_id) else []
        if model is Employee and u.role==UserRole.POD_LEAD:
            lead=db.get(Employee,u.employee_id)
            return [dump(x) for x in db.scalars(select(Employee).where(Employee.pod_id==lead.pod_id).order_by(Employee.id)).all()] if lead else []
        return crud_list(db,model)
    return route

def create_route(model, schema):
    def route(payload:schema,db:Session=Depends(get_db),u=Depends(manager)): return create(db,model,payload,u)
    return route

def update_route_factory(model):
    def route(record_id:int,payload:dict=Body(...),db:Session=Depends(get_db),u=Depends(manager)):
        obj=db.get(model,record_id)
        if not obj: raise HTTPException(404,'Record not found')
        before=dump(obj)
        allowed={c.name:c for c in model.__table__.columns if c.name not in ('id','created_at','updated_at')}
        for key,value in payload.items():
            if key not in allowed: raise HTTPException(422,f'Field {key} cannot be updated')
            col=allowed[key]
            if key=='lead_employee_id' and value is not None:
                lead=db.get(Employee,value)
                if not lead or lead.pod_id!=obj.id: raise HTTPException(422,'Pod lead must be an employee of the same pod')
            try:
                pytype=col.type.python_type
                if value is not None and pytype in (date,time) and isinstance(value,str): value=pytype.fromisoformat(value)
                if value is not None and hasattr(col.type,'enum_class') and isinstance(value,str): value=col.type.enum_class(value)
                setattr(obj,key,value)
            except Exception: raise HTTPException(422,f'Invalid value for {key}')
        try: audit(db,u,'update',model.__tablename__,obj.id,before=before,after=dump(obj)); db.commit(); db.refresh(obj)
        except Exception: db.rollback(); raise HTTPException(409,'Update violates a data rule or unique constraint')
        return dump(obj)
    return route

def delete_route_factory(model):
    def route(record_id:int,db:Session=Depends(get_db),u=Depends(manager)):
        obj=db.get(model,record_id)
        if not obj: raise HTTPException(404,'Record not found')
        before=dump(obj)
        if isinstance(obj,Employee): obj.employment_status=EmploymentStatus.INACTIVE
        elif isinstance(obj,(Brand,Process)): obj.status=EntityStatus.INACTIVE
        elif isinstance(obj,(Pod,BrandProcess,EmployeeAssignment)): obj.is_active=False
        else: db.delete(obj)
        try: audit(db,u,'deactivate_or_delete',model.__tablename__,record_id,before=before); db.commit()
        except Exception: db.rollback(); raise HTTPException(409,'Record is referenced and cannot be deleted')
        return {'ok':True,'id':record_id,'message':'Deactivated' if hasattr(obj,'is_active') or isinstance(obj,(Employee,Brand,Process)) else 'Deleted'}
    return route

for path,model,schema in [('pods',Pod,PodIn),('employees',Employee,EmployeeIn),('brands',Brand,BrandIn),('processes',Process,ProcessIn),('brand-processes',BrandProcess,BPIn),('assignments',EmployeeAssignment,AssignmentIn),('availability',EmployeeAvailability,AvailabilityIn),('holidays',PublicHoliday,HolidayIn),('coverage-rules',CoverageRule,CoverageIn)]:
    app.add_api_route('/api/'+path,list_route(model),methods=['GET'],name='list_'+path)
    app.add_api_route('/api/'+path,create_route(model,schema),methods=['POST'],name='create_'+path)
    app.add_api_route('/api/'+path+'/{record_id}',update_route_factory(model),methods=['PATCH'],name='update_'+path)
    app.add_api_route('/api/'+path+'/{record_id}',delete_route_factory(model),methods=['DELETE'],name='delete_'+path)


@app.get('/api/settings')
def list_settings(db:Session=Depends(get_db),u=Depends(manager)):
    return [dump(x) for x in db.scalars(select(SystemSetting).order_by(SystemSetting.key)).all()]

@app.put('/api/settings/{key}')
def save_setting(key:str,payload:SystemSettingIn,db:Session=Depends(get_db),u=Depends(manager)):
    obj=db.get(SystemSetting,key)
    before=dump(obj) if obj else None
    if obj:
        obj.value=payload.value
        if payload.description is not None:
            obj.description=payload.description
    else:
        obj=SystemSetting(key=key,value=payload.value,description=payload.description)
        db.add(obj)
    try:
        db.flush()
        audit(db,u,'update','system_setting',None,
              before={'key':key,'setting':before},
              after={'key':key,'setting':dump(obj)})
        db.commit()
        db.refresh(obj)
    except Exception:
        db.rollback()
        raise HTTPException(409,'Could not save setting')
    return dump(obj)

@app.get('/api/leaves')
def leaves(db:Session=Depends(get_db),u=Depends(current_user)):
    q=select(LeaveRequest).order_by(LeaveRequest.id)
    if u.role==UserRole.EMPLOYEE: q=q.where(LeaveRequest.employee_id==u.employee_id)
    elif u.role==UserRole.POD_LEAD:
        lead=db.get(Employee,u.employee_id)
        if not lead: return []
        q=q.join(Employee,LeaveRequest.employee_id==Employee.id).where(Employee.pod_id==lead.pod_id)
    return [dump(x) for x in db.scalars(q).all()]
@app.post('/api/leaves')
def request_leave(p:LeaveIn,db:Session=Depends(get_db),u=Depends(current_user)):
    if u.role==UserRole.EMPLOYEE and u.employee_id!=p.employee_id: raise HTTPException(403,'You can only request your own leave')
    return create(db,LeaveRequest,p,u)
@app.patch('/api/leaves/{leave_id}/decision')
def decide_leave(leave_id:int,p:LeaveDecision,db:Session=Depends(get_db),u=Depends(manager)):
    obj=db.get(LeaveRequest,leave_id)
    if not obj: raise HTTPException(404,'Leave request not found')
    if p.status not in ('APPROVED','REJECTED'): raise HTTPException(422,'Status must be APPROVED or REJECTED')
    before=dump(obj); obj.status=LeaveStatus(p.status); obj.decided_by_id=u.id; obj.decided_at=datetime.utcnow(); obj.decision_note=p.decision_note; audit(db,u,'leave.decision','leave_requests',obj.id,before=before,after=dump(obj)); db.commit(); return dump(obj)

@app.get('/api/rosters')
def rosters(db:Session=Depends(get_db),u=Depends(current_user)): return crud_list(db,Roster)
@app.post('/api/rosters/generate')
def generate(p:GenerateIn,db:Session=Depends(get_db),u=Depends(manager)):
    if not 1<=p.month<=12 or not 2000<=p.year<=2100: raise HTTPException(422,'Invalid month or year')
    try: r=generate_month(db,p.year,p.month,u.id); audit(db,u,'roster.generate','rosters',r.id,after=dump(r)); db.commit(); db.refresh(r); return {'roster':dump(r),'summary':roster_summary(db,r.id)}
    except ValueError as e: db.rollback(); raise HTTPException(409,str(e))

def roster_summary(db,rid):
    r=db.get(Roster,rid)
    if not r:return {}
    return {'id':r.id,'year':r.year,'month':r.month,'status':r.status.value,'version':r.version,'entries':len(r.entries),'conflicts':len(r.conflicts),'critical':sum(1 for c in r.conflicts if c.severity==ConflictSeverity.CRITICAL)}
@app.get('/api/rosters/{rid}')
def roster_detail(rid:int,db:Session=Depends(get_db),u=Depends(current_user)):
    r=db.scalars(select(Roster).options(joinedload(Roster.entries).joinedload(RosterEntry.employee),joinedload(Roster.entries).joinedload(RosterEntry.assignments).joinedload(RosterAssignment.brand_process).joinedload(BrandProcess.brand),joinedload(Roster.entries).joinedload(RosterEntry.assignments).joinedload(RosterAssignment.brand_process).joinedload(BrandProcess.process),joinedload(Roster.conflicts)).where(Roster.id==rid)).unique().first()
    if not r: raise HTTPException(404,'Roster not found')
    return {'roster':dump(r),'entries':[{'id':e.id,'employee_id':e.employee_id,'employee':e.employee.full_name,'pod_id':e.employee.pod_id,'date':e.entry_date.isoformat(),'day_status':e.day_status.value,'source':e.source.value,'is_locked':e.is_locked,'note':e.note,'assignments':[{'id':a.id,'brand_process_id':a.brand_process_id,'brand':a.brand_process.brand.name,'process':a.brand_process.process.name,'kind':a.kind.value,'shift_start':a.shift_start.isoformat() if a.shift_start else None,'shift_end':a.shift_end.isoformat() if a.shift_end else None} for a in e.assignments]} for e in r.entries],'conflicts':[dump(c) for c in r.conflicts]}
@app.get('/api/rosters/{rid}/view/{view_type}')
def roster_view(rid:int,view_type:str,db:Session=Depends(get_db),u=Depends(current_user)):
    data=roster_detail(rid,db,u); entries=data['entries']
    if view_type=='employee': return entries
    if view_type=='pod': return _group(entries,'pod_id')
    if view_type=='brand': return _group_assignments(entries,'brand')
    if view_type=='process': return _group_assignments(entries,'process')
    if view_type=='company': return {'roster':data['roster'],'entries':entries,'conflicts':data['conflicts']}
    raise HTTPException(404,'View must be company, pod, brand, process or employee')
def _group(items,key):
    d={}
    for x in items:d.setdefault(str(x[key]),[]).append(x)
    return d
def _group_assignments(entries,key):
    d={}
    for e in entries:
        for a in e['assignments']: d.setdefault(a[key],[]).append({'employee':e['employee'],'date':e['date'],'status':e['day_status'],'assignment':a})
    return d
@app.patch('/api/rosters/entries/{entry_id}')
def edit_entry(entry_id:int,p:EditEntry,db:Session=Depends(get_db),u=Depends(manager)):
    e=db.get(RosterEntry,entry_id)
    if not e: raise HTTPException(404,'Entry not found')
    if db.get(Roster,e.roster_id).status==RosterStatus.PUBLISHED: raise HTTPException(409,'Published roster is read-only')
    before=dump(e)
    try: e.day_status=DayStatus(p.day_status)
    except ValueError: raise HTTPException(422,'Invalid day status')
    e.note=p.note; e.is_locked=p.is_locked; e.source=EntrySource.MANUAL; audit(db,u,'roster.entry.update','roster_entries',e.id,before=before,after=dump(e)); db.commit(); return dump(e)
@app.post('/api/rosters/entries/{entry_id}/assignments')
def add_roster_assignment(entry_id:int,p:EditAssignment,db:Session=Depends(get_db),u=Depends(manager)):
    e=db.get(RosterEntry,entry_id)
    if not e: raise HTTPException(404,'Entry not found')
    if e.day_status!=DayStatus.WORKING: raise HTTPException(422,'Only working entries can receive assignments')
    if db.get(Roster,e.roster_id).status==RosterStatus.PUBLISHED: raise HTTPException(409,'Published roster is read-only')
    bp=db.get(BrandProcess,p.brand_process_id)
    if not bp: raise HTTPException(404,'Brand/process not found')
    eligible=db.scalar(select(EmployeeAssignment).where(EmployeeAssignment.employee_id==e.employee_id,EmployeeAssignment.brand_process_id==p.brand_process_id,EmployeeAssignment.is_active==True))
    if not eligible: raise HTTPException(422,'Employee is not assigned as primary or backup for this brand/process')
    if p.shift_start and p.shift_end and p.shift_start>=p.shift_end: raise HTTPException(422,'Shift end must be after start')
    obj=RosterAssignment(entry_id=entry_id,brand_process_id=p.brand_process_id,kind=AssignmentKind(p.kind),shift_start=p.shift_start or bp.shift_start,shift_end=p.shift_end or bp.shift_end)
    db.add(obj); e.source=EntrySource.MANUAL; e.is_locked=True
    try: db.commit(); db.refresh(obj)
    except Exception as ex: db.rollback(); raise HTTPException(409,'Duplicate assignment or invalid reference')
    return dump(obj)

@app.delete('/api/rosters/assignments/{assignment_id}')
def delete_roster_assignment(assignment_id:int,db:Session=Depends(get_db),u=Depends(manager)):
    obj=db.get(RosterAssignment,assignment_id)
    if not obj: raise HTTPException(404,'Assignment not found')
    entry=db.get(RosterEntry,obj.entry_id)
    if not entry: raise HTTPException(404,'Roster entry not found')
    roster=db.get(Roster,entry.roster_id)
    if not roster: raise HTTPException(404,'Roster not found')
    if roster.status==RosterStatus.PUBLISHED: raise HTTPException(409,'Published roster is read-only')

    before=dump(obj)
    db.delete(obj)
    audit(db,u,'roster.assignment.delete','roster_assignments',assignment_id,before=before)

    try:
        db.commit()
    except Exception:
        db.rollback()
        raise HTTPException(409,'Could not delete assignment')

    return {'deleted':True,'assignment_id':assignment_id}

@app.get('/api/rosters/{rid}/validate')
def validate(rid:int,db:Session=Depends(get_db),u=Depends(current_user)):
    r=db.get(Roster,rid)
    if not r: raise HTTPException(404,'Roster not found')
    result=revalidate_roster(db,r); db.commit(); db.refresh(r)
    issues=result['validation_issues']; open_conflicts=[c for c in r.conflicts if c.status==ConflictStatus.OPEN]
    return {'valid':len(issues)==0 and not open_conflicts,'issues':issues,'conflicts':[dump(c) for c in r.conflicts]}
@app.post('/api/rosters/{rid}/publish')
def publish(rid:int,db:Session=Depends(get_db),u=Depends(manager)):
    r=db.get(Roster,rid)
    if not r: raise HTTPException(404,'Roster not found')
    revalidate_roster(db,r); db.flush()
    validation_issues=validate_roster(db,r)
    if validation_issues: raise HTTPException(409,{'message':'Resolve employee-level rule violations before publishing','issues':validation_issues})
    open_critical=[c for c in r.conflicts if c.severity==ConflictSeverity.CRITICAL and c.status==ConflictStatus.OPEN]
    if open_critical: raise HTTPException(409,{'message':'Acknowledge all critical conflicts before publishing','critical_conflicts':len(open_critical)})
    before=dump(r); r.status=RosterStatus.PUBLISHED; r.published_at=datetime.utcnow(); r.published_by_id=u.id; audit(db,u,'roster.publish','rosters',r.id,before=before,after=dump(r)); db.commit(); return dump(r)
@app.post('/api/conflicts/{conflict_id}/acknowledge')
def acknowledge(conflict_id:int,p:AckIn,db:Session=Depends(get_db),u=Depends(manager)):
    c=db.get(Conflict,conflict_id)
    if not c: raise HTTPException(404,'Conflict not found')
    before=dump(c); c.status=ConflictStatus.ACKNOWLEDGED; c.ack_reason=p.reason; c.acknowledged_by_id=u.id; c.acknowledged_at=datetime.utcnow(); audit(db,u,'conflict.acknowledge','conflicts',c.id,before=before,after=dump(c)); db.commit(); return dump(c)
@app.get('/api/dashboard')
def dashboard(db:Session=Depends(get_db),u=Depends(current_user)):
    active=len(db.scalars(select(Employee).where(Employee.employment_status==EmploymentStatus.ACTIVE)).all())
    r=db.scalar(select(Roster).order_by(Roster.year.desc(),Roster.month.desc()).limit(1))
    return {'active_employees':active,'brands':len(db.scalars(select(Brand)).all()),'processes':len(db.scalars(select(Process)).all()),'pods':len(db.scalars(select(Pod)).all()),'latest_roster':roster_summary(db,r.id) if r else None,'open_conflicts':len(db.scalars(select(Conflict).where(Conflict.status==ConflictStatus.OPEN)).all())}
@app.get('/api/reports/coverage/{rid}')
def coverage_report(rid:int,db:Session=Depends(get_db),u=Depends(current_user)):
    data=roster_detail(rid,db,u); tally={}
    for e in data['entries']:
        for a in e['assignments']:
            k=a['brand']+' / '+a['process']; tally[k]=tally.get(k,0)+1
    return {'roster':data['roster'],'assigned_shifts':tally,'conflicts':data['conflicts']}

@app.get('/')
def home():
    path=Path(__file__).resolve().parents[2]/'frontend'/'index.html'
    return FileResponse(path) if path.exists() else {'message':'RosterIQ API running','docs':'/docs'}

@app.get('/api/audit-logs')
def audit_logs(db:Session=Depends(get_db),u=Depends(manager)):
    return [dump(x) for x in db.scalars(select(AuditLog).order_by(AuditLog.created_at.desc()).limit(500)).all()]
