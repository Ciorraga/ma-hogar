"""Bancos configurables: lectura de Excel/CSV por columnas. Datos ficticios."""
import base64, io
from datetime import datetime
import openpyxl, pytest, xlwt
from fastapi.testclient import TestClient
from backend import bank_files as bf, core, main

ROWS=[['Movimientos de la cuenta'],[],['F. VALOR','CATEGORÍA','DESCRIPCIÓN','IMPORTE (€)','SALDO (€)'],
      [datetime(2026,12,1),'Compras','Pago en SUPER EJEMPLO 1234',-25.4,974.6],
      [datetime(2026,12,1),'Compras','Pago en SUPER EJEMPLO 1234',-25.4,949.2],
      [datetime(2026,12,3),'Ingresos','Nómina EMPRESA',1500,2449.2],
      ['','','Total',1449.2,'']]

def xlsx(rows):
    book=openpyxl.Workbook()
    for r in rows:book.active.append(r)
    out=io.BytesIO();book.save(out);return out.getvalue()

def xls(rows):
    book=xlwt.Workbook();sheet=book.add_sheet('a');style=xlwt.easyxf(num_format_str='DD/MM/YYYY')
    for i,r in enumerate(rows):
        for j,v in enumerate(r):sheet.write(i,j,v,style) if isinstance(v,datetime) else sheet.write(i,j,v)
    out=io.BytesIO();book.save(out);return out.getvalue()

def config(raw,**changes):
    found=bf.inspect(raw);return {**found['suggestion'],'columns':found['columns'],**changes}

@pytest.mark.parametrize('build',[xlsx,xls])
def test_excel_is_detected_and_read(build):
    raw=build(ROWS);found=bf.inspect(raw)
    assert found['header_row']==3
    assert (found['suggestion']['date'],found['suggestion']['concept'],found['suggestion']['amount'])==('F. VALOR','DESCRIPCIÓN','IMPORTE (€)')
    result=bf.parse(bf.read_rows(raw),config(raw))
    assert [(x['operation_date'],x['amount_cents']) for x in result['items']]==[('2026-12-01',-2540),('2026-12-01',-2540),('2026-12-03',150000)]
    assert [w['line'] for w in result['warnings']]==[7]

def test_csv_with_debit_credit_other_encoding_and_moved_columns():
    raw='Fecha operación;Fecha valor;Concepto;Cargo;Abono\n31/12/2026;02/01/2027;Café;1.234,56;\n30/12/2026;30/12/2026;Devolución;;10,00\n'.encode('cp1252')
    cfg=config(raw)
    assert (cfg['date'],cfg['value_date'],cfg['debit'],cfg['credit'])==('Fecha operación','Fecha valor','Cargo','Abono')
    items=bf.parse(bf.read_rows(raw),cfg)['items']
    assert [(x['concept'],x['amount_cents'],x['value_date']) for x in items]==[('Café',-123456,'2027-01-02'),('Devolución',1000,'2026-12-30')]
    moved='Mi banco\nABONO;concepto;CARGO;fecha valor;FECHA OPERACION\n;Luz;5,00;01/12/2026;01/12/2026\n'.encode()
    assert bf.parse(bf.read_rows(moved),cfg)['items'][0]['amount_cents']==-500

def test_english_csv_formats_are_suggested():
    raw=b'Date,Description,Amount\n12/31/2026,"Shop, one","-1,234.50"\n'
    cfg=config(raw)
    assert (cfg['date_order'],cfg['decimal'])==('mdy','dot')
    item=bf.parse(bf.read_rows(raw),cfg)['items'][0]
    assert (item['operation_date'],item['amount_cents'],item['concept'])==('2026-12-31',-123450,'Shop, one')

def test_unreadable_rows_are_reported_not_dropped():
    raw='Fecha;Concepto;Importe\n01/12/2026;A;1.5\n32/12/2026;B;-1,00\n03/12/2026;C;-1,00\n'.encode()
    result=bf.parse(bf.read_rows(raw),config(raw,decimal='comma'))
    assert [x['concept'] for x in result['items']]==['C']
    assert [w['line'] for w in result['warnings']]==[2,3]

@pytest.mark.parametrize('text,decimal,cents',[('-1.234,56 €','comma',-123456),('−5,1','comma',-510),('(7,00)','comma',-700),('3,00-','comma',-300),('1,234.5','dot',123450),('1234','comma',123400)])
def test_amount_formats(text,decimal,cents):
    assert bf.parse_cents(text,decimal)==cents

@pytest.mark.parametrize('raw',[b'%PDF-1.4 x',b'<html><table></table></html>',b'PK\x03\x04roto',b'hola',b''])
def test_unsupported_files_fail_clearly(raw):
    with pytest.raises(ValueError):bf.inspect(raw)

@pytest.fixture
def client(tmp_path,monkeypatch):
    monkeypatch.setattr(core,'DB',tmp_path/'hogar.sqlite3');monkeypatch.setattr(core,'DATA_DIR',tmp_path)
    monkeypatch.setattr(main.backups,'BACKUP_DIR',tmp_path);(tmp_path/'uploads').mkdir()
    with TestClient(main.app) as c:
        c.post('/api/auth/setup',json={'username':'demo','display_name':'Demo','password':'Password-demo-123'});yield c

b64=lambda raw:base64.b64encode(raw).decode()

def add_bank(client,raw,name='ING'):
    return client.post('/api/bank/profiles',json={'name':name,'config':config(raw)})

def send(client,raw,name='extracto.xlsx'):
    return client.post('/api/economy/statements',json={'filename':name,'file_base64':b64(raw)})

def test_configured_bank_is_used(client):
    raw=xlsx(ROWS)
    assert add_bank(client,raw).status_code==200
    assert add_bank(client,raw,'ing').status_code==409
    result=send(client,raw).json()
    assert (result['imported'],len(result['warnings']))==(3,1)
    assert client.get('/api/economy').json()['statements'][0]['bank']=='ING'

def test_profiles_validation_edit_and_ambiguity(client):
    raw=xlsx(ROWS);good=config(raw)
    for bad in ({'date':''},{'amount':''},{'concept':'No existe'},{'debit':'SALDO (€)'},{'concept':'F. VALOR'}):
        assert client.post('/api/bank/profiles',json={'name':'X1','config':{**good,**bad}}).status_code==400,bad
    first=add_bank(client,raw).json()['id'];second=client.post('/api/bank/profiles',json={'name':'Otro','config':{**good,'invert':True}}).json()['id']
    assert 'Varios bancos' in send(client,raw).json()['detail']
    assert client.put(f'/api/bank/profiles/{first}',json={'name':'ING 2','config':{**good,'invert':True}}).status_code==200
    assert client.delete(f'/api/bank/profiles/{second}').status_code==200
    assert send(client,raw).json()['imported']==3 and client.get('/api/economy').json()['movements'][-1]['amount_cents']==2540
