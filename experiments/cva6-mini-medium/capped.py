"""One fixed input file. No external dependencies. Ledger uses 1e-10 USD units."""
import concurrent.futures, datetime, email.utils, hashlib, json, os, random, re, sys, time
from pathlib import Path
import urllib.error, urllib.request

MODEL='gpt-5.4-mini-2026-03-17'
EFFORT='medium'
MAX_OUT=8192
TIER='flex'
# USD 0.375 / 0.0375 / 2.25 per million input, cached input, output.
def price(i,c,o):return (i-c)*3750+c*375+o*22500
LIMIT=24500000000
EXPECTED='727952e1ea31c9fa53dcc83e7adf6667774a30229fde46b09278beb3312e5b7d'
N=156

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs):return None
class Stop(Exception):pass

def delay(err,n):
    if err.headers.get('x-should-retry')=='false':return None
    h=err.headers.get('retry-after-ms','')
    try:return max(float(h)/1000,1)
    except ValueError:pass
    h=err.headers.get('retry-after','')
    try:return max(float(h),1)
    except ValueError:pass
    if h:
        try:return max(email.utils.parsedate_to_datetime(h).timestamp()-time.time(),1)
        except Exception:pass
    return 17*(2**n)+random.uniform(1,10)

def query(i,item,key):
    case,arm,msg,bound=item
    body=json.dumps(dict(model=MODEL,store=False,input=msg,reasoning={'effort':EFFORT},
                         max_output_tokens=MAX_OUT,service_tier=TIER)).encode()
    client=urllib.request.build_opener(NoRedirect())
    req=urllib.request.Request('https://api.openai.com/v1/responses',data=body,
                      headers={'Content-Type':'application/json','Authorization':'Bearer '+key})
    deadline=time.monotonic()+660
    for attempt in range(4):
        try:
            with client.open(req,timeout=560) as response:
                obj=json.load(response)
            break
        except urllib.error.HTTPError as err:
            if err.code==429 and attempt<3:
                wait=delay(err,attempt)
                if wait and time.monotonic()+wait+10<deadline:
                    print('THROTTLED',i,attempt,flush=True)
                    time.sleep(wait)
                    continue
            raise Stop(f'OpenAI HTTP {err.code} at item {i}')
    if obj.get('model')!=MODEL or obj.get('service_tier')!=TIER or (obj.get('reasoning') or {}).get('effort')!=EFFORT:
        raise Stop('Unexpected model, tier or effort')
    usage=obj['usage']
    vals=[usage['input_tokens'],usage['output_tokens'],usage['total_tokens'],
           usage['input_tokens_details']['cached_tokens'],usage['output_tokens_details']['reasoning_tokens']]
    if not all(type(v) is int and 0<=v<=100000 for v in vals):raise Stop('Unexpected usage')
    it,ot,tt,ct,rt=vals
    if it+ot!=tt or it>bound or ot>MAX_OUT or ct>it or rt>ot:raise Stop('Counter out of range')
    status=obj.get('status')
    if status=='incomplete' and (obj.get('incomplete_details') or {}).get('reason')=='max_output_tokens':
        status='limit'
    elif status!='completed':raise Stop('Unexpected status')
    text='\n'.join(part['text'] for x in obj['output'] if x['type']=='message'
                   for part in x['content'] if part['type']=='output_text').strip()
    answer=None
    if status=='completed' and re.fullmatch(r'\[\s*-?[0-9]{1,12}(?:\s*,\s*-?[0-9]{1,12}){0,31}\s*\]',text):
        try:answer=json.loads(text)
        except ValueError:pass
    if status=='completed' and answer is None:status='format'
    return [EFFORT,case,arm,answer,*vals,status]

def run(end):
    src=Path('factors.json').read_bytes()
    if hashlib.sha256(src).hexdigest()!=EXPECTED:raise Stop('Wrong prompt file')
    items=json.loads(src)
    if len(items)!=N or not 1<=end<=N:raise Stop('Wrong batch size')
    key=os.environ.pop('OPENAI_API_KEY','').strip()
    if not key:raise Stop('Missing key')
    ledger=Path('usage.jsonl')
    paid=0
    start=0
    if ledger.exists():
        for l in ledger.read_text().splitlines():
            r=json.loads(l)
            if r[1:3]!=items[start][:2]:raise Stop('Wrong ledger order')
            paid+=price(r[4],r[7],r[5])
            start+=1
    if not start:print('VERSION',MODEL,EFFORT,TIER,flush=True)
    with ledger.open('a') as log, concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        running={}
        reserve=0
        pos=start
        stop=None
        while pos<end or running:
            while not stop and pos<end and len(running)<(1 if start==0 else 4):
                hold=price(items[pos][3],0,MAX_OUT)
                if paid+reserve+hold>LIMIT:break
                running[pool.submit(query,pos+1,items[pos],key)]=(pos,hold)
                reserve+=hold
                pos+=1
                if start>0:time.sleep(0.55)
            if not running:
                if stop:break
                print('BUDGET_STOP',pos,paid,flush=True)
                break
            done,_=concurrent.futures.wait(running,return_when=concurrent.futures.FIRST_COMPLETED)
            for future in done:
                idx,hold=running.pop(future)
                try:r=future.result()
                except Stop as e:
                    stop=str(e)
                    continue
                except Exception:
                    stop='Transport or validation failure'
                    continue
                paid+=price(r[4],r[7],r[5])
                reserve-=hold
                print('PAIR_RESULT',json.dumps(r),flush=True)
                print(json.dumps(r),file=log,flush=True)
                start+=1
        if stop:raise Stop(stop)
    # Store in request order for the next step. No answer drives selection.
    order={tuple(x[:2]):i for i,x in enumerate(items)}
    rows=sorted((json.loads(l) for l in ledger.read_text().splitlines()),key=lambda r:order[tuple(r[1:3])])
    ledger.write_text(''.join(json.dumps(r)+'\n' for r in rows))
    print('BUDGET_USED',len(rows),paid,flush=True)
if __name__=='__main__':
    try:run(int(sys.argv[1]))
    except Stop as e:sys.exit(str(e))
    except Exception:sys.exit('Processing failed. No retry.')
