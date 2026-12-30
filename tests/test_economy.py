"""Economía: del archivo del banco al panel. Datos ficticios."""
import base64
import pytest
from backend import economy
from test_bank_files import client

HEAD='Fecha;Concepto;Importe\n'
NOVEMBER=HEAD+'03/11/2026;Compra MERCADONA 1234;-40,00\n28/11/2026;Nomina EMPRESA SL;1.500,00\n'
DECEMBER=HEAD+"""02/12/2026;Compra MERCADONA 9876;-50,00
02/12/2026;BAR MANOLO;-2,00
02/12/2026;BAR MANOLO;-2,00
05/12/2026;Devolucion compra AMAZON;10,00
05/12/2026;Compra AMAZON;-30,00
06/12/2026;Traspaso a cuenta ahorro;-200,00
07/12/2026;XYZ RARO 55;-7,00
08/12/2026;XYZ RARO 56;-8,00
"""

def send(client,text,name='extracto.csv'):
    return client.post('/api/economy/statements',json={'filename':name,'file_base64':base64.b64encode(text.encode()).decode()})

def test_statement_fills_the_months_without_configuration(client):
    assert client.get('/api/economy').json()['months']==[]
    assert send(client,NOVEMBER).json()['imported']==2
    result=send(client,DECEMBER).json()
    assert (result['imported'],result['unclassified'],result['from'],result['to'])==(8,2,'2026-12-02','2026-12-08')
    data=client.get('/api/economy').json()
    assert [m['month'] for m in data['months']]==['2026-11','2026-12'] and data['month']=='2026-12'
    assert data['months'][1]['categories']=={'supermercado':5000,'restaurantes':400,'compras':2000,'traspasos':20000,'otros':1500}
    assert data['months'][0]['categories']=={'supermercado':4000,'ingresos':150000}
    assert len(data['previous'])==2
    assert len(client.get('/api/economy?month=2026-11').json()['movements'])==2

def test_overlapping_statements_do_not_duplicate(client):
    send(client,DECEMBER)
    more=DECEMBER+'02/12/2026;BAR MANOLO;-2,00\n09/12/2026;BAR MANOLO;-2,00\n'
    result=send(client,more).json()
    assert (result['imported'],result['repeated'])==(2,8)
    assert send(client,more).json()['imported']==0
    assert len(client.get('/api/economy').json()['statements'])==2

def test_correction_applies_to_same_shop_and_is_remembered(client):
    send(client,DECEMBER)
    moves=lambda:client.get('/api/economy').json()['movements']
    odd=[m['id'] for m in moves() if 'RARO' in m['concept']]
    change=lambda i,**body:client.put(f'/api/economy/movements/{i}',json=body).json()
    assert change(odd[0],category='ocio')=={'changed':2,'remembered':True}
    assert change(odd[0],category='hogar')=={'ask':1}
    assert change(odd[0],category='hogar',scope='one')=={'changed':1,'remembered':False}
    assert sorted(m['category'] for m in moves() if 'RARO' in m['concept'])==['hogar','ocio']
    send(client,HEAD+'20/12/2026;XYZ RARO 99;-1,00\n')
    assert next(m for m in moves() if '99' in m['concept'])['category']=='ocio'
    assert client.put(f'/api/economy/movements/{odd[0]}',json={'category':'inventada'}).status_code==400

def test_bizum_correction_stays_in_one_movement(client):
    send(client,HEAD+'01/12/2026;Bizum enviado;-5,00\n02/12/2026;Bizum enviado;-6,00\n')
    first=client.get('/api/economy').json()['movements'][0]['id']
    assert client.put(f'/api/economy/movements/{first}',json={'category':'ocio'}).json()=={'changed':1,'remembered':False}

def test_removing_a_statement_removes_its_movements(client):
    send(client,DECEMBER);statement=client.get('/api/economy').json()['statements'][0]['id']
    assert client.delete(f'/api/economy/statements/{statement}').status_code==200
    assert client.get('/api/economy').json()['months']==[]

def test_doubtful_files_are_not_saved(client):
    assert 'positivos' in send(client,HEAD+'01/12/2026;A;1,00\n02/12/2026;B;2,00\n03/12/2026;C;3,00\n').json()['detail']
    assert send(client,'uno;dos\n1;2\n').status_code==400
    assert client.get('/api/economy').json()['months']==[]

def test_requires_session(client):
    client.post('/api/auth/logout')
    assert client.get('/api/economy').status_code==401 and send(client,DECEMBER).status_code==401

@pytest.mark.parametrize('concept,cents,category',[
    ('Pago en MERCADONA MADRID',-1,'supermercado'),('Recibo IBERDROLA CLIENTES',-1,'suministros'),('NETFLIX.COM',-1,'suscripciones'),
    ('Uber Eats',-1,'restaurantes'),('UBER TRIP',-1,'transporte'),('Farmacia López',-1,'salud'),('REPSOL E.S. Norte',-1,'transporte'),
    ('Amazon Prime',-1,'suscripciones'),('AMZN Mktp',-1,'compras'),('Bizum recibido de Ana',1,'ingresos'),('Transferencia de Juan',1,'ingresos'),
    ('Transferencia entre mis cuentas',1,'traspasos'),('Devolución ZARA',1,'compras'),('Barcelona Turisme',-1,'otros'),('Pago Bardena SL',-1,'otros')])
def test_known_shops(concept,cents,category):
    assert economy.classify(concept,cents)==category

def test_bank_label_is_used_when_the_shop_is_unknown():
    assert economy.classify('LA TIENDA DE PEPE',-1,['Alimentación'])=='supermercado'
    assert economy.classify('MERCADONA',-1,['Ocio'])=='supermercado'
