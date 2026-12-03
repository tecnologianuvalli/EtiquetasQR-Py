#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Pruebas de la hoja de etiquetas: J-5260 (la de siempre, 30 por hoja) o J-5261
(20 por hoja, 4" x 1") con el número de pila de cada pieza.

    python test_hoja.py          (también corre con pytest)

La WebApp manda las pilas por llave de etiqueta ({llave: {mesa, num}}). La llave
es un port de llaveCorteEtiqueta() de la WebApp: LLAVES son los mismos casos de
tests/etiquetas_hoja.js (`node tests/etiquetas_hoja.js --json` los imprime).
"""
import re

import qr_etiquetas as q

# [fila Pi del CSV, llave que calcula la WebApp] (el tablero del esquema es TABLERO-X)
LLAVES = [
    ['Pi;700;500;PAN-A;15;Lateral;C1;;;;G1;E1', 'Lateral|700|500|15|TABLERO-X|C1|||'],
    ['Pi;600.00;400,0;PAN-A;15.0;Repisa;;;;;G1;E1', 'Repisa|600|400|15|TABLERO-X||||'],
    ['Pi;897;396;MEL BLANCO;15; Puerta 15mm Alacena ;0.45-19-BLA;;0.45-19-BLA;1-19-BLA;ALPV-2P;Cocina 1',
     'Puerta 15mm Alacena|897|396|15|TABLERO-X|0.45-19-BLA||0.45-19-BLA|1-19-BLA'],
    ['Pi;119.50;970;MEL BLANCO;18;Techo_TI;;;;;GAR;Cocina 1', 'Techo_TI|119.5|970|18|TABLERO-X||||'],
]

PA = 'Pa;2800;2070;PAN-A;15;REF'
LAT = 'Pi;700;500;PAN-A;15;Lateral;C1;;;;G1;E1'
REP = 'Pi;600;400;PAN-A;15;Repisa;;;;;G1;E1'
# 1 esquema con 2 laterales y 1 repisa + uno repetido 11 veces con 2 repisas: 12 + 25 = 37 etiquetas
CSV = '\r\n'.join([PA, LAT, LAT, REP] + [PA, REP, REP] * 11)
LLAVE_LAT = 'Lateral|700|500|15|PAN-A|C1|||'


def items():
    return q.parsear_etiquetas_opticut(CSV)['items']


def enlaces_de(its):
    # Las laterales con QR; las repisas sin QR (como si su hoja de PB no trajera perforación).
    return {it['_grupo']: 'https://drive.google.com/file/d/LAT' for it in its if it.get('tipo_pieza') == 'Lateral'}


def con_grupo(its):
    for it in its:
        if it['tipo'] == 'pieza':
            it['_grupo'] = (it['mueble'], it['tipo_pieza'])
    return its


def leer(html):
    paginas = [len(re.findall(r'<div class="et[ "]', h)) for h in html.split('<div class="hoja"><div class="grid">')[1:]]
    pilas = re.findall(r'<div class="pila"><div class="mesa">([^<]*)</div><div class="num( n3)?">([^<]*)</div>'
                       r'(?:<div class="resto">(?:<span>[^<]*</span>)*</div>)?</div>', html)
    return paginas, [(m, n, bool(chico)) for m, chico, n in pilas]


def test_llave_igual_que_la_webapp():
    for fila, esperada in LLAVES:
        it = next(i for i in q.parsear_etiquetas_opticut('Pa;2800;2070;TABLERO-X;15;REF\r\n' + fila)['items']
                  if i['tipo'] == 'pieza')
        assert q.llave_corte(it) == esperada, (fila, q.llave_corte(it), esperada)


def test_j5260_sin_cambios():
    its = con_grupo(items())
    html = q.generar_html_etiquetas('CORTE 9', its, enlaces_de(its))
    paginas, pilas = leer(html)
    assert paginas == [30, 7], paginas
    assert pilas == [] and 'h-5261"' not in html
    assert 'J-5260 · 30 por hoja (3×10)' in html
    assert html.count('<div class="qr">') == 2
    assert html == q.generar_html_etiquetas('CORTE 9', its, enlaces_de(its), hoja='otra'), 'hoja desconocida: J-5260'


def test_j5261_veinte_por_hoja_con_pila():
    its = con_grupo(items())
    pilas = {LLAVE_LAT: {'mesa': 'ENCH. 1', 'num': '5'}}
    html = q.generar_html_etiquetas('CORTE 9', its, enlaces_de(its), hoja='J-5261', pilas=pilas)
    paginas, recuadros = leer(html)
    assert paginas == [20, 17], paginas
    assert 'class="contenido h-5261"' in html and '.h-5261 .grid{grid-template-columns:repeat(2,4in)' in html
    assert len(recuadros) == 25, len(recuadros)
    assert recuadros.count(('ENCH. 1', '5', False)) == 2, recuadros[:3]
    assert recuadros.count(('', '—', False)) == 23, 'sin pila en el mapa: «—»'
    assert html.count('<div class="et et-pieza et-qr et-pila">') == 2, 'las laterales: pila | texto | QR'
    assert html.count('<div class="et et-pieza et-pila">') == 23, 'sin QR: pila | texto, como la WebApp'
    assert 'J-5261 · 20 por hoja (2×10)' in html
    assert 'flex:0 0 17mm;width:17mm' in html, 'el QR de la J-5261 es de 17 mm'


def test_j5261_sin_qr_igual_que_la_webapp():
    its = con_grupo(items())
    html = q.generar_html_etiquetas('CORTE 9', its, {}, hoja='J-5261', pilas={LLAVE_LAT: {'mesa': 'ENCH. 1', 'num': '5'}})
    lat = re.search(r'<div class="et et-pieza et-pila">.*?</div></div></div>', html).group(0)
    assert lat.startswith('<div class="et et-pieza et-pila"><div class="pila"><div class="mesa">ENCH. 1</div>'
                          '<div class="num">5</div></div><div class="txt"><div class="l fuerte">CORTE 9</div>'), lat


def test_j5261_con_ruta_como_la_webapp():
    # Diseño A: arriba la primera estación, el número y debajo el resto de la ruta.
    its = con_grupo(items())
    ruta = ['ENCH. 1 ×2', 'ENCH. 2', 'TAL.']
    html = q.generar_html_etiquetas('CORTE 9', its, enlaces_de(its), hoja='J-5261',
                                    pilas={LLAVE_LAT: {'mesa': 'ENCH. 1', 'num': '5', 'ruta': ruta}})
    caja = ('<div class="pila"><div class="mesa">ENCH. 1 ×2</div><div class="num">5</div>'
            '<div class="resto"><span>› ENCH. 2</span><span>› TAL.</span></div></div>')
    assert html.count(caja) == 2, 'los 2 laterales, con el mismo HTML que la WebApp'
    assert '.pila{flex:0 0 24mm;' in html, 'recuadro de 24 mm'
    assert re.search(r'\.pila \.mesa\{[^}]*font-size:8pt', html) and re.search(r'\.pila \.resto\{[^}]*font-size:7pt', html)
    sin_ruta = q.generar_html_etiquetas('CORTE 9', its, {}, hoja='J-5261', pilas={LLAVE_LAT: {'mesa': 'ENCH. 1', 'num': '5'}})
    assert ('<div class="pila"><div class="mesa">ENCH. 1</div><div class="num">5</div></div>') in sin_ruta, 'sin ruta: la mesa, como antes'


def test_numero_de_tres_cifras_mas_chico():
    its = con_grupo(items())
    html = q.generar_html_etiquetas('CORTE 9', its, {}, hoja='J-5261', pilas={LLAVE_LAT: {'mesa': 'ENCH. 1', 'num': '105'}})
    assert ('ENCH. 1', '105', True) in leer(html)[1]


def test_la_j5261_deja_mas_ancho_al_texto():
    largo = 'ALRIN-1P-NORM-DER-91-70-30-F15MM'
    it = dict(tipo='pieza', proyecto='Cocina 1 DEPA 1', material='LEGNOLAM - SAVANNA CENIZA - 15MM', mueble=largo,
              tipo_pieza='Puerta 15mm Alacena', medidas='[897.00] × [396.00]', largo='897', ancho='396', espesor='15',
              panelSKU='X', cantos=['', '', '', ''], esquema=1, repeticion=1, _grupo=(largo, 'Puerta 15mm Alacena'))
    enl = {it['_grupo']: 'https://x'}
    hoy = q.generar_html_etiquetas('C', [dict(it)], enl)
    nueva = q.generar_html_etiquetas('C', [dict(it)], enl, hoja='J-5261', pilas={})
    # Con el recuadro de pila y ruta (24 mm) el mueble largo también se achica en la
    # J-5261, pero menos que en la J-5260.
    tam = lambda html: float((re.search(r'class="l mueble" style="font-size:([\d.]+)pt', html) or [0, 8.5])[1])
    assert tam(hoy) < 8.5, 'en la J-5260 el mueble largo se achica'
    assert tam(nueva) > tam(hoy), (tam(nueva), tam(hoy))


def test_procesar_pasa_la_hoja_y_las_pilas():
    assert q.HOJAS['J-5261']['por_hoja'] == 20 and q.HOJAS['J-5260']['por_hoja'] == 30
    assert q.hoja_etiquetas('J-5261') == 'J-5261' and q.hoja_etiquetas(None) == 'J-5260' and q.hoja_etiquetas('x') == 'J-5260'


def _llamar_etiquetas(campos):
    """POST /etiquetas sin red: arma el multipart y llama al endpoint con qr.procesar simulado."""
    import asyncio
    from starlette.requests import Request
    import app as api

    frontera = 'XXfronteraXX'
    partes = [('pdf_pb', 'pb.pdf', b'%PDF-1.4 prueba'), ('csv_etiquetas', 'etiquetas.csv', CSV.encode())]
    cuerpo = b''
    for nombre, archivo, datos in partes:
        cuerpo += (f'--{frontera}\r\nContent-Disposition: form-data; name="{nombre}"; filename="{archivo}"\r\n'
                   'Content-Type: application/octet-stream\r\n\r\n').encode() + datos + b'\r\n'
    for nombre, valor in campos.items():
        cuerpo += f'--{frontera}\r\nContent-Disposition: form-data; name="{nombre}"\r\n\r\n{valor}\r\n'.encode()
    cuerpo += f'--{frontera}--\r\n'.encode()

    async def recibir():
        return {'type': 'http.request', 'body': cuerpo, 'more_body': False}
    peticion = Request({'type': 'http', 'method': 'POST', 'path': '/etiquetas', 'query_string': b'',
                        'headers': [(b'content-type', f'multipart/form-data; boundary={frontera}'.encode())]}, recibir)
    vistos = {}

    def procesar_falso(pdfs, csv, nombre, url_de, qr_mm, formato, con_hojas, hoja, pilas, cantos=None):
        vistos.update(qr_mm=qr_mm, hoja=hoja, pilas=pilas, cantos=cantos)
        return dict(resumen=dict(pdfs=[dict(nombre='pb.pdf', hojas_pb=1)], etiquetas=1), html='<html>', hoja=q.hoja_etiquetas(hoja),
                    cantos_aplicados=len(cantos or {}))
    original, api.qr.procesar = api.qr.procesar, procesar_falso
    try:
        return asyncio.run(api.etiquetas(peticion)), vistos
    finally:
        api.qr.procesar = original


def test_api_recibe_la_hoja_y_las_pilas():
    import json
    r, vistos = _llamar_etiquetas({'enlaces': '{}', 'hoja_etiquetas': 'J-5261',
                                   'pilas': json.dumps({LLAVE_LAT: {'mesa': 'ENCH. 1', 'num': 5}})})
    assert r['hoja_etiquetas'] == 'J-5261', r
    assert vistos == {'qr_mm': 17, 'hoja': 'J-5261', 'pilas': {LLAVE_LAT: {'mesa': 'ENCH. 1', 'num': '5'}}, 'cantos': {}}, vistos


def test_api_sin_hoja_como_siempre():
    r, vistos = _llamar_etiquetas({'enlaces': '{}'})
    assert r['hoja_etiquetas'] == 'J-5260' and vistos == {'qr_mm': 15, 'hoja': 'J-5260', 'pilas': {}, 'cantos': {}}, (r, vistos)


def test_api_conserva_la_ruta():
    import json
    ruta = ['ENCH. 1 ×2', 'ENCH. 2', 'TAL.', 'EMB.?']
    _, vistos = _llamar_etiquetas({'enlaces': '{}', 'hoja_etiquetas': 'J-5261',
                                   'pilas': json.dumps({LLAVE_LAT: {'mesa': 'ENCH. 1', 'num': 5, 'ruta': ruta},
                                                        'otra': {'mesa': 'TALADRO', 'num': 2, 'ruta': 'no es lista'},
                                                        'larga': {'mesa': 'X', 'num': 1, 'ruta': ['A' * 40] * 20}})})
    assert vistos['pilas'][LLAVE_LAT] == {'mesa': 'ENCH. 1', 'num': '5', 'ruta': ruta}, vistos['pilas'][LLAVE_LAT]
    assert vistos['pilas']['otra'] == {'mesa': 'TALADRO', 'num': '2'}, 'una ruta que no es lista se ignora'
    assert len(vistos['pilas']['larga']['ruta']) == 8 and all(len(x) == 24 for x in vistos['pilas']['larga']['ruta']), 'con tope'


def test_api_pilas_mal_formadas():
    from fastapi import HTTPException
    try:
        _llamar_etiquetas({'enlaces': '{}', 'hoja_etiquetas': 'J-5261', 'pilas': '[1, 2]'})
    except HTTPException as e:
        assert e.status_code == 400 and 'pilas' in e.detail
    else:
        raise AssertionError('debió responder 400')


if __name__ == '__main__':
    pruebas = [(n, f) for n, f in sorted(globals().items()) if n.startswith('test_') and callable(f)]
    fallos = 0
    for nombre, prueba in pruebas:
        try:
            prueba()
            print('  ok    ' + nombre)
        except Exception as e:      # noqa: BLE001 — se reporta y se sigue con las demás
            fallos += 1
            print(f'  FALLA {nombre}: {type(e).__name__} {e}')
    print(f'\n{len(pruebas) - fallos} de {len(pruebas)} pruebas ok.' if not fallos else f'\nFALLOS: {fallos}')
    raise SystemExit(1 if fallos else 0)
