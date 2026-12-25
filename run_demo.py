"""Runs the baseline and the model on the synthetic demo data and compares them."""
from caso_base import caso_base
from make_demo_data import main as make_demo_data
from modelo import cargar_datos, comprobar, resolver

make_demo_data()
data = cargar_datos('demo', carpeta='demo_data')

results = {
    'Baseline': comprobar(caso_base(data), data),
    'Model': comprobar(resolver(data, lam=0.08, limite_tiempo=120), data),
}

print(f'{"":10}{"Electricity (EUR)":>20}{"CO2 (kg)":>12}{"Late jobs":>12}{"Valid":>8}')
for name, r in results.items():
    late = len(r['fuera_de_plazo']) + len(r['sin_empezar'])
    print(f'{name:10}{r["luz"]:>20.2f}{r["co2"]:>12.2f}{late:>12}{str(r["ok"]):>8}')
