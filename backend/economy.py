"""Economía: movimientos de los extractos, su categoría y los totales por mes. Todo se calcula en local."""
from __future__ import annotations
import re
from collections import Counter
from .bank_files import concept_key, normalize

CATEGORIES={'supermercado':'Supermercado','restaurantes':'Bares y restaurantes','vivienda':'Vivienda',
    'suministros':'Luz, agua y gas','telefonia':'Internet y teléfono','transporte':'Coche y transporte',
    'compras':'Compras','hogar':'Casa y bricolaje','salud':'Salud y farmacia','seguros':'Seguros',
    'suscripciones':'Suscripciones','ocio':'Ocio y viajes','educacion':'Educación',
    'impuestos':'Impuestos y comisiones','efectivo':'Efectivo','transferencias':'Bizum y transferencias',
    'otros':'Sin clasificar','ingresos':'Ingresos','traspasos':'Traspasos propios'}
# Mover dinero entre cuentas propias no es ni gasto ni ingreso.
NOT_SPENDING=('ingresos','traspasos')

def _words(text):return re.compile(r'\b(?:'+text+')')

OWN=_words(r'traspaso|entre (?:mis |tus )?cuentas|transferencia interna')
INCOME=_words(r'nomina|pension\b|prestacion|desempleo|sepe\b|dividendo|abono (?:de )?intereses|liquidacion (?:de )?intereses|transferencia|transf\b|bizum|ingreso')
# Gana la primera coincidencia: lo específico va antes que lo general.
RULES=[(category,_words(pattern)) for category,pattern in (
    ('vivienda',r'hipoteca|alquiler|comunidad (?:de )?(?:propietarios|vecinos)|cdad\.? prop|c\.?p\.? calle'),
    ('transferencias',r'bizum|transferencia|transf\b'),
    ('efectivo',r'cajero|reintegro|retirada (?:de )?efectivo|disposicion (?:de )?efectivo'),
    ('suscripciones',r'netflix|spotify|hbo\b|max\.com|disney ?(?:plus|\+)|dazn|filmin|movistar plus|(?:amazon|amzn) ?prime|prime video|youtube|google (?:one|storage|play)|apple\.com|itunes|icloud|microsoft|adobe|dropbox|openai|chatgpt|claude\.ai|playstation|nintendo|xbox|twitch|audible|kindle|patreon|suscripcion'),
    ('telefonia',r'movistar|telefonica|vodafone|orange\b|yoigo|masmovil|mas movil|digi\b|digi spain|o2\b|jazztel|pepephone|lowi\b|simyo|finetwork|euskaltel|telecable|avatel'),
    ('suministros',r'iberdrola|endesa|naturgy|gas natural|repsol (?:electricidad|luz|comercializadora)|totalenergies|total energies|holaluz|octopus|curenergia|energia xxi|baser|plenitude|eni plenitude|edp\b|canal (?:de )?isabel|aqualia|aguas (?:de|del)|agbar|electricidad|recibo (?:de )?(?:la )?(?:luz|gas|agua)\b|butano'),
    ('salud',r'farmacia|fcia\b|parafarmacia|clinica|dental|dentista|odontolog|hospital|sanitas|adeslas|dkv\b|quironsalud|optica|general optica|alain afflelou|fisioterap|psicolog|veterinari|laboratorio|medic[oa]'),
    ('seguros',r'seguros?\b|mapfre|axa\b|allianz|generali|mutua|linea directa|santa ?lucia|ocaso\b|catalana occidente|reale\b|zurich|pelayo|verti\b|genesis|asisa|caser\b'),
    ('transporte',r'gasoliner|estacion (?:de )?servicio|e\.s\. |repsol|cepsa|moeve|galp\b|shell\b|bp\b|petroprix|ballenoil|plenoil|petronor|avia\b|carburante|parking|aparcamiento|telpark|empark|saba\b|easypark|elparking|autopista|peaje|via-?t\b|renfe|cercanias|metro\b|emt\b|tmb\b|consorcio (?:regional )?(?:de )?transp|alsa\b|avanza\b|ouigo|iryo|taxi|cabify|uber\b(?! ?eats)|bolt\b|free ?now|blablacar|taller|norauto|midas\b|feu vert|itv\b|neumatic'),
    ('restaurantes',r'restaurante|rest\b|bar\b|cafe\b|cafeteria|cerveceria|taberna|pizz|burger|mcdonald|kfc\b|telepizza|domino|foster|vips\b|ginos|100 montaditos|montaditos|starbucks|glovo|just ?eat|uber ?eats|kebab|sushi|asador|meson\b|marisqueria|churreria|heladeria|panaderia|pasteleria|rodilla|granier|goiko|tapas|gastro'),
    ('supermercado',r'mercadona|carrefour|lidl|aldi\b|alcampo|auchan|ahorra ?mas|supeco|eroski|consum\b|hipercor|supercor|bonpreu|esclat|gadis|froiz|coviran|spar\b|condis|caprabo|bm supermercado|la despensa|(?:pago|compra|recibo) (?:en |tarjeta )?dia\b|dia retail|tiendas? dia|costco|makro|supermercado|super\b|fruteria|carniceria|pescaderia|alimentacion|hiper\b'),
    ('hogar',r'ikea|leroy|bricomart|obramat|bricor|brico|ferreteria|conforama|jysk|maisons? du monde|zara home|muebles|viveros?\b|floristeria|limpieza'),
    ('ocio',r'booking|airbnb|hotel|hostal|ryanair|vueling|iberia\b|air europa|easyjet|edreams|logitravel|viajes|cine|cinesa|yelmo|teatro|museo|entradas|ticketmaster|fever\b|steam\b|gimnasio|gym\b|basic-?fit|altafit|padel|piscina|parque (?:warner|de atracciones)|loteria|apuestas'),
    ('educacion',r'colegio|escuela|guarderia|universidad|academia|instituto|ampa\b|udemy|coursera|matricula|libreria|papeleria'),
    ('impuestos',r'aeat|agencia tributaria|hacienda|ayuntamiento|ayto\b|tribut|impuesto|ibi\b|ivtm|tasas?\b|seguridad social|tgss|dgt\b|multa|sancion|comision|intereses|cuota (?:de )?(?:tarjeta|mantenimiento)|mantenimiento (?:de )?cuenta'),
    ('compras',r'amazon|amzn|aliexpress|temu\b|shein|ebay|wallapop|vinted|miravia|el corte ingles|corte ingles|zara\b|mango\b|h&m|hm\b|primark|pull ?& ?bear|bershka|stradivarius|massimo dutti|lefties|kiabi|c&a|cortefiel|springfield|zalando|decathlon|sprinter|jd sports|nike|adidas|mediamarkt|media markt|pccomponentes|pc componentes|fnac|apple store|worten|action\b|tedi\b|sephora|druni|primor|douglas|juguet|toys|peluquer|estetica'))]
# Nombres de categoría que traen los propios bancos en el archivo.
HINTS=[(category,re.compile(pattern)) for category,pattern in (
    ('traspasos',r'traspaso|entre cuentas'),('ingresos',r'nomina|ingreso|prestacion|pension'),
    ('supermercado',r'supermercado|alimentacion'),('restaurantes',r'restaura|\bbares\b|cafeter'),
    ('vivienda',r'hipoteca|alquiler|comunidad|vivienda'),('suministros',r'\bluz\b|\bgas\b|\bagua\b|electricidad|suministro|energia'),
    ('telefonia',r'telefon|internet|movil'),('transporte',r'gasolin|combustible|parking|garaje|transporte|vehiculo|peaje|taxi|coche'),
    ('hogar',r'\bhogar\b|decoracion|mueble|bricolaje'),('salud',r'salud|farmacia|medic|dentista|optica'),('seguros',r'seguro'),
    ('suscripciones',r'suscripcion'),('ocio',r'\bocio\b|viaje|cine|deporte|hotel|espectaculo'),('educacion',r'educacion|colegio|estudio|libro'),
    ('impuestos',r'impuesto|tribut|comision|\btasas?\b|multa'),('efectivo',r'cajero|efectivo'),('transferencias',r'bizum|transferencia'),
    ('compras',r'compras|ropa|electronica|belleza|regalo|amazon'))]
# El mismo texto sirve para gastos muy distintos: corregir uno no dice nada de los demás.
GENERIC=_words(r'bizum|transferencia|transf\b|cajero|reintegro|efectivo')

def hint_category(hints):
    """Solo se acepta si la etiqueta del banco apunta a una única categoría."""
    for hint in hints:
        found={category for category,pattern in HINTS if pattern.search(normalize(hint))}
        if len(found)==1:return found.pop()
    return None

def classify(concept,amount_cents,hints=(),rules=None):
    """Orden: lo que ha corregido el usuario, comercio conocido y, por último, la categoría del banco."""
    learned=(rules or {}).get((concept_key(concept),1 if amount_cents>0 else -1))
    if learned:return learned
    text=normalize(concept);hint=hint_category(hints)
    if OWN.search(text) or hint=='traspasos':return 'traspasos'
    known=next((category for category,pattern in RULES if pattern.search(text)),None)
    # Un abono de un comercio es una devolución y resta de su categoría; el resto son ingresos.
    if amount_cents>0:return known if known and not INCOME.search(text) else 'ingresos'
    return known or (hint if hint and hint!='ingresos' else None) or 'otros'

def load_rules(db):return {(r['key'],r['sign']):r['category'] for r in db.execute('SELECT * FROM category_rules')}

def import_items(db,user_id,filename,bank,items):
    """Guarda solo lo nuevo: los extractos que se solapan no duplican movimientos."""
    db.execute('BEGIN IMMEDIATE')
    rules=load_rules(db)
    days=[x['operation_date'] for x in items]
    known=Counter((r['day'],r['concept'],r['amount_cents']) for r in db.execute('SELECT day,concept,amount_cents FROM movements WHERE day BETWEEN ? AND ?',(min(days),max(days))))
    new=[]
    for x in items:
        same=(x['operation_date'],x['concept'],x['amount_cents'])
        # Dos cargos idénticos el mismo día son válidos: cada uno guardado descarta solo uno del archivo.
        if known[same]>0:known[same]-=1
        else:new.append(same+(classify(x['concept'],x['amount_cents'],x.get('hints',()),rules),))
    if new:
        statement=db.execute('INSERT INTO statements(filename,bank,created_by) VALUES(?,?,?)',(filename,bank,user_id)).lastrowid
        db.executemany('INSERT INTO movements(statement_id,day,concept,amount_cents,category) VALUES(?,?,?,?,?)',[(statement,)+x for x in new])
    return {'imported':len(new),'repeated':len(items)-len(new),'unclassified':sum(x[3]=='otros' for x in new),'from':min(days),'to':max(days)}

def set_category(db,movement,category,scope):
    """Cambia un movimiento y, si procede, los del mismo comercio. Pregunta antes de pisar otra clasificación."""
    key=concept_key(movement['concept']);sign=1 if movement['amount_cents']>0 else -1
    generic=not key or bool(GENERIC.search(normalize(movement['concept'])))
    similar=[] if generic else [r for r in db.execute('SELECT id,concept,category FROM movements WHERE id!=? AND category!=? AND amount_cents*?>0',(movement['id'],category,sign)) if concept_key(r['concept'])==key]
    if scope is None and any(r['category']!='otros' for r in similar):return {'ask':len(similar)}
    everyone=scope!='one' and not generic
    changed=[movement['id']]+([r['id'] for r in similar] if everyone else [])
    db.executemany('UPDATE movements SET category=? WHERE id=?',[(category,i) for i in changed])
    if everyone:db.execute('INSERT INTO category_rules(key,sign,category) VALUES(?,?,?) ON CONFLICT(key,sign) DO UPDATE SET category=excluded.category',(key,sign,category))
    return {'changed':len(changed),'remembered':everyone}

def _shift(month,step):
    index=int(month[:4])*12+int(month[5:])-1+step
    return f'{index//12:04d}-{index%12+1:02d}'

def overview(db,month=None):
    """Totales de cada mes por categoría (gasto en positivo) y el detalle del mes elegido o del último con datos."""
    totals={}
    for r in db.execute('SELECT substr(day,1,7) month,category,SUM(amount_cents) cents FROM movements GROUP BY 1,2'):
        totals.setdefault(r['month'],{})[r['category']]=r['cents'] if r['category']=='ingresos' else -r['cents']
    months=[]
    if totals:
        current=min(totals)
        while current<=max(totals):
            months.append({'month':current,'categories':totals.get(current,{})});current=_shift(current,1)
    if month not in [m['month'] for m in months]:month=max(totals) if totals else None
    detail=lambda m:[dict(r) for r in db.execute('SELECT id,day,concept,amount_cents,category FROM movements WHERE substr(day,1,7)=? ORDER BY day DESC,id',(m,))]
    return {'categories':[{'id':k,'name':v} for k,v in CATEGORIES.items()],'months':months,'month':month,
            'movements':detail(month) if month else [],
            'previous':[{k:r[k] for k in ('day','amount_cents','category')} for r in detail(_shift(month,-1))] if month else [],
            'statements':[dict(r) for r in db.execute('SELECT s.id,s.filename,s.bank,s.created_at,COUNT(*) count,MIN(m.day) first,MAX(m.day) last FROM statements s JOIN movements m ON m.statement_id=s.id GROUP BY s.id ORDER BY s.id DESC')]}
