import csv,json,zipfile
from datetime import date
from screening import *
from fixtures import TARGETS,CASES,EDGES

def test_name_order(): assert name_score('Luo Jin','Jin Luo')==100

def test_accents(): assert name_score('Lucía Monteverde','Lucia Monteverde')==100

def test_alias_and_missing_dob(): assert rank({'name':'Марина Велкова'},TARGETS,95)[0]['target_id']=='T01'

def test_partial_date(): assert dob_relation('1980-04',['1980-04-12'])=='compatible_month_or_day'

def test_conflict(): assert dob_relation('1980-05',['1980-04-12'])=='conflict'

def test_unknown(): assert dob_relation(None,['1980-04-12'])=='unknown'

def test_year_only(): assert dob_relation('1980',['1980-04-12'])=='compatible_year'

def test_conflict_not_auto_clear(): assert triage({'name':'Marina Velkova','dob':'1990-04'},TARGETS,80)[0]=='REVIEW_CANDIDATE'

def test_no_name(): assert triage({'name':''},TARGETS)[0]=='INSUFFICIENT_IDENTITY'

def test_no_hit(): assert triage({'name':'Nora Whitlock'},TARGETS)[0]=='NO_CANDIDATE_ABOVE_THRESHOLD'

def test_chain(): assert trace('A',EDGES)[0]['path']==('A','B')

def test_cycle(): assert trace('C',EDGES)[0]['status']=='circular_control_path'

def test_missing(): assert trace('E',EDGES)[0]['status']=='no_supplied_psc_record'

def test_protected(): assert {x['status'] for x in trace('F',EDGES)}=={'reported_person','protected_record'}

def test_diamond_not_cycle(): assert all(x['status']=='reported_person' for x in trace('G',EDGES))

def test_depth(): assert trace('A',EDGES,0)[0]['status']=='depth_limit'

def test_path_cap(): assert 'path_limit' in {x['status'] for x in trace('G',EDGES,max_paths=1)}

def test_cessation(): assert parse_psc({'company_number':'1','data':{'ceased_on':'2020-01-01'}}) is None

def test_foreign_id():
    r={'company_number':'1','data':{'kind':'corporate-entity-person-with-significant-control','identification':{'registration_number':'2','country_registered':'France'}}}
    assert parse_psc(r)['kind']=='unresolved'

def test_graph_zip(tmp_path):
    p=tmp_path/'psc.zip'
    records=[{'company_number':'1','data':{'kind':'corporate-entity-person-with-significant-control','identification':{'registration_number':'2','country_registered':'United Kingdom'}}},{'company_number':'2','data':{'kind':'individual-person-with-significant-control','name':'Fictional Person','date_of_birth':{'year':1980,'month':4}}}]
    with zipfile.ZipFile(p,'w') as z:z.writestr('psc.json','\n'.join(json.dumps(x) for x in records))
    roots,edges,counts=load_graph([p]);assert roots==['00000001'];assert trace(roots[0],edges)[0]['person']['dob']=='1980-04';assert counts['active_rows']==2

def test_sanctions_import(tmp_path):
    p=tmp_path/'s.csv';p.write_text('id,schema,name,aliases,birth_date\nT,Person,Fictional One,F One;Other,1980;1981-01\nC,Company,Fictional Co,,\n')
    x=load_sanctions(p);assert len(x)==1 and x[0]['aliases']==['F One','Other']

def test_metrics():
    r=evaluate(CASES,TARGETS);assert all(x['tp']+x['tn']+x['fp']+x['fn']==len(CASES) for x in r);assert r[0]['alerts']>=r[-1]['alerts']

def test_company_signals(tmp_path):
    p=tmp_path/'co.csv';p.write_text('CompanyNumber,IncorporationDate,RegAddress.PostCode,RegAddress.AddressLine1\n'+''.join(f'{i},01/11/2026,AA1 1AA,Unit 1\n' for i in range(1,11)))
    r=company_signals(p,['00000001','00000011'],date(2026,12,1));assert r=={'shared_address_10_plus_in_supplied_file':1,'recent_incorporation_90_days':1,'missing_company_metadata':1}
