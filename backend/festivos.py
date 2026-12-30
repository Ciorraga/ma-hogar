"""National/autonomous Spanish holidays plus optional manually configured local dates."""
from __future__ import annotations
from datetime import date
import holidays
from .core import connect

REGIONS={'AN':'Andalucía','AR':'Aragón','AS':'Asturias','IB':'Baleares','CN':'Canarias',
         'CB':'Cantabria','CL':'Castilla y León','CM':'Castilla-La Mancha','CT':'Cataluña',
         'VC':'Comunitat Valenciana','EX':'Extremadura','GA':'Galicia','MD':'Comunidad de Madrid',
         'MC':'Región de Murcia','NC':'Navarra','PV':'País Vasco','RI':'La Rioja',
         'CE':'Ceuta','ML':'Melilla'}

def cfg():
    with connect() as db:
        rows=dict(db.execute("SELECT key,value FROM settings WHERE key IN ('holiday_region','holiday_city','holidays_enabled')"))
        return {'region':rows.get('holiday_region','MD'), 'city':rows.get('holiday_city',''),
                'enabled':rows.get('holidays_enabled','1')=='1'}

def events(years):
    if not cfg()['enabled']:return []
    region=cfg()['region']
    try: base=holidays.country_holidays('ES',subdiv=region,years=list(years),language='es')
    except (KeyError,ValueError):base=holidays.country_holidays('ES',years=list(years),language='es')
    unique={}
    for d,title in base.items():
        if d.year in years:unique[d.isoformat()]={'title':'Festivo · '+str(title),'start':d.isoformat(),
            'end':d.isoformat(),'all_day':True,'location':'','calendar':'Festivos','color':'#ea9c35','holiday':True}
    with connect() as db:
        local=db.execute('SELECT date,name FROM local_holidays').fetchall()
    for d,title in local:
        if int(d[:4]) in years:unique[d]={'title':'Festivo local · '+title,'start':d,'end':d,
            'all_day':True,'location':'','calendar':'Festivos locales','color':'#e3823c','holiday':True}
    return sorted(unique.values(),key=lambda e:e['start'])
