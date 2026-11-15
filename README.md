# ¿Cuándo y dónde entrenar la IA?

Proyecto de modelado de Optimización y Simulación (3ºB iMAT, ICAI, 2026-27).
Lola Mancebo Olivares, Pilar Pérez Hernández y Sofía Sánchez Guillán.

Una empresa entrena modelos de IA en cuatro centros de datos (Madrid, Dublín, Estocolmo y Fráncfort). El modelo decide en qué centro y a qué hora empieza cada trabajo para gastar menos en luz y emitir menos CO2, respetando plazos, GPUs y potencia de cada centro.

## Estructura

| Archivo | Qué hace | Quién |
| --- | --- | --- |
| 01_datos_electricidad.ipynb | Precios y CO2 por hora (ENTSO-E) | Lola |
| 02_datos_trabajos.ipynb | Trabajos (traza de Alibaba), temperaturas y supuestos | Sofía |
| 03_modelo.ipynb | Modelo en Pyomo | Pilar |
| modelo.py | Funciones resolver() y comprobar() | Pilar |
| 04_caso_base.ipynb | Lanzar cada trabajo al llegar en el primer centro libre | Sofía |
| 05_barrido_co2.ipynb | Barrido del precio interno del CO2 | Lola |
| 06_sensibilidades.ipynb | Sensibilidades | Sofía |
| datos/procesados/ | CSV que usa el modelo (formato en FORMATO_CSV.md) | |
| figuras/ | Figuras del informe | |

## Instalación

```
pip install -r requirements.txt
```

Para descargar los datos de ENTSO-E hace falta el token en un archivo `token.txt` en esta carpeta. No se sube al repositorio.

## Normas

- Cada una edita solo sus notebooks.
- Antes de trabajar: Pull. Al terminar: Commit y Push.
- Antes de dar un notebook por terminado: Restart & Run All sin errores.
