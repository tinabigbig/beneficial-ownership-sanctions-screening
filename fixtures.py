"""All entries are fictional; not real sanctions designations."""
TARGETS=[
 dict(id='T01',name='Marina Velkova',aliases=['Марина Велкова','Marina Velkova'],birth_dates=['1980-04-12']),
 dict(id='T02',name='Arun Devkar',aliases=['A Devkar'],birth_dates=['1972-11']),
 dict(id='T03',name='Lucía Monteverde',aliases=['Lucia Monteverde'],birth_dates=['1987-06-02']),
 dict(id='T04',name='Jin Luo',aliases=['Luo Jin','罗晋'],birth_dates=[]),
 dict(id='T05',name='Nabil Farouqi',aliases=['Nabeel Farouqi'],birth_dates=['1965']),
 dict(id='T06',name='Elena Sorvino',aliases=['E Sorvino'],birth_dates=['1991-09'])]
CASES=[
 dict(name='Marina Velkova',dob='1980-04',true_id='T01'),dict(name='Марина Велкова',dob=None,true_id='T01'),
 dict(name='Marina Velkva',dob='1980',true_id='T01'),dict(name='Arun Devkar',dob='1972-11',true_id='T02'),
 dict(name='A Devkar',dob=None,true_id='T02'),dict(name='Arun Dvkr',dob=None,true_id='T02'),
 dict(name='Lucia Monteverde',dob='1987-06',true_id='T03'),dict(name='Monteverde Lucia',dob=None,true_id='T03'),
 dict(name='Luo Jin',dob=None,true_id='T04'),dict(name='罗晋',dob=None,true_id='T04'),
 dict(name='Nabeel Farouqi',dob='1965',true_id='T05'),dict(name='Nabil Farqi',dob=None,true_id='T05'),
 dict(name='E Sorvino',dob=None,true_id='T06'),dict(name='Elena Sorvino',dob='1991-09',true_id='T06'),
 dict(name='Marina Velkova',dob='1990-04',true_id=None),dict(name='Arun Devkar',dob='1972-12',true_id=None),
 dict(name='Lucia Monteverde',dob=None,true_id=None),dict(name='Jin Luo',dob='1995',true_id=None),
 dict(name='Nabil Farouqi',dob='1985',true_id=None),dict(name='Elena Sorvino',dob='1991-08',true_id=None),
 dict(name='Marie Velkov',dob=None,true_id=None),dict(name='Arun Devar',dob=None,true_id=None),
 dict(name='Lucia Montverde',dob='1970',true_id=None),dict(name='Nabil Farook',dob=None,true_id=None),
 dict(name='Oscar Belen',dob='1982',true_id=None),dict(name='Nora Whitlock',dob=None,true_id=None),
 dict(name='Anya Redwood',dob=None,true_id=None),dict(name='Thomas Wexford',dob='1990',true_id=None)]
def company(parent):return dict(kind='company',parent=parent,control=['ownership-of-shares-50-to-75-percent'])
def person(name,dob=None):return dict(kind='person',name=name,dob=dob,control=['ownership-of-shares-25-to-50-percent'])
EDGES={'A':[company('B')],'B':[person('Marina Velkova','1980-04')], 'C':[company('D')], 'D':[company('C')], 'E':[company('MISSING')], 'F':[person('Jin Luo'),dict(kind='unresolved',reason='protected_record')], 'G':[company('B'),company('H')],'H':[company('B')], 'I':[dict(kind='unresolved',reason='unresolved_corporate_jurisdiction_or_id')]}
ROOTS=['A','C','E','F','G','I']
