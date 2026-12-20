"""ZedBench v1. No third-party dependencies."""
import argparse, getpass, hashlib, html, json, os, random, sqlite3, sys, time
from pathlib import Path
from urllib import request, error

ROOT = Path(__file__).resolve().parent
DATA = (ROOT/'questions.tsv').read_bytes()
QUESTIONS = [line.split('|') for line in DATA.decode().splitlines()]
assert all(len(q)==3 and all(q) for q in QUESTIONS)
assert len({q[1] for q in QUESTIONS}) == len(QUESTIONS)
VERSION = hashlib.sha256(b'v1'+DATA).hexdigest()[:12]
MODELS = {'groq':'openai/gpt-oss-20b','gemini':'gemini-3.1-flash-lite'}
URLS = {'groq':'https://api.groq.com/openai/v1/chat/completions',
        'gemini':'https://generativelanguage.googleapis.com/v1beta/openai/chat/completions'}

def connect(path):
    db = sqlite3.connect(path)
    db.row_factory = sqlite3.Row
    db.execute('''CREATE TABLE IF NOT EXISTS answers(
      version TEXT, provider TEXT, model TEXT, n INTEGER, response TEXT,
      ms INTEGER, tokens INTEGER, stamp TEXT DEFAULT CURRENT_TIMESTAMP,
      review INTEGER, PRIMARY KEY(version,provider,model,n))''')
    return db

def prompt(q):
    return q[1] if q[2].startswith('?') else q[1]+' Return only the answer, without units, punctuation at the end, or explanation.'

def fetch(provider,key,q):
    body = dict(model=MODELS[provider],messages=[dict(role='user',content=prompt(q))],
                max_tokens=1024,temperature=0)
    if provider=='groq': body['reasoning_effort']='low'
    req = request.Request(URLS[provider],json.dumps(body).encode(),
          {'Authorization':'Bearer '+key,'Content-Type':'application/json'})
    start = time.monotonic()
    with request.urlopen(req,timeout=60) as f:
        data = json.load(f)
    choice = data['choices'][0]
    answer = choice['message']['content']
    if choice.get('finish_reason')!='stop' or not isinstance(answer,str) or not answer.strip():
        raise ValueError('Incomplete answer')
    return answer.strip(),round(1000*(time.monotonic()-start)),(data.get('usage') or {}).get('total_tokens')

def rows(db):
    return db.execute('SELECT rowid,* FROM answers WHERE version=? ORDER BY provider,model,n',(VERSION,)).fetchall()

def run(db,p,limit):
    done = {r['n'] for r in rows(db) if r['provider']==p and r['model']==MODELS[p]}
    pending = [i for i in range(len(QUESTIONS)) if i not in done][:limit]
    if not pending:
        print('Complete. No calls needed.')
        return True
    key = os.getenv(p.upper()+'_API_KEY')
    if not key and sys.stdin.isatty():
        key = getpass.getpass(p+' free-tier API key (hidden): ').strip()
    if not key:
        print('Missing API key. No requests sent.')
        return False
    for j,i in enumerate(pending):
        if j:
            time.sleep(13 if p=='gemini' else 7)
        try:
            a,ms,tokens = fetch(p,key,QUESTIONS[i])
        except error.HTTPError as exc:
            print('HTTP',exc.code, {429:'Quota reached. Resume later.',401:'Check key.',403:'Check access.',404:'Check model availability.'}.get(exc.code,'Provider rejected request.'))
            return False
        except (OSError,ValueError,TypeError,KeyError,IndexError,AttributeError) as exc:
            print(type(exc).__name__, 'No usable answer. Resume later.')
            return False
        with db:
            db.execute('INSERT INTO answers(version,provider,model,n,response,ms,tokens) VALUES(?,?,?,?,?,?,?)',
                       (VERSION,p,MODELS[p],i,a,ms,tokens))
        print('Saved',i+1,'of',len(QUESTIONS),flush=True)
    return True

def score(r):
    target = QUESTIONS[r['n']][2]
    if target.startswith('?'):
        return r['review']
    return int(r['response'].strip().casefold()==target.casefold())

def review(db):
    items = [r for r in rows(db) if score(r) is None]
    random.shuffle(items)
    for r in items:
        _,q,rubric = QUESTIONS[r['n']]
        print(q, rubric[1:], ascii(r['response']),sep='\n')
        s = input('1 pass / 0 fail / Enter skip / q quit: ')
        if s=='q': break
        if s in ('1','0'):
            with db:
                db.execute('UPDATE answers SET review=? WHERE rowid=?',(int(s),r['rowid']))

def report(db,folder):
    folder.mkdir(exist_ok=True)
    esc = html.escape
    page = """<!doctype html><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1">
<title>ZedBench • Pilot</title><style>body{background:#101e24;color:#e8f1ef;font:17px/1.55 system-ui;margin:6% auto;padding:0 5%;max-width:810px;overflow-wrap:anywhere}
h1{font-size:48px;margin:0}b,small,a{color:#67dfba}section{padding:20px;background:#1a3038;border-radius:16px;margin:18px 0}summary{cursor:pointer;padding:10px 0;border-top:1px solid #40616a}strong{color:#ffb777}</style>
<small>ZAMBIA &nbsp; / &nbsp; PILOT 01</small><h1>ZedBench</h1>"""
    page += f'{len(QUESTIONS)} prompts · suite {VERSION}<p>Only fully graded runs qualify. One point per question. Small exploratory sample.</p>'
    groups = {}
    for r in rows(db):
        groups.setdefault((r['provider'],r['model']),[]).append(r)
    if not groups:
        page += '<section>No live responses recorded.</section>'
    def rank(item):
        scores = [score(r) for r in item[1]]
        return sum(scores) if len(scores)==len(QUESTIONS) and None not in scores else -1
    for (p,m),rs in sorted(groups.items(),key=rank,reverse=True):
        total = rank((None,rs))
        label = f'{total}/{len(QUESTIONS)} · {100*total/len(QUESTIONS):.1f}%' if total>=0 else 'Unranked'
        print(p,m,label,len(rs),'responses')
        page += f'<section><small>{esc(p)}</small><h2>{esc(m)}</h2><b>{label}</b><p>{len(rs)} responses · {sum(score(r) is None for r in rs)} awaiting review</p>'
        for r in rs:
            category,q,target = QUESTIONS[r['n']]
            status = {0:'Miss',1:'Pass',None:'Pending'}[score(r)]
            page += f"""<details><summary><strong>{status}</strong> · {esc(category)} / {r['n']+1}</summary>
<p>{esc(q)}</p><b>Response</b><p>{esc(r['response'])}</p><b>Reference or rubric</b><p>{esc(target.lstrip('?'))}</p>
<small>{esc(r['stamp'])} UTC · {r['ms']} ms · {r['tokens'] or 'unknown'} tokens</small></details>"""
        page += '</section>'
    tmp = folder/'index.tmp'
    tmp.write_text(page,encoding='utf8')
    tmp.replace(folder/'index.html')

if __name__=='__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('action',choices=[*MODELS,'report','review'])
    parser.add_argument('--limit',type=int,default=1,help='maximum new calls')
    args = parser.parse_args()
    if args.limit<1: parser.error('limit must be positive')
    db = connect(ROOT/'local.sqlite')
    ok = True
    try:
        if args.action=='review': review(db)
        elif args.action in MODELS: ok = run(db,args.action,args.limit)
    except KeyboardInterrupt:
        ok = False
    finally:
        report(db,ROOT/'docs')
    sys.exit(0 if ok else 1)
