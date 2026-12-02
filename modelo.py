# modelo.py
# ¿Cuándo y dónde entrenar la IA?
# Lola Mancebo Olivares, Pilar Pérez Hernández y Sofía Sánchez Guillán
#
# Funciones que usan los notebooks 03, 04, 05 y 06:
#   cargar_datos(semana)                 lee los CSV de esa semana
#   resolver(datos, lam, tope_co2=None)  construye y resuelve el modelo, devuelve j, centro, t_inicio
#   comprobar(solucion, datos)           comprueba una solución sin usar el modelo y calcula luz y CO2

import time
import logging
import pandas as pd
import pyomo.environ as pe
import pyomo.opt as po

HORAS = 168   # horas de la semana
logging.getLogger("pyomo").setLevel(logging.ERROR)   # sin avisos cuando se para por tiempo


def cargar_datos(semana, carpeta='datos/procesados'):
    """Lee los CSV de la semana ('invierno' o 'verano') y los devuelve en un diccionario.

    Para una sensibilidad se cambian los valores del diccionario antes de llamar a resolver(),
    por ejemplo datos['G']['Madrid'] = 5.
    """
    precios = pd.read_csv(f'{carpeta}/precios.csv')
    co2 = pd.read_csv(f'{carpeta}/co2.csv')
    temperatura = pd.read_csv(f'{carpeta}/temperatura.csv')
    centros = pd.read_csv(f'{carpeta}/centros.csv')
    trabajos = pd.read_csv(f'{carpeta}/trabajos.csv')
    duraciones = pd.read_csv(f'{carpeta}/duraciones.csv')

    precios = precios[precios['semana'] == semana]
    co2 = co2[co2['semana'] == semana]
    temperatura = temperatura[temperatura['semana'] == semana]

    datos = {}
    datos['semana'] = semana
    datos['J'] = list(trabajos['j'])                       # trabajos
    datos['C'] = list(centros['centro'])                   # centros
    datos['T'] = list(range(1, HORAS + 1))                 # horas

    # trabajos
    datos['r'] = dict(zip(trabajos['j'], trabajos['r']))   # hora de llegada
    datos['D'] = dict(zip(trabajos['j'], trabajos['D']))   # última hora en marcha
    datos['g'] = dict(zip(trabajos['j'], trabajos['g']))   # GPUs
    datos['solo_madrid'] = dict(zip(trabajos['j'], trabajos['solo_madrid']))
    datos['d'] = {(j, c): d for j, c, d in zip(duraciones['j'], duraciones['centro'], duraciones['d'])}  # horas de j en c

    # centros
    datos['G'] = dict(zip(centros['centro'], centros['G']))   # GPUs del centro
    datos['p'] = dict(zip(centros['centro'], centros['p']))   # kW por GPU
    datos['E'] = dict(zip(centros['centro'], centros['E']))   # kWh máximos por hora

    # por centro y hora
    datos['pi'] = {(c, t): v for c, t, v in zip(precios['centro'], precios['t'], precios['pi'])}             # €/kWh
    datos['k'] = {(c, t): v for c, t, v in zip(co2['centro'], co2['t'], co2['k'])}                           # kg/kWh
    datos['PUE'] = {(c, t): v for c, t, v in zip(temperatura['centro'], temperatura['t'], temperatura['PUE'])}
    return datos


def centros_permitidos(datos, j):
    # C_j: si los datos del trabajo no pueden salir de España, solo Madrid
    if datos['solo_madrid'][j] == 1:
        return [c for c in datos['C'] if c == 'Madrid']
    return datos['C']


def energia(datos, j, c, tau):
    # e_jc,tau = GPUs x kW por GPU x refrigeración (kWh en esa hora)
    return datos['g'][j] * datos['p'][c] * datos['PUE'][c, tau]


def resolver(datos, lam, tope_co2=None, limite_tiempo=600, gap=0.005, tee=False):
    """Resuelve el modelo con precio interno del CO2 lam (€/kg).

    Devuelve un DataFrame con columnas j, centro, t_inicio.
    Si tope_co2 (kg) no es None, añade la restricción CO2 total <= tope_co2.
    El solver para al llegar a limite_tiempo (segundos) o al gap (0.005 = 0.5%), lo que pase antes.
    Lanza ValueError si algún trabajo no puede acabar a tiempo en ningún centro
    y RuntimeError si el solver no encuentra ninguna solución (infactible o sin tiempo).
    En solucion.attrs quedan el tamaño del modelo, el tiempo, el gap y el valor objetivo.
    """
    J, C, T = datos['J'], datos['C'], datos['T']
    r, D, g, d = datos['r'], datos['D'], datos['g'], datos['d']
    G, E, pi, k = datos['G'], datos['E'], datos['pi'], datos['k']

    # Inicios posibles: (j, c, t) con c permitido, t >= r_j y t + d_jc - 1 <= D_j
    lista_jct = []
    for j in J:
        for c in centros_permitidos(datos, j):
            for t in range(r[j], D[j] - d[j, c] + 2):
                lista_jct.append((j, c, t))

    con_inicio = set(a[0] for a in lista_jct)
    sin_inicio = [j for j in J if j not in con_inicio]
    if len(sin_inicio) > 0:
        raise ValueError(f'Trabajos que no pueden acabar a tiempo en ningún centro: {sin_inicio}')

    # Horas en las que j puede estar en marcha en c, y qué inicios lo tienen en marcha a esa hora
    inicios_activos = {}                       # (j, c, tau) -> lista de t con tau - d_jc < t <= tau
    for (j, c, t) in lista_jct:
        for tau in range(t, t + d[j, c]):
            if (j, c, tau) not in inicios_activos:
                inicios_activos[j, c, tau] = []
            inicios_activos[j, c, tau].append(t)
    lista_jctau = list(inicios_activos.keys())

    en_marcha = {}                             # (c, tau) -> trabajos que pueden estar en marcha
    for (j, c, tau) in lista_jctau:
        if (c, tau) not in en_marcha:
            en_marcha[c, tau] = []
        en_marcha[c, tau].append(j)

    model = pe.ConcreteModel()

    # 1. SETS
    model.J = pe.Set(initialize=J)
    model.C = pe.Set(initialize=C)
    model.T = pe.Set(initialize=T)
    model.JC = pe.Set(dimen=2, initialize=[(j, c) for j in J for c in C])
    model.JCT = pe.Set(dimen=3, initialize=lista_jct)        # inicios posibles
    model.JCTAU = pe.Set(dimen=3, initialize=lista_jctau)    # horas en que j puede estar en marcha en c

    # 2. PARAMETERS
    # Están en el diccionario datos: r, D, g, d, G, E, pi, k (y PUE, p).
    # La energía e_jc,tau se calcula con energia(datos, j, c, tau).

    # 3. VARIABLES
    model.x = pe.Var(model.JCT, within=pe.Binary)            # j empieza en c a la hora t
    model.y = pe.Var(model.JC, bounds=(0, 1))                # j se ejecuta en c (continua: (3) la fija a 0 o 1)
    model.u = pe.Var(model.JCTAU, bounds=(0, 1))             # j está en marcha en c a la hora tau (continua: (8) la fija a 0 o 1)
    model.S = pe.Var(model.J, within=pe.NonNegativeReals)    # hora de inicio
    model.F = pe.Var(model.J, within=pe.NonNegativeReals)    # última hora en marcha

    # 4. OBJECTIVE FUNCTION
    def obj_rule(model):
        return sum(energia(datos, j, c, tau) * (pi[c, tau] + lam * k[c, tau]) * model.u[j, c, tau]
                   for (j, c, tau) in model.JCTAU)
    model.Z = pe.Objective(rule=obj_rule, sense=pe.minimize)

    # 5. CONSTRAINTS
    inicios_jc = {(j, c): [] for j in J for c in C}
    for (j, c, t) in lista_jct:
        inicios_jc[j, c].append(t)

    model.uncentro = pe.ConstraintList()                     # (1)
    for j in J:
        model.uncentro.add(sum(model.y[j, c] for c in C) == 1)

    model.permitidos = pe.ConstraintList()                   # (2)
    for j in J:
        for c in C:
            if c not in centros_permitidos(datos, j):
                model.permitidos.add(model.y[j, c] == 0)

    model.unavez = pe.ConstraintList()                       # (3)
    for j in J:
        for c in C:
            model.unavez.add(sum(model.x[j, c, t] for t in inicios_jc[j, c]) == model.y[j, c])

    model.inicio = pe.ConstraintList()                       # (4)
    model.fin = pe.ConstraintList()                          # (5)
    model.llegada = pe.ConstraintList()                      # (6)
    model.plazo = pe.ConstraintList()                        # (7)
    for j in J:
        model.inicio.add(model.S[j] == sum(t * model.x[j, c, t] for c in C for t in inicios_jc[j, c]))
        model.fin.add(model.F[j] == sum((t + d[j, c] - 1) * model.x[j, c, t] for c in C for t in inicios_jc[j, c]))
        model.llegada.add(model.S[j] >= r[j])               # ya se cumple por cómo se crea JCT,
        model.plazo.add(model.F[j] <= D[j])                 # pero se deja para seguir la formulación


    model.continuidad = pe.ConstraintList()                  # (8)
    for (j, c, tau) in lista_jctau:
        model.continuidad.add(model.u[j, c, tau] == sum(model.x[j, c, t] for t in inicios_activos[j, c, tau]))

    model.duracion = pe.ConstraintList()                     # (9)
    horas_jc = {(j, c): [] for j in J for c in C}
    for (j, c, tau) in lista_jctau:
        horas_jc[j, c].append(tau)
    for j in J:
        for c in C:
            model.duracion.add(sum(model.u[j, c, tau] for tau in horas_jc[j, c]) == d[j, c] * model.y[j, c])

    model.gpus = pe.ConstraintList()                         # (10)
    model.potencia = pe.ConstraintList()                     # (11)
    for (c, tau) in en_marcha:
        model.gpus.add(sum(g[j] * model.u[j, c, tau] for j in en_marcha[c, tau]) <= G[c])
        model.potencia.add(sum(energia(datos, j, c, tau) * model.u[j, c, tau] for j in en_marcha[c, tau]) <= E[c])

    if tope_co2 is not None:                                 # tope de CO2: el CO2 pasa del objetivo a una restricción
        model.tope = pe.ConstraintList()
        model.tope.add(sum(energia(datos, j, c, tau) * k[c, tau] * model.u[j, c, tau]
                           for (j, c, tau) in model.JCTAU) <= tope_co2)

    # 6. RESOLVER
    solver = po.SolverFactory('appsi_highs')
    solver.options['time_limit'] = limite_tiempo
    solver.options['mip_rel_gap'] = gap
    inicio_reloj = time.time()
    results = solver.solve(model, tee=tee, load_solutions=False)
    segundos = time.time() - inicio_reloj

    condicion = str(results.solver.termination_condition)
    if len(results.solution) == 0:
        # condicion = 'infeasible': no caben todos los trabajos (o el tope de CO2 es demasiado bajo);
        # 'maxTimeLimit': se acabó el tiempo sin encontrar ninguna solución
        raise RuntimeError(f'El solver no ha encontrado solución ({condicion})')
    model.solutions.load_from(results)

    # 7. LEER RESULTADOS
    filas = []
    for (j, c, t) in lista_jct:
        if pe.value(model.x[j, c, t]) > 0.5:
            filas.append({'j': j, 'centro': c, 't_inicio': t})
    solucion = pd.DataFrame(filas).sort_values('j').reset_index(drop=True)

    objetivo = pe.value(model.Z)
    cota = results.problem.lower_bound
    solucion.attrs['condicion'] = condicion
    solucion.attrs['objetivo'] = objetivo
    # gap: cuánto podría mejorar como mucho la solución, comparada con la cota del solver (0.005 = 0,5%)
    solucion.attrs['gap'] = abs(objetivo - cota) / max(abs(objetivo), 1e-9)
    solucion.attrs['segundos'] = segundos
    solucion.attrs['binarias'] = len(lista_jct)
    solucion.attrs['variables'] = len(lista_jct) + len(J) * len(C) + len(lista_jctau) + 2 * len(J)
    solucion.attrs['restricciones'] = model.nconstraints()
    return solucion


def comprobar(solucion, datos):
    """Comprueba una solución (j, centro, t_inicio) sin usar el modelo.

    Devuelve {'ok', 'luz' (€), 'co2' (kg), 'errores'} y además 'sin_empezar' y
    'fuera_de_plazo' (listas de trabajos), 'retraso_medio' (h), 'trabajos_por_centro'
    y 'uso_gpus' (uso medio de las GPUs de cada centro).
    Luz y CO2 se recalculan desde los precios y el CO2 por kWh originales.
    Sirve igual para el modelo y para el caso base, así que los dos se miden igual.
    """
    J, C, T = datos['J'], datos['C'], datos['T']
    r, D, g, d = datos['r'], datos['D'], datos['g'], datos['d']
    errores = []
    sin_empezar = []        # trabajos que no aparecen en la solución: no gastan luz ni CO2
    fuera_de_plazo = []     # trabajos que acaban después de su plazo

    veces = solucion['j'].value_counts()
    for j in J:
        if j not in veces.index:
            errores.append(f'El trabajo {j} no empieza (no está en la solución)')
            sin_empezar.append(j)
        elif veces[j] > 1:
            errores.append(f'El trabajo {j} aparece {veces[j]} veces')

    gpus_usadas = {(c, t): 0 for c in C for t in T}
    energia_usada = {(c, t): 0.0 for c in C for t in T}
    luz = 0.0
    co2 = 0.0
    retraso = 0

    for j, c, t in zip(solucion['j'], solucion['centro'], solucion['t_inicio']):
        if j not in r or c not in C:
            errores.append(f'Trabajo {j} o centro {c} desconocido')
            continue
        fin = t + d[j, c] - 1
        if c not in centros_permitidos(datos, j):
            errores.append(f'El trabajo {j} no puede ir a {c}')
        if t < r[j]:
            errores.append(f'El trabajo {j} empieza en {t}, antes de llegar ({r[j]})')
        if fin > D[j]:
            errores.append(f'El trabajo {j} acaba en {fin}, después de su plazo ({D[j]})')
            fuera_de_plazo.append(j)
        retraso += t - r[j]
        for tau in range(t, fin + 1):
            if tau > HORAS:     # solo cuentan las horas dentro de la semana
                break
            e = energia(datos, j, c, tau)
            gpus_usadas[c, tau] += g[j]
            energia_usada[c, tau] += e
            luz += e * datos['pi'][c, tau]
            co2 += e * datos['k'][c, tau]

    for c in C:
        for t in T:
            if gpus_usadas[c, t] > datos['G'][c]:
                errores.append(f'{c}, hora {t}: {gpus_usadas[c, t]} GPUs en uso y solo hay {datos["G"][c]}')
            if energia_usada[c, t] > datos['E'][c] + 1e-6:
                errores.append(f'{c}, hora {t}: {energia_usada[c, t]:.1f} kWh y el máximo es {datos["E"][c]}')

    return {'ok': len(errores) == 0,
            'luz': luz,
            'co2': co2,
            'errores': errores,
            'sin_empezar': sin_empezar,
            'fuera_de_plazo': fuera_de_plazo,
            'retraso_medio': retraso / max(len(solucion), 1),
            'trabajos_por_centro': solucion['centro'].value_counts().to_dict(),
            'uso_gpus': {c: sum(gpus_usadas[c, t] for t in T) / (HORAS * datos['G'][c]) for c in C}}
