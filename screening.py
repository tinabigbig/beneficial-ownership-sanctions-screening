"""Educational KYB triage prototype. No automatic adverse actions."""
from __future__ import annotations
import argparse, csv, hashlib, io, json, re, zipfile
from collections import Counter, defaultdict
from datetime import date
from pathlib import Path
from rapidfuzz import fuzz
from unidecode import unidecode

TITLES={'mr','mrs','ms','miss','dr','prof','sir','dame'}
def normalize(s):
    return ' '.join(t for t in re.findall(r'[a-z0-9]+',unidecode(s or '').lower()) if t not in TITLES)

def name_score(a,b):
    a,b=normalize(a),normalize(b)
    return max(fuzz.ratio(a,b),fuzz.token_sort_ratio(a,b)) if a and b else 0.0

def dob_relation(a, values):
    """Compare only available year/month/day precision; missing is not a conflict."""
    if not a or not values: return 'unknown'
    matches=[]
    for b in values:
        if not re.fullmatch(r'\d{4}(?:-\d{2})?(?:-\d{2})?',b): continue
        n=min(len(a),len(b))
        matches.append((a[:n]==b[:n],n))
    if not matches: return 'unknown'
    if any(ok and n>=7 for ok,n in matches): return 'compatible_month_or_day'
    if any(ok for ok,n in matches): return 'compatible_year'
    return 'conflict'

def score(person,target):
    names=[target['name'],*target.get('aliases',[])]
    raw=max((name_score(person['name'],n) for n in names),default=0)
    relation=dob_relation(person.get('dob'),target.get('birth_dates',[]))
    # Rank only. A conflict is review evidence, not an automatic clearance.
    final=max(0,min(100,raw+({'compatible_month_or_day':5,'compatible_year':2,'conflict':-20}.get(relation,0))))
    return round(final,2),round(raw,2),relation

def rank(person,targets,threshold=85):
    hits=[]
    for t in targets:
        s,n,d=score(person,t)
        if s>=threshold:
            hits.append({'target_id':t['id'],'score':s,'name_score':n,'dob_evidence':d})
    return sorted(hits,key=lambda x:(-x['score'],x['target_id']))

def triage(person, targets, threshold=85):
    if not normalize(person.get('name','')): return 'INSUFFICIENT_IDENTITY',[]
    hits=rank(person,targets,threshold)
    return ('REVIEW_CANDIDATE' if hits else 'NO_CANDIDATE_ABOVE_THRESHOLD'),hits

def evaluate(cases,targets,thresholds=(70,80,85,90,95)):
    # Query-level: any hit is an alert; target retrieval is reported separately.
    rows=[]
    for threshold in thresholds:
        c=Counter(); retrieved=top1=positives=0
        for x in cases:
            true=x.get('true_id'); positives+=bool(true)
            hits=rank(x,targets,threshold); alert=bool(hits)
            c['tp' if true and alert else 'fn' if true else 'fp' if alert else 'tn']+=1
            retrieved+=bool(true and any(h['target_id']==true for h in hits))
            top1+=bool(true and hits and hits[0]['target_id']==true)
        tp,fp,fn,tn=(c[k] for k in ('tp','fp','fn','tn'))
        rows.append(dict(threshold=threshold,tp=tp,fp=fp,fn=fn,tn=tn,
                         precision=round(tp/(tp+fp),4) if tp+fp else None,
                         recall=round(tp/(tp+fn),4) if tp+fn else None,
                         false_positive_rate=round(fp/(fp+tn),4) if fp+tn else None,
                         true_target_recall=round(retrieved/positives,4) if positives else None,
                         top1_true_target_rate=round(top1/positives,4) if positives else None,
                         alerts=tp+fp))
    return rows

def company_no(value):
    v=str(value or '').strip().upper().replace(' ','')
    if v.isdigit() and len(v)<=8: return v.zfill(8)
    return v if re.fullmatch(r'[A-Z]{2}\d{6}',v) else None

UK={'united kingdom','uk','great britain','england','wales','scotland','northern ireland','england and wales','england & wales'}
def parse_psc(obj):
    d=obj.get('data',{}); root=company_no(obj.get('company_number'))
    if not root or d.get('ceased_on') or d.get('ceased'): return None
    kind=d.get('kind',''); identity=d.get('identification') or {}; dob=d.get('date_of_birth') or {}
    date_part=str(dob['year'])+('-'+str(dob['month']).zfill(2) if dob.get('month') else '') if dob.get('year') else None
    e={'company':root,'kind':'unresolved','name':d.get('name',''),'dob':date_part,'parent':None,
       'control':d.get('natures_of_control',[]),'reason':kind or 'missing_kind'}
    if kind=='individual-person-with-significant-control':
        e['kind']='person' if normalize(e['name']) else 'unresolved'
        # Prefer structured name (avoids honorifics in free-text field).
        parts=d.get('name_elements') or {}
        e['name']=' '.join(str(parts[k]) for k in ('forename','middle_name','surname') if parts.get(k)) or e['name']
    elif kind=='corporate-entity-person-with-significant-control':
        country=(identity.get('country_registered') or '').strip().lower()
        place=(identity.get('place_registered') or '').strip().lower()
        parent=company_no(identity.get('registration_number'))
        if parent and (country in UK or (not country and place in {'companies house','companies house uk'})):
            e.update(kind='company',parent=parent,reason='registered_uk_corporate_psc')
        else: e['reason']='unresolved_corporate_jurisdiction_or_id'
    return e

def trace(root,edges,max_depth=4,max_paths=1000):
    terminals=[]; stack=[(root,(root,),())]; truncated=False
    while stack:
        if len(terminals)>=max_paths or len(stack)>max_paths:
            truncated=True; break
        node,path,control=stack.pop()
        es=edges.get(node,[])
        if not es:
            terminals.append({'status':'no_supplied_psc_record','path':path,'control':control});continue
        for e in es:
            if len(terminals)>=max_paths or len(stack)>=max_paths:
                truncated=True;break
            c=(*control,e.get('control',[]))
            if e['kind']=='person': terminals.append({'status':'reported_person','path':path,'person':e,'control':c})
            elif e['kind']!='company': terminals.append({'status':e.get('reason','unresolved'),'path':path,'control':c})
            elif e['parent'] in path: terminals.append({'status':'circular_control_path','path':(*path,e['parent']),'control':c})
            elif len(path)-1>=max_depth: terminals.append({'status':'depth_limit','path':path,'control':c})
            else: stack.append((e['parent'],(*path,e['parent']),c))
    if truncated: terminals.append({'status':'path_limit','path':(root,)})
    return terminals

def jsonlines(paths):
    def read(f):
        for line in f:
            if line.strip(): yield json.loads(line)
    for p in paths:
        if p.suffix.lower()=='.zip':
            with zipfile.ZipFile(p) as z:
                members=[n for n in z.namelist() if n.lower().endswith(('.json','.jsonl','.ndjson'))]
                if not members: raise ValueError(f'No JSONL member in {p.name}')
                for n in members:
                    with z.open(n) as f: yield from read(f)
        else:
            with p.open('rb') as f: yield from read(f)

def load_graph(paths,limit=30,max_depth=4):
    roots=[]; seen=set(); parsed=Counter()
    for row in jsonlines(paths):
        e=parse_psc(row)
        if e:
            parsed['active_rows']+=1;parsed[e['kind']]+=1
            if e['kind']=='company' and e['company'] not in seen and len(roots)<limit:
                roots.append(e['company']);seen.add(e['company'])
    if not roots: raise ValueError('No resolvable UK corporate PSC roots in supplied data')
    edges=defaultdict(list); wanted=set(roots); visited=set()
    for _ in range(max_depth+1):
        if not wanted: break
        nxt=set(); dedup=set()
        for row in jsonlines(paths):
            if company_no(row.get('company_number')) not in wanted: continue
            e=parse_psc(row)
            if e:
                key=json.dumps(e,sort_keys=True)
                if key in dedup: continue
                dedup.add(key);edges[e['company']].append(e)
                if e['kind']=='company': nxt.add(e['parent'])
        visited|=wanted;wanted=nxt-visited
    return roots,edges,dict(parsed)

def split_values(s):
    return [v.strip() for v in next(csv.reader([s or ''],delimiter=';')) if v.strip()]

def load_sanctions(path):
    targets=[]; ids=set()
    with path.open(encoding='utf-8-sig',newline='') as f:
        reader=csv.DictReader(f)
        if not {'id','schema','name','aliases','birth_date'}<=set(reader.fieldnames or []): raise ValueError('Unexpected OpenSanctions CSV schema')
        for r in reader:
            if r['schema']!='Person' or not normalize(r['name']): continue
            if not r['id'] or r['id'] in ids: raise ValueError('Missing or duplicate sanctions entity ID')
            ids.add(r['id']); targets.append(dict(id=r['id'],name=r['name'],aliases=split_values(r['aliases']),birth_dates=split_values(r['birth_date'])))
    if not targets: raise ValueError('No person records in sanctions file')
    return targets

def basic_rows(path):
    def read(f):
        r=csv.DictReader(f,skipinitialspace=True);r.fieldnames=[x.strip() for x in r.fieldnames or []]
        if not {'CompanyNumber','IncorporationDate','RegAddress.PostCode','RegAddress.AddressLine1'}<=set(r.fieldnames): raise ValueError('Unexpected company CSV schema')
        for x in r: yield x
    if path.suffix.lower()=='.zip':
        with zipfile.ZipFile(path) as z:
            for n in z.namelist():
                if n.lower().endswith('.csv'):
                    with z.open(n) as f: yield from read(io.TextIOWrapper(f,encoding='utf-8-sig',errors='strict',newline=''))
    else:
        with path.open(encoding='utf-8-sig',newline='') as f: yield from read(f)

def address_key(r):
    if not r.get('RegAddress.PostCode') or not r.get('RegAddress.AddressLine1'): return None
    return tuple(normalize(r.get(k,'')) for k in ('RegAddress.CareOf','RegAddress.POBox','RegAddress.AddressLine1','RegAddress.AddressLine2','RegAddress.PostTown','RegAddress.PostCode'))

def company_signals(path,roots,as_of):
    from datetime import datetime
    selected={}; ids=set(roots)
    for r in basic_rows(path):
        num=company_no(r.get('CompanyNumber'))
        if num in ids: selected[num]=r
    keys={address_key(r) for r in selected.values()}-{None}; counts=defaultdict(set)
    for r in basic_rows(path):
        k=address_key(r); n=company_no(r.get('CompanyNumber'))
        if k in keys and n: counts[k].add(n)
    out=Counter()
    for num in roots:
        r=selected.get(num)
        if not r: out['missing_company_metadata']+=1;continue
        k=address_key(r)
        if k is None: out['missing_address']+=1
        elif len(counts[k])>=10: out['shared_address_10_plus_in_supplied_file']+=1
        try:
            raw=r['IncorporationDate']; day=datetime.strptime(raw,'%d/%m/%Y').date() if '/' in raw else date.fromisoformat(raw)
            age=(as_of-day).days
            if age<0: out['future_incorporation_date']+=1
            elif age<=90: out['recent_incorporation_90_days']+=1
        except (ValueError,TypeError): out['invalid_or_missing_incorporation_date']+=1
    return dict(out)

def write_report(path,report):
    path.parent.mkdir(parents=True,exist_ok=True);path.write_text(json.dumps(report,indent=2)+'\n')

def sha(path):
    h=hashlib.sha256()
    with path.open('rb') as f:
        for chunk in iter(lambda:f.read(1024*1024),b''): h.update(chunk)
    return h.hexdigest()

def main():
    ap=argparse.ArgumentParser(description=__doc__);sub=ap.add_subparsers(dest='mode',required=True)
    d=sub.add_parser('demo');d.add_argument('--out',type=Path,default=Path('outputs/demo_report.json'))
    p=sub.add_parser('public');p.add_argument('--psc',nargs='+',required=True,type=Path);p.add_argument('--sanctions',required=True,type=Path);p.add_argument('--companies',type=Path);p.add_argument('--as-of',type=date.fromisoformat,required=True);p.add_argument('--roots',type=int,default=20);p.add_argument('--depth',type=int,default=3);p.add_argument('--threshold',type=float,default=85);p.add_argument('--out',type=Path,default=Path('outputs/public_summary.json'))
    a=ap.parse_args()
    if a.mode=='demo':
        from fixtures import TARGETS,CASES,EDGES,ROOTS
        counts=Counter(t['status'] for r in ROOTS for t in trace(r,EDGES))
        report={'mode':'synthetic_demo','ownership_roots':len(ROOTS),'terminal_status_counts':dict(counts),'labelled_cases':len(CASES),'threshold_evaluation':evaluate(CASES,TARGETS),'limitations':'Small synthetic scenarios, not an estimate of real-world performance.'}
    else:
        if not 1<=a.roots<=100 or not 1<=a.depth<=5 or not 0<a.threshold<=100: ap.error('roots 1–100, depth 1–5, threshold (0,100]')
        roots,edges,parsed=load_graph(a.psc,a.roots,a.depth);targets=load_sanctions(a.sanctions)
        counts=Counter(); review=Counter(); root_alerts=0
        for r in roots:
            flagged=False
            for t in trace(r,edges,a.depth):
                counts[t['status']]+=1
                if t['status']=='reported_person':
                    status,hits=triage(t['person'],targets,a.threshold); review[status]+=1;flagged|=bool(hits)
            root_alerts+=flagged
        paths=[*a.psc,a.sanctions]+([a.companies] if a.companies else [])
        report={'mode':'public_data_sample','snapshot_as_of_user_supplied':str(a.as_of),'input_files':[{'name':p.name,'sha256':sha(p)} for p in paths],'parsed_psc_counts':parsed,'roots':len(roots),'person_targets':len(targets),'threshold':a.threshold,'terminal_status_counts':dict(counts),'screening_path_counts':dict(review),'roots_with_candidate':root_alerts,'company_signals':company_signals(a.companies,roots,a.as_of) if a.companies else 'not evaluated','limitations':['Nonrandom first corporate PSC roots, supplied files only; not verified beneficial owners.','Person screening only; candidate counts are not confirmed matches. No real-world ground truth or performance claims.','No names, DOBs, addresses or individual results exported. Missing information does not clear a case.']}
    write_report(a.out,report);print(json.dumps(report,indent=2))

if __name__=='__main__': main()
