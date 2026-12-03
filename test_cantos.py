#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Pruebas de los cantos cambiados en la WebApp (corchetes de las medidas).

    python test_cantos.py          (también corre con pytest)

En la Orden de Producción, oficina puede agregar o quitar un lado de enchape a
una fila del despiece, o solo a las piezas de un mueble. La WebApp manda los
cantos que cambiaron (`cantos`, JSON {clave: [izq, der, sup, inf]}) y la etiqueta
vuelve a poner los corchetes de sus medidas: «[700] × 500» = cantos en las dos
puntas del largo. La clave es la llave de la etiqueta (llave_corte) o, para las
piezas que se separaron de su fila por mueble, llave§mueble||escena#i, donde i
cuenta las etiquetas con esa llave, mueble y escena que van antes en el CSV. Las
pilas usan las mismas claves. Es un port de clavesEtiquetas() y
medidasConCantos() de la WebApp (tests/etiquetas_cantos.js).
"""
import json
import re

import qr_etiquetas as q

PA = 'Pa;2800;2070;PAN-A;15;REF'
LAT1 = 'Pi;700;500;PAN-A;15;Lateral;C1;C1;;;G1 [1];E1'
LAT2 = 'Pi;700;500;PAN-A;15;Lateral;C1;C1;;;G1 [2];E1'
REP = 'Pi;600;400;PAN-A;15;Repisa;;;;;G1 [1];E1'
CSV = '\r\n'.join([PA, LAT1, LAT2, LAT1, LAT2, REP])
LLAVE_LAT = 'Lateral|700|500|15|PAN-A|C1|C1||'
LLAVE_REP = 'Repisa|600|400|15|PAN-A||||'


def items():
    return q.parsear_etiquetas_opticut(CSV)['items']


def medidas(html):
    return re.findall(r'<div class="l medidas">([^<]*)</div>', html)


def test_medidas_con_cantos_como_el_csv():
    its = [it for it in items() if it['tipo'] == 'pieza']
    assert [q.medidas_con_cantos(it['largo'], it['ancho'], it['cantos']) for it in its] == [it['medidas'] for it in its]
    assert q.medidas_con_cantos('700', '500', ['C1', '', 'C1', '']) == '[700 × [500'
    assert q.medidas_con_cantos('700', '500', ['', '', '', '']) == '700 × 500'
    assert q.medidas_con_cantos('700', '500', None) == '700 × 500'


def test_claves_como_la_webapp():
    claves = q.claves_etiquetas(items())
    assert claves[0] == (None, None), 'el esquema no lleva clave'
    finas = [c[1] for c in claves[1:]]
    assert finas == [LLAVE_LAT + '§G1 [1]||E1#0', LLAVE_LAT + '§G1 [2]||E1#0', LLAVE_LAT + '§G1 [1]||E1#1',
                     LLAVE_LAT + '§G1 [2]||E1#1', LLAVE_REP + '§G1 [1]||E1#0'], finas
    assert [c[0] for c in claves[1:]] == [LLAVE_LAT] * 4 + [LLAVE_REP]


def test_sin_cantos_como_siempre():
    its = items()
    assert q.generar_html_etiquetas('C', its, {}) == q.generar_html_etiquetas('C', its, {}, cantos={})


def test_cantos_de_toda_la_fila():
    its = items()
    html = q.generar_html_etiquetas('C', its, {}, cantos={LLAVE_LAT: ['C1', 'C1', 'C1', '']})
    assert medidas(html) == ['[700 × [500]'] * 4 + ['600 × 400'], medidas(html)


def test_cantos_de_un_mueble():
    its = items()
    cantos = {LLAVE_LAT + '§G1 [2]||E1#0': ['C1', 'C1', 'C1', 'C1'], LLAVE_LAT + '§G1 [2]||E1#1': ['C1', 'C1', 'C1', 'C1']}
    html = q.generar_html_etiquetas('C', its, {}, cantos=cantos)
    assert medidas(html) == ['700 × [500]', '[700] × [500]', '700 × [500]', '[700] × [500]', '600 × 400'], medidas(html)
    solo_una = q.generar_html_etiquetas('C', its, {}, cantos={LLAVE_LAT + '§G1 [2]||E1#0': ['C1', 'C1', 'C1', 'C1']})
    assert medidas(solo_una) == ['700 × [500]', '[700] × [500]', '700 × [500]', '700 × [500]', '600 × 400']
    assert q.contar_cantos(its, cantos) == 2 and q.contar_cantos(its, {LLAVE_LAT: ['', '', '', '']}) == 4


def test_cantos_tambien_con_qr():
    its = items()
    enl = {it['_grupo'] if it.get('_grupo') else (it['mueble'], it['tipo_pieza']): 'https://drive.google.com/x'
           for it in its if it['tipo'] == 'pieza'}
    html = q.generar_html_etiquetas('C', its, enl, cantos={LLAVE_LAT: ['', '', 'C1', '']})
    assert re.findall(r'class="l medidas"[^>]*>([^<]*)<', html)[:4] == ['[700 × 500'] * 4


def test_pila_de_una_pieza_separada():
    its = items()
    pilas = {LLAVE_LAT: {'mesa': 'ENCH. 1', 'num': '3'}, LLAVE_LAT + '§G1 [2]||E1#0': {'mesa': 'ENCH. 1', 'num': '4'}}
    html = q.generar_html_etiquetas('C', its, {}, hoja='J-5261', pilas=pilas)
    nums = re.findall(r'<div class="num">([^<]*)</div>', html)
    assert nums == ['3', '4', '3', '3', '—'], nums


def _llamar(campos):
    import test_hoja
    return test_hoja._llamar_etiquetas(campos)


def test_api_recibe_los_cantos():
    r, vistos = _llamar({'enlaces': '{}', 'cantos': json.dumps({LLAVE_LAT: ['C1', 'C1', 'C1', None], 'mal': 'x'})})
    assert vistos['cantos'] == {LLAVE_LAT: ['C1', 'C1', 'C1', '']}, vistos
    assert r['cantos_aplicados'] == 1, r


def test_api_sin_cantos():
    r, vistos = _llamar({'enlaces': '{}'})
    assert vistos['cantos'] == {} and r['cantos_aplicados'] == 0, (r, vistos)


def test_api_cantos_mal_formados():
    from fastapi import HTTPException
    try:
        _llamar({'enlaces': '{}', 'cantos': '[1, 2]'})
    except HTTPException as e:
        assert e.status_code == 400 and 'cantos' in e.detail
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
