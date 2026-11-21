"""Caso base: lo que hace hoy la empresa, sin mirar precios ni CO2.

Cada trabajo se lanza en cuanto puede:
- Se recorren las horas tau = 1, ..., H. En cada hora, los trabajos que han llegado (r <= tau)
  y aún no han empezado se atienden por orden de llegada (empate: menor j).
- Cada trabajo va, entre sus centros permitidos, al que tenga más GPUs libres en esa hora
  (empate: Madrid, Dublin, Estocolmo, Francfort), siempre que quepa durante toda su duración
  en GPUs (g) y en potencia (g * p * PUE <= E libre), teniendo en cuenta los trabajos ya colocados.
- Si no cabe en ninguno, espera a la hora siguiente.
- Si así acaba después de su plazo, se lanza igual (el caso base puede incumplir plazos).
  Si ni siquiera puede acabar antes de la hora H, se lanza en la primera hora en que quepa
  y solo se comprueban (y cuentan) sus horas hasta la H.
- Si un trabajo no encuentra hueco en ninguna hora de la semana, no se lanza: no aparece en
  el DataFrame y su número queda en sol.attrs['sin_empezar'] (cuenta como plazo incumplido).

Uso:
    from modelo import cargar_datos, comprobar
    from caso_base import caso_base
    datos = cargar_datos('invierno')
    sol = caso_base(datos)          # DataFrame j, centro, t_inicio (mismo formato que resolver())
    res = comprobar(sol, datos)
"""

import pandas as pd

# Orden para deshacer empates entre centros con las mismas GPUs libres
ORDEN_EMPATE = ['Madrid', 'Dublin', 'Estocolmo', 'Francfort']


def caso_base(datos):
    """Devuelve un DataFrame con columnas j, centro, t_inicio (mismo formato que resolver()).

    Usa solo el diccionario de cargar_datos(): J, C, r, D, g, d[(j, c)], solo_madrid, G, p, E, PUE[(c, t)].
    Los centros son los de datos['C'], así que funciona aunque se quite un centro o se cambie G.
    """
    J = list(datos['J'])
    C = list(datos['C'])
    H = max(datos['T']) if 'T' in datos else 168      # última hora de la semana

    # Orden de los centros para los empates (los que no estén en ORDEN_EMPATE van al final)
    C = sorted(C, key=lambda c: ORDEN_EMPATE.index(c) if c in ORDEN_EMPATE else len(ORDEN_EMPATE))

    # Ocupación ya comprometida en cada centro y hora: GPUs y energía (kWh)
    gpus_usadas = {(c, t): 0 for c in C for t in range(1, H + 1)}
    energia_usada = {(c, t): 0.0 for c in C for t in range(1, H + 1)}

    def permitidos(j):
        # Los trabajos solo-Madrid solo pueden ir a Madrid (si Madrid está entre los centros)
        if datos['solo_madrid'][j] == 1:
            return [c for c in C if c == 'Madrid']
        return C

    def cabe(j, c, t):
        # ¿Cabe j en c empezando en t, durante toda su duración (hasta la hora H como mucho)?
        g = datos['g'][j]
        for tau in range(t, min(t + datos['d'][(j, c)], H + 1)):
            if gpus_usadas[c, tau] + g > datos['G'][c]:
                return False
            if energia_usada[c, tau] + g * datos['p'][c] * datos['PUE'][(c, tau)] > datos['E'][c] + 1e-9:
                return False
        return True

    def colocar(j, c, t):
        # Reserva las GPUs y la energía de j en c desde t
        g = datos['g'][j]
        for tau in range(t, min(t + datos['d'][(j, c)], H + 1)):
            gpus_usadas[c, tau] += g
            energia_usada[c, tau] += g * datos['p'][c] * datos['PUE'][(c, tau)]

    # Trabajos en espera, por orden de llegada (empate: menor j)
    pendientes = sorted(J, key=lambda j: (datos['r'][j], j))
    filas = []

    for t in range(1, H + 1):
        siguen_esperando = []
        for j in pendientes:
            if datos['r'][j] > t:                       # todavía no ha llegado
                siguen_esperando.append(j)
                continue

            # Centros permitidos donde cabe, ordenados por GPUs libres en esta hora (más libres primero).
            # sorted es estable, así que en caso de empate se respeta ORDEN_EMPATE
            opciones = [c for c in permitidos(j) if cabe(j, c, t)]
            opciones = sorted(opciones, key=lambda c: -(datos['G'][c] - gpus_usadas[c, t]))

            if opciones:
                c = opciones[0]
                colocar(j, c, t)
                filas.append({'j': j, 'centro': c, 't_inicio': t})
            else:
                siguen_esperando.append(j)              # espera a la hora siguiente
        pendientes = siguen_esperando

    sol = pd.DataFrame(filas, columns=['j', 'centro', 't_inicio']).sort_values('j').reset_index(drop=True)

    # Trabajos que no han encontrado hueco en toda la semana: no aparecen en sol.
    # Es un resultado del caso base (trabajo no atendido), así que se avisa y se guardan aparte
    sol.attrs['sin_empezar'] = pendientes
    if pendientes:
        print(f'Aviso (caso base): {len(pendientes)} trabajos no han podido empezar antes de la hora {H}: {pendientes}')

    return sol
