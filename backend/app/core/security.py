import hashlib, hmac, base64, json, os, time
from fastapi import HTTPException, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
from app.core.database import SessionLocal
from app.core.config import get_settings
from app.models import User

_SECRET=get_settings().jwt_secret
_bearer=HTTPBearer(auto_error=False)
def _b64(b): return base64.urlsafe_b64encode(b).rstrip(b'=').decode()
def _unb64(s): return base64.urlsafe_b64decode(s+'='*((4-len(s)%4)%4))
def hash_password(password:str)->str:
    salt=os.urandom(16); dk=hashlib.pbkdf2_hmac('sha256',password.encode(),salt,210000)
    return 'pbkdf2_sha256$210000$'+_b64(salt)+'$'+_b64(dk)
def verify_password(password:str, encoded:str)->bool:
    try:
        _, rounds, salt, expected=encoded.split('$'); actual=hashlib.pbkdf2_hmac('sha256',password.encode(),_unb64(salt),int(rounds))
        return hmac.compare_digest(_b64(actual),expected)
    except Exception: return False
def create_token(user):
    payload={'sub':str(user.id),'role':user.role.value if hasattr(user.role,'value') else str(user.role),'exp':int(time.time())+86400*7}
    body=_b64(json.dumps(payload,separators=(',',':')).encode()); sig=_b64(hmac.new(_SECRET.encode(),body.encode(),hashlib.sha256).digest())
    return body+'.'+sig
def get_db():
    db=SessionLocal()
    try: yield db
    finally: db.close()
def current_user(creds:HTTPAuthorizationCredentials=Depends(_bearer),db:Session=Depends(get_db)):
    if not creds: raise HTTPException(401,'Authentication required')
    try:
        body,sig=creds.credentials.split('.'); expected=_b64(hmac.new(_SECRET.encode(),body.encode(),hashlib.sha256).digest())
        if not hmac.compare_digest(sig,expected): raise ValueError()
        data=json.loads(_unb64(body));
        if data['exp']<time.time(): raise ValueError()
        user=db.get(User,int(data['sub']))
        if not user or not user.is_active: raise ValueError()
        return user
    except Exception: raise HTTPException(401,'Invalid or expired token')
def manager(user=Depends(current_user)):
    role=user.role.value if hasattr(user.role,'value') else str(user.role)
    if role!='OPS_MANAGER': raise HTTPException(403,'Manager access required')
    return user
