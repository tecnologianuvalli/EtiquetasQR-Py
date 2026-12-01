#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Pruebas de las perforaciones que se leen de la hoja de PolyBoard (campo
`perforaciones` de /procesar).

    python test_perforaciones.py          (también corre con pytest)

Los PDF se arman aquí con reportlab, con el formato de PB: encabezado, mueble,
renglón de la pieza, una leyenda por broca ("Taladro B (3) Diametro: 8
Profundidad: Pasante (0)"), "Cara n", el contorno de la pieza y una cota por
barreno ("B (99.5, 7)") dibujada afuera del contorno, del lado de su canto.

Con PB_EJEMPLOS=<carpeta con PDF reales de PB> se revisan además esos PDF
(no se versionan).
"""
import io
import os
import re

from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas

import qr_etiquetas as q

W, H = letter
X0, Y0 = 160, 140          # esquina inferior izquierda del contorno de la pieza


def _hoja(c, n, total, mueble, ref, alto, ancho, leyenda, cotas, cara=1, cantidad=1, extra=()):
    c.setFont('Helvetica', 9)
    c.drawString(40, H - 30, 'Manufacturas Nuvalli PolyBoard 7.10p 01/12/2026')
    c.drawString(40, H - 42, 'PROYECTO PRUEBA')
    c.drawString(40, H - 54, f'Página {n}/{total}')
    c.drawString(40, H - 70, mueble)
    c.drawString(40, H - 84, f'{ref} PAN-SAB-KRO-MDP-2C-DRH-2070X2800-15-019 Altura: {alto:g} Anchura: {ancho:g} '
                             f'Espesor: 15 Cantidad: {cantidad}')
    y = H - 100
    for linea in list(leyenda) + list(extra):
        c.drawString(40, y, linea)
        y -= 12
    c.drawString(40, y, f'Cara {cara}')
    # Marco de la página (otra proporción: no es la pieza) y el contorno de la pieza.
    c.rect(20, 20, W - 40, H - 140)
    s = min(300 / ancho, 400 / alto)
    w, h = ancho * s, alto * s
    c.rect(X0, Y0, w, h)
    c.setFont('Helvetica', 7)
    for letra, canto, a, d in cotas:
        t = f'{letra} ({a:g}, {d:g})'
        if canto == 'B':
            c.drawCentredString(X0 + a * s, Y0 - 14, t)
        elif canto == 'S':
            c.drawCentredString(X0 + w - a * s, Y0 + h + 8, t)
        elif canto == 'D':
            c.drawString(X0 + w + 8, Y0 + a * s - 2, t)
        else:
            c.drawRightString(X0 - 8, Y0 + h - a * s - 2, t)
    c.showPage()


def pdf_pb(hojas, mueble='GAFR-2P-72-90-60-R'):
    """hojas: dicts con ref, alto, ancho, leyenda, cotas[, cara, cantidad, extra]. Devuelve bytes."""
    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=letter)
    total = len(hojas) + 1
    c.setFont('Helvetica', 9)
    c.drawString(40, H - 30, 'Manufacturas Nuvalli PolyBoard 7.10p 01/12/2026')
    c.drawString(40, H - 42, 'PROYECTO PRUEBA')
    c.drawString(40, H - 54, f'Página 1/{total}')
    c.drawString(40, H - 70, mueble)
    c.drawString(40, H - 84, 'Altura 780 mm')
    c.showPage()
    for i, hj in enumerate(hojas):
        _hoja(c, i + 2, total, mueble, **hj)
    c.save()
    return buf.getvalue()


LATERAL = dict(ref='Lateral Derecho', alto=779, ancho=579,
               leyenda=['Taladro B (4) Diametro: 8 Profundidad: Pasante (0)',
                        'Taladro C (2) Diametro: 5 Profundidad: 8'],
               cotas=[('B', 'D', 751.5, 22), ('B', 'B', 43.5, 7), ('B', 'B', 535.5, 7), ('B', 'I', 28.5, 7),
                      ('C', 'S', 100, 37), ('C', 'S', 479, 37)])
SUELO = dict(ref='Suelo', alto=570, ancho=579, leyenda=['Taladro A (2) Diametro: 5 Profundidad: 36'],
             cotas=[('A', 'B', 43.5, 7.5), ('A', 'S', 535.5, 7.5)])
PUERTA = dict(ref='Puerta 15mm Vista Lluvia', alto=732, ancho=296, cara=2,
              # La letra de la leyenda en un renglón y sus parámetros en el siguiente, como en PB.
              leyenda=['Taladro C (1) Diametro: 35 Profundidad: 12', 'Taladro D (2)', 'Diametro: 2.5 Profundidad: 12'],
              cotas=[('D', 'D', 75.5, 30.5), ('C', 'D', 98, 21), ('D', 'D', 120.5, 30.5)])
TRAVESANO = dict(ref='Travesaño', alto=100, ancho=579, leyenda=[], cotas=[])


def leer(*hojas):
    return [p for p in q.leer_pb(pdf_pb(list(hojas)))]


# --- Fase 1: lector por hoja -------------------------------------------------
def test_lee_brocas_y_cotas_con_su_canto():
    (p,) = leer(LATERAL)
    perf = p['perforacion']
    assert perf['brocas'] == {'8xP': dict(d=8.0, p='P', n=4), '5x8': dict(d=5.0, p=8.0, n=2)}, perf['brocas']
    assert sorted(map(tuple, perf['puntos'])) == sorted([
        ('8xP', 'D', 751.5, 22.0), ('8xP', 'B', 43.5, 7.0), ('8xP', 'B', 535.5, 7.0), ('8xP', 'I', 28.5, 7.0),
        ('5x8', 'S', 100.0, 37.0), ('5x8', 'S', 479.0, 37.0)]), perf['puntos']
    assert perf['cuadra'] and perf['cara'] == 1


def test_la_broca_es_diametro_y_profundidad_no_la_letra():
    otra = dict(SUELO, leyenda=['Taladro F (2) Diametro: 5 Profundidad: 36'],
                cotas=[('F', 'B', 43.5, 7.5), ('F', 'S', 535.5, 7.5)])
    (a,), (b,) = leer(SUELO), leer(otra)
    assert a['perforacion'] == b['perforacion'] and list(a['perforacion']['brocas']) == ['5x36']


def test_leyenda_partida_en_dos_renglones_y_cara_2():
    (p,) = leer(PUERTA)
    perf = p['perforacion']
    assert perf['brocas'] == {'35x12': dict(d=35.0, p=12.0, n=1), '2.5x12': dict(d=2.5, p=12.0, n=2)}, perf
    assert perf['cuadra'] and perf['cara'] == 2
    assert sorted(x[1] for x in perf['puntos']) == ['D', 'D', 'D']


def test_hoja_sin_operaciones_no_trae_perforacion():
    (p,) = leer(TRAVESANO)
    assert not p['maquinado'] and p['perforacion'] is None


def test_no_cuadra_si_falta_una_cota():
    (p,) = leer(dict(SUELO, cotas=SUELO['cotas'][:1]))
    assert not p['perforacion']['cuadra']


def test_no_cuadra_con_otra_operacion():
    # Una ranura (u otra operación que no es taladro) no se sabe leer: la WebApp sigue con su catálogo.
    (p,) = leer(dict(SUELO, extra=['Ranura R (1) Anchura: 4 Profundidad: 8'], cotas=SUELO['cotas'] + [('R', 'B', 10, 5)]))
    assert p['maquinado'] and not p['perforacion']['cuadra']


def test_lee_la_cantidad_de_la_hoja():
    (p,) = leer(dict(SUELO, cantidad=3))
    assert p['cantidad'] == 3


def test_ejemplos_reales_cuadran():
    carpeta = os.environ.get('PB_EJEMPLOS')
    if not carpeta:
        return
    for nombre in sorted(os.listdir(carpeta)):
        if not nombre.lower().endswith('.pdf'):
            continue
        piezas = q.leer_pb(os.path.join(carpeta, nombre))
        malas = [p['local'] for p in piezas if p['maquinado'] and not p['perforacion']['cuadra']]
        assert not malas, f'{nombre}: no cuadran las hojas {malas}'
        for p in piezas:
            for broca, canto, a, d in (p['perforacion'] or {}).get('puntos', []):
                largo = p['alto'] if canto in 'ID' else p['ancho']
                assert canto in ('I', 'D', 'S', 'B') and 0 <= a <= largo, (nombre, p['local'], broca, canto, a, d)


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
