"""GitHub App device grant. No client secret or OAuth scopes."""
import json,re,time,urllib.error,urllib.request,urllib.parse
from github import NoRedirect

CLIENT='Iv23lirfkK8xsjzgxN7I'
VERIFY='https://github.com/login/device'
ERRORS={
    'device_flow_disabled':'Device Flow is off. The app owner must enable it in GitHub App settings, then save and retry.',
    'access_denied':'Authorization declined. You can start again.',
    'expired_token':'This code expired. Request another code.',
    'incorrect_client_credentials':'GitHub rejected this app’s client ID.',
    'incorrect_device_code':'GitHub could not verify this code. Request another code.',
    'unsupported_grant_type':'GitHub rejected the device authorization request.'}

class Retry(Exception):
    def __init__(self,seconds):
        self.seconds=seconds

def request(path,fields=None,token=None):
    headers={'User-Agent':'Branchport','Accept':'application/json'}
    if token:
        headers['Authorization']='Bearer '+token
    body=urllib.parse.urlencode(dict(client_id=CLIENT,**fields)).encode() if fields is not None else None
    req=urllib.request.Request(path,data=body,headers=headers)
    try:
        with urllib.request.build_opener(NoRedirect).open(req,timeout=15) as resp:
            return json.load(resp)
    except urllib.error.HTTPError as e:
        if e.code in (429,403) or e.code>=500:
            delay=max(int(e.headers.get('Retry-After',10)),int(e.headers.get('X-RateLimit-Reset',0))-int(time.time()))
            raise Retry(delay) from None
        try:
            return {'error':json.load(e).get('error','unknown')}
        except (ValueError,AttributeError):
            raise RuntimeError('GitHub rejected this request. Please retry.') from None
    except (OSError,ValueError):
        raise Retry(10) from None

def authorize(stop,show,status):
    try:
        start=request('https://github.com/login/device/code',{})
    except Retry as e:
        raise RuntimeError(f'GitHub is unavailable or rate limited. Retry in {e.seconds} seconds.') from None
    if 'error' in start:
        raise RuntimeError(ERRORS.get(start['error'],'Unable to start authorization. Retry.'))
    if stop.is_set():
        return
    if start.get('verification_uri')!=VERIFY or not re.fullmatch('[A-Z0-9-]{6,20}',start.get('user_code','')):
        raise RuntimeError('Unexpected GitHub verification address or code.')
    deadline=time.monotonic()+int(start['expires_in'])
    interval=max(1,int(start.get('interval',5)))
    show(start['user_code'],deadline)
    delay=interval
    token=None
    while not stop.wait(min(delay,max(0,deadline-time.monotonic()))):
        if time.monotonic()>=deadline:
            raise RuntimeError(ERRORS['expired_token'])
        try:
            if not token:
                answer=request('https://github.com/login/oauth/access_token',dict(
                    device_code=start['device_code'],grant_type='urn:ietf:params:oauth:grant-type:device_code'))
                error=answer.get('error')
                if error in ('slow_down','authorization_pending'):
                    if error=='slow_down':
                        interval=max(interval+5,int(answer.get('interval',0)))
                    delay=interval
                    status('Waiting for approval on GitHub…')
                    continue
                if error or not answer.get('access_token'):
                    raise RuntimeError(ERRORS.get(error,'Authorization failed. Please retry.'))
                token=answer['access_token']
                expiry=int(time.time())+int(answer['expires_in']) if answer.get('expires_in') else 0
                status('Confirming your GitHub profile…')
            if stop.is_set():
                return
            profile=request('https://api.github.com/user',token=token)
            if not re.fullmatch('[a-zA-Z0-9_-]{1,100}',profile.get('login','')) or not isinstance(profile.get('id'),int):
                raise RuntimeError('Could not verify the GitHub account. Please retry.')
            if not stop.is_set():
                return dict(id=profile['login'].lower(),login=profile['login'],name=profile.get('name') or '',
                            github_id=profile['id'],expires=expiry,device=True,last=''),token
        except Retry as e:
            delay=max(interval,e.seconds)
            status(f'Network or rate limit. Retrying in {delay} seconds…')
