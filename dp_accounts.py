"""Google login and UID-scoped Firestore storage for Divine Planet."""
import os,re,time,json,hashlib,secrets,threading
from datetime import timedelta,datetime,timezone
from pathlib import Path
import firebase_admin
from firebase_admin import auth,credentials,firestore
from flask import g,request,jsonify,abort,render_template,session,make_response,redirect
from jinja2.utils import htmlsafe_json_dumps

lock=threading.Lock()
FIRE=None
COOKIE='__Host-dp_google' if os.getenv('RENDER') else 'dp_google'
DAYS=5
PROJECT='divine-planet'
def backend():
    global FIRE
    with lock:
        if FIRE is None:
            path=os.getenv('GOOGLE_APPLICATION_CREDENTIALS','/etc/secrets/divine-firebase.json')
            cred=credentials.Certificate(path)
            if cred.project_id!=PROJECT:raise ValueError('Firebase project mismatch')
            FIRE=firebase_admin.initialize_app(cred,name='dp-google')
    return FIRE

def owner():
    return firestore.client(app=backend()).collection('users').document(g.account['uid'])

def identity(user):
    uid=user.get('uid') or user.get('sub')
    if (not user.get('email_verified') or not user.get('email') or
        user.get('firebase',{}).get('sign_in_provider')!='google.com' or
        not isinstance(uid,str) or not re.fullmatch('[A-Za-z0-9_-]{1,128}',uid)):abort(403)
    g.account=dict(uid=uid,email=user['email'],name=user.get('name') or user['email'].split('@')[0],picture=user.get('picture',''))
    return g.account

def item_id(value):
    if not isinstance(value,str) or not re.fullmatch(r'[A-Za-z0-9_-]{1,128}',value):abort(400)
    return value

def record(snap):
    if not snap.exists:return None
    return dict(snap.to_dict(),id=item_id(snap.id))

def profile(pid):
    return record(owner().collection('profiles').document(item_id(pid)).get(timeout=10))

def prefs():
    return owner().collection('preferences').document('divine-v1')

def data():
    obj=request.get_json()
    if not isinstance(obj,dict) or len(json.dumps(obj))>24000:abort(400)
    return obj

def list_profiles():
    rows=[record(doc) for doc in owner().collection('profiles').stream(timeout=12)]
    return jsonify(profiles=sorted(rows,key=lambda x:str(x.get('saved_at','')),reverse=True))

def save_profile():
    from divine import engine
    body=data()
    row={k:body[k] for k in ('name','local_datetime','timezone','latitude','longitude','place','ayanamsa','node','house_system') if k in body}
    if any(type(v) not in (str,int,float) or len(str(v))>320 for v in row.values()):abort(400)
    if not str(row.get('name','')).strip():return jsonify(error="Enter a name."),400
    try:engine.calculate_chart(row)
    except (ValueError,KeyError,TypeError):return jsonify(error="Check your birth details."),400
    pid=item_id(body['id']) if body.get('id') else secrets.token_hex(16)
    row.update(id=pid,saved_at=datetime.now(timezone.utc).isoformat())
    owner().collection('profiles').document(pid).set(row,timeout=10)
    return jsonify(ok=True,id=pid,profile=row)

def delete_profile():
    pid=item_id(data().get('id'))
    owner().collection('profiles').document(pid).delete(timeout=10)
    return jsonify(ok=True,deleted=pid)

def install(app):
    for endpoint,view in [('profiles_list',list_profiles),('profiles_save',save_profile),('profiles_delete',delete_profile)]:
        if endpoint not in app.view_functions:raise RuntimeError('Missing '+endpoint)
        app.view_functions[endpoint]=view
    public={'/privacy','/terms','/refund','/contact','/api/health','/api/pay/webhook','/google/login','/google/logout','/favicon.ico'}
    @app.before_request
    def require_account():
        path=request.path
        if path in public or request.endpoint=='static':return
        token=request.cookies.get(COOKIE)
        if token:
            try:
                claims=auth.verify_session_cookie(token,check_revoked=True,app=backend())
            except (auth.InvalidSessionCookieError,auth.RevokedSessionCookieError,auth.UserDisabledError,auth.UserNotFoundError,ValueError):
                claims=None
            except Exception:
                return jsonify(error='Sign-in check unavailable. Please retry.'),503
            if claims:
                identity(claims)
                g.page_key=hashlib.sha256(token.encode()).hexdigest()[:32]
                if path.startswith(('/api/profiles','/account/')) or (request.method=='POST' and path.startswith('/shop/')):
                    if request.headers.get('X-DP-Page')!=g.page_key:abort(401)
                return
        if path.startswith(('/api/','/account/')) or request.method not in ('GET','HEAD'):
            return jsonify(error='Please sign in with Google.'),401
        if path in ('/','/shop','/shop/','/admin7860'):
            return render_template('dp_login.html',shop=path.startswith('/shop'))
        return redirect('/')

    @app.after_request
    def private(response):
        if request.endpoint=='static':return response
        response.headers['Cache-Control']='private, no-store'
        response.headers['Referrer-Policy']='same-origin'
        if g.get('account') and request.path in ('/','/admin7860','/shop/') and response.status_code==200:
            try:
                settings=prefs().get(timeout=8).to_dict() or {}
            except Exception:
                return make_response('Account storage unavailable. Please refresh in a moment.',503)
            info=dict(g.account,page=g.page_key,settings=settings)
            tag='<script>window.dpIdentity='+str(htmlsafe_json_dumps(info))+'</script>'
            raw=response.get_data(as_text=True)
            response.set_data(raw.replace('<head>','<head>'+tag,1))
        return response

    def origin():
        if request.headers.get('X-DP-Login')!='1' or request.headers.get('Sec-Fetch-Site','same-origin')!='same-origin':abort(403)
        scheme='https' if os.getenv('RENDER') else request.scheme
        if request.headers.get('Origin')!=scheme+'://'+request.host:abort(403)

    @app.post('/google/login')
    def google_login():
        origin()
        token=data().get('token')
        if not isinstance(token,str) or not token:abort(400)
        try:
            fb=backend()
            claims=auth.verify_id_token(token,app=fb,check_revoked=True)
            if abs(time.time()-claims['auth_time'])>300:abort(401)
            user=identity(claims)
            owner().set({'email':user['email'],'name':user['name'],'lastLogin':firestore.SERVER_TIMESTAMP},merge=True,timeout=10)
            cookie=auth.create_session_cookie(token,expires_in=timedelta(days=DAYS),app=fb)
            if isinstance(cookie,bytes):cookie=cookie.decode("ascii")
        except (auth.InvalidIdTokenError,auth.RevokedIdTokenError,auth.UserDisabledError,auth.UserNotFoundError):
            return jsonify(error='Invalid login'),401
        except (OSError,ValueError):
            return jsonify(error='Account service unavailable'),503
        session.clear()
        res=jsonify(ok=True)
        res.set_cookie(COOKIE,cookie,max_age=DAYS*86400,secure=bool(os.getenv('RENDER')) or request.is_secure,httponly=True,samesite='Lax',path='/')
        return res

    @app.post('/google/logout')
    def google_logout():
        origin()
        session.clear()
        res=jsonify(ok=True)
        res.delete_cookie(COOKIE,path='/',secure=bool(os.getenv('RENDER')) or request.is_secure,httponly=True,samesite='Lax')
        return res

    @app.get('/account/check')
    def check():return jsonify(ok=True)

    @app.post('/account/settings')
    def settings():
        d=data()
        if not d or set(d)-{'lang','theme','style','draft','cart','wish','lastProfile'}:abort(400)
        for key,allowed in [('lang',('en','hi','mr')),('theme',('dark','light')),('style',('north','south'))]:
            if key in d and d[key] not in allowed:abort(400)
        if 'draft' in d:
            draft=d['draft']
            if not isinstance(draft,dict) or any(k not in 'b-name b-place b-hour b-minute b-ampm b-date b-lat b-lon b-tz s-ay s-node s-hs fc-date pc-date'.split() or not isinstance(v,str) or len(v)>320 for k,v in draft.items()):abort(400)
        if 'lastProfile' in d:item_id(d['lastProfile'])
        if 'cart' in d:
            if not isinstance(d['cart'],dict):abort(400)
            for k,v in d['cart'].items():
                item_id(k)
                if type(v)!=int or not 1<=v<=10:abort(400)
        if 'wish' in d:
            if not isinstance(d['wish'],list):abort(400)
            for k in d['wish']:item_id(k)
        prefs().set(d,merge=list(d),timeout=10)
        return jsonify(ok=True)
