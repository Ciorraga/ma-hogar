"""Extractos en Excel o CSV: se leen según las columnas configuradas para cada banco."""
from __future__ import annotations
import csv, io, re, unicodedata, zipfile
from datetime import date, datetime
from decimal import Decimal

MAX_ROWS=5000
MAX_ITEMS=2000
HEADER_SEARCH=60
DATE_ORDERS=('dmy','mdy','ymd')
DECIMALS=('comma','dot')
COLUMN_KEYS=('date','value_date','concept','amount','debit','credit')

def normalize(value) -> str:
    """Comparación de cabeceras sin depender de mayúsculas, acentos ni espacios."""
    text=unicodedata.normalize('NFKD',str(value or ''))
    return ' '.join(''.join(c for c in text if not unicodedata.combining(c)).casefold().split())

def concept_key(concept: str) -> str:
    """El mismo comercio con otra referencia, fecha o tarjeta produce la misma clave."""
    return ' '.join(re.sub(r'[\W\d_]+',' ',normalize(concept)).split())

def _cell(value):
    return ' '.join(value.replace('\xa0',' ').split()) if isinstance(value,str) else ('' if value is None else value)

def _xlsx(raw):
    import openpyxl
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        if sum(i.file_size for i in z.infolist())>100_000_000:raise ValueError('El Excel es demasiado grande.')
    book=openpyxl.load_workbook(io.BytesIO(raw),read_only=True,data_only=True)
    try:
        sheet=book.worksheets[0]
        sheet.reset_dimensions()  # Algunos bancos declaran mal el tamaño de la hoja.
        rows=[]
        for line in sheet.iter_rows(values_only=True):
            if len(rows)>MAX_ROWS:break
            rows.append(list(line))
        return rows
    finally:book.close()

def _xls(raw):
    import xlrd
    book=xlrd.open_workbook(file_contents=raw)
    sheet=book.sheet_by_index(0)
    def value(cell):
        if cell.ctype==xlrd.XL_CELL_DATE:return xlrd.xldate_as_datetime(cell.value,book.datemode)
        return '' if cell.ctype in (xlrd.XL_CELL_ERROR,xlrd.XL_CELL_EMPTY,xlrd.XL_CELL_BLANK) else cell.value
    return [[value(c) for c in sheet.row(i)] for i in range(min(sheet.nrows,MAX_ROWS+1))]

def _csv(raw):
    if raw[:2] in (b'\xff\xfe',b'\xfe\xff'):text=raw.decode('utf-16')
    else:
        try:text=raw.decode('utf-8-sig')
        except UnicodeDecodeError:text=raw.decode('cp1252','replace')
    if '\x00' in text:raise ValueError('El archivo no es un Excel ni un CSV.')
    best=None
    for delimiter in (';','\t',',','|'):
        rows=[line for _,line in zip(range(MAX_ROWS+1),csv.reader(io.StringIO(text,newline=''),delimiter=delimiter))]
        widths=[len(r) for r in rows if len(r)>=3]
        if not widths:continue
        common=max(set(widths),key=widths.count)
        score=(widths.count(common),common)
        if best is None or score>best[0]:best=(score,rows)
    if best is None:raise ValueError('No se reconocen columnas en el CSV.')
    return best[1]

def read_rows(raw: bytes) -> list[list]:
    """El formato se decide por el contenido: hay bancos que ponen .xls a cualquier cosa."""
    if raw.startswith(b'%PDF-'):raise ValueError('Es un PDF. Descarga los movimientos en Excel o CSV.')
    try:
        if raw.startswith(b'PK'):rows=_xlsx(raw)
        elif raw.startswith(b'\xd0\xcf\x11\xe0'):rows=_xls(raw)
        elif raw.lstrip(b'\xef\xbb\xbf \r\n\t').startswith(b'<'):
            raise ValueError('El archivo es en realidad una página web. Ábrelo en Excel o LibreOffice y guárdalo como .xlsx o .csv.')
        else:rows=_csv(raw)
    except ValueError:raise
    except Exception as ex:raise ValueError('No se puede abrir el archivo. ¿Está dañado o protegido con contraseña?') from ex
    if len(rows)>MAX_ROWS:raise ValueError(f'El archivo supera {MAX_ROWS} filas; descarga un periodo más corto.')
    return [[_cell(v) for v in row] for row in rows]

def header_names(row) -> list[str]:
    """Nombres únicos; si una cabecera se repite, la segunda pasa a ser «Importe (2)»."""
    names=[];seen={}
    for value in row:
        name=str(value).strip()[:120]
        if name:
            key=normalize(name);seen[key]=seen.get(key,0)+1
            if seen[key]>1:name=f'{name} ({seen[key]})'
        names.append(name)
    return names

WORDS=('fecha','f.','date','concepto','descripcion','detalle','movimiento','importe','cantidad','amount','cargo','abono','debe','haber','valor','saldo','description')

def find_header(rows) -> int:
    best=(0,None)
    for i,row in enumerate(rows[:HEADER_SEARCH]):
        texts=[normalize(v) for v in row if isinstance(v,str) and v]
        hits=sum(any(w in t for w in WORDS) for t in texts if len(t)<=40)
        if len(texts)>=2 and hits>best[0]:best=(hits,i)
    if best[1] is None:raise ValueError('No se encuentra la fila con los nombres de las columnas. Indícala a mano.')
    return best[1]

def suggest(names, sample) -> dict:
    """Propuesta inicial; el usuario la confirma o corrige."""
    normal=[normalize(n) for n in names]
    def pick(*words,avoid=()):
        for word in words:
            for name,n in zip(names,normal):
                if n and word in n and not any(a in n for a in avoid):return name
        return ''
    dates=[name for name,n in zip(names,normal) if n and ('fecha' in n or 'date' in n or re.match(r'f\.? ?(valor|oper|cont)',n))]
    value=next((d for d in dates if 'valor' in normalize(d) or 'value' in normalize(d)),'')
    main=next((d for d in dates if d!=value),value)
    result={'date':main,'value_date':value if value!=main else '','concept':pick('concepto','descripcion','description','detalle','movimiento',avoid=('fecha','date')),
            'amount':pick('importe','amount','cantidad'),'debit':'','credit':'','date_order':'dmy','decimal':'comma','invert':False}
    if not result['amount']:
        result.update(debit=pick('cargo','debe','debit'),credit=pick('abono','haber','credit'))
    def values(column):
        return [str(r[names.index(column)]) for r in sample if column and names.index(column)<len(r) and isinstance(r[names.index(column)],str)]
    for text in values(result['date']):
        match=re.match(r'(\d{1,4})\D(\d{1,2})\D',text)
        if match and len(match[1])==4:result['date_order']='ymd';break
        if match and int(match[2])>12:result['date_order']='mdy';break
    amounts=values(result['amount'] or result['debit'])
    if any(re.search(r'\.\d{1,2}\D*$',a) for a in amounts) and not any(re.search(r',\d{1,2}\D*$',a) for a in amounts):result['decimal']='dot'
    return result

def inspect(raw, header_row=None) -> dict:return detect(read_rows(raw),header_row)

def detect(rows, header_row=None) -> dict:
    index=find_header(rows) if header_row is None else header_row-1
    if not 0<=index<len(rows):raise ValueError('Esa fila no existe en el archivo.')
    names=header_names(rows[index])
    if len([n for n in names if n])<2:raise ValueError('Esa fila no contiene nombres de columnas.')
    sample=[r for r in rows[index+1:] if any(v!='' for v in r)][:20]
    return {'header_row':index+1,'columns':[n for n in names if n],'suggestion':suggest(names,sample)}

def check_config(config: dict) -> None:
    columns=config['columns']
    used=[config.get(k) for k in COLUMN_KEYS if config.get(k)]
    if any(c not in columns for c in used):raise ValueError('Hay una columna seleccionada que no existe en el archivo.')
    if not config.get('date') or not config.get('concept'):raise ValueError('Indica las columnas de fecha y concepto.')
    if bool(config.get('amount'))==bool(config.get('debit') or config.get('credit')):
        raise ValueError('Indica una columna de importe, o bien las de cargo y abono, pero no ambas cosas.')
    if len(set(used))!=len(used):raise ValueError('La misma columna está asignada a dos datos distintos.')

def locate(rows, config) -> tuple[int, dict]:
    """La cabecera puede cambiar de fila o de orden: se busca por nombre."""
    needed={k:normalize(config[k]) for k in COLUMN_KEYS if config.get(k)}
    for i,row in enumerate(rows[:HEADER_SEARCH]):
        normal=[normalize(n) for n in header_names(row)]
        if all(n in normal for n in needed.values()):return i,{k:normal.index(n) for k,n in needed.items()}
    raise ValueError('El archivo no tiene las columnas configuradas: '+', '.join(config[k] for k in needed)+'.')

def matches(rows, config) -> bool:
    try:locate(rows,config);return True
    except ValueError:return False

def parse_date(value, order) -> date:
    if isinstance(value,datetime):return value.date()
    if isinstance(value,date):return value
    match=re.match(r'^(\d{1,4})[/.\-](\d{1,2})[/.\-](\d{1,4})(?:[T ].*)?$',str(value))
    if not match:raise ValueError('fecha')
    a,b,c=match.groups()
    if len(a)==4:y,m,d=a,b,c
    elif order=='ymd':y,m,d=a,b,c
    elif order=='mdy':m,d,y=a,b,c
    else:d,m,y=a,b,c
    if len(y) not in (2,4):raise ValueError('fecha')
    return date(int(y)+(2000 if len(y)==2 else 0),int(m),int(d))

def parse_cents(value, decimal) -> int:
    if isinstance(value,bool):raise ValueError('importe')
    if isinstance(value,(int,float,Decimal)):return int((Decimal(str(value))*100).to_integral_value('ROUND_HALF_UP'))
    text=re.sub(r'(?i)€|eur|\s','',str(value)).replace('−','-')
    if text.startswith('(') and text.endswith(')'):text='-'+text[1:-1]
    if text.endswith(('-','+')):text=text[-1]+text[:-1]
    thousand,point=(r'\.',',') if decimal=='comma' else (',',r'\.')
    if not re.fullmatch(rf'[+-]?(?:\d{{1,3}}(?:{thousand}\d{{3}})+|\d+)(?:{point}\d{{1,2}})?',text):raise ValueError('importe')
    text=text.replace('.','').replace(',','.') if decimal=='comma' else text.replace(',','')
    return int(Decimal(text)*100)

def parse(rows, config) -> dict:
    """Movimientos y avisos; ninguna fila con aspecto de movimiento se descarta en silencio."""
    header,at=locate(rows,config)
    # Algunos bancos ya traen su categoría: la más concreta va primero.
    labels=[(i,normalize(n)) for i,n in enumerate(header_names(rows[header])) if i not in at.values()]
    labels=[i for start in ('subcategor','categor') for i,n in labels if n.startswith(start)]
    items=[];warnings=[]
    for number,row in enumerate(rows[header+1:],header+2):
        def cell(key):return row[at[key]] if key in at and at[key]<len(row) else ''
        amounts=[cell(k) for k in ('amount','debit','credit') if k in at]
        if cell('date')=='':
            # Totales, separadores y pies de página no llevan fecha.
            if cell('concept')!='' and any(a!='' for a in amounts):warnings.append({'line':number,'message':'sin fecha'})
            continue
        try:operation=parse_date(cell('date'),config['date_order'])
        except ValueError:
            if any(a!='' for a in amounts):warnings.append({'line':number,'message':'fecha no reconocida'})
            continue
        try:
            if 'amount' in at:cents=parse_cents(cell('amount'),config['decimal'])*(-1 if config.get('invert') else 1)
            else:
                debit,credit=(abs(parse_cents(cell(k),config['decimal'])) if cell(k)!='' else 0 for k in ('debit','credit'))
                if not debit and not credit:raise ValueError('importe')
                cents=credit-debit
        except (ValueError,ArithmeticError):
            warnings.append({'line':number,'message':'importe no reconocido'});continue
        concept=str(cell('concept')).strip()[:500]
        if not concept:warnings.append({'line':number,'message':'sin concepto'});continue
        if cents==0:continue
        try:value=parse_date(cell('value_date'),config['date_order']) if cell('value_date')!='' else operation
        except ValueError:value=operation
        items.append({'operation_date':operation.isoformat(),'value_date':value.isoformat(),
                      'concept':concept,'amount_cents':cents,'source_line':number,
                      'hints':[str(row[i]) for i in labels if i<len(row) and row[i]!='']})
    if len(items)>MAX_ITEMS:raise ValueError(f'El archivo supera {MAX_ITEMS} movimientos; descarga un periodo más corto.')
    return {'items':items,'warnings':warnings}
