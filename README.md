# ¿Cuándo y dónde entrenar la IA?

Proyecto de modelado de Optimización y Simulación (3ºB iMAT, ICAI, 2026-27).
Lola Mancebo Olivares, Pilar Pérez Hernández y Sofía Sánchez Guillán.

Una empresa entrena modelos de IA en cuatro centros de datos (Madrid, Dublín, Estocolmo y Fráncfort). El modelo decide en qué centro y a qué hora empieza cada trabajo para gastar menos en luz y emitir menos CO2, respetando plazos, GPUs y potencia de cada centro.

## Estructura

| Archivo | Qué hace | Quién |
| --- | --- | --- |
| 01_datos_electricidad.ipynb | Precios y CO2 por hora (ENTSO-E) y precio de los derechos de emisión (EEX) | Lola |
| 02_datos_trabajos.ipynb | Trabajos (traza de Alibaba), temperaturas, PUE y supuestos de los centros | Sofía |
| 03_modelo.ipynb | Modelo en Pyomo: ejemplo pequeño y semana completa | Pilar |
| modelo.py | Funciones cargar_datos(), resolver() y comprobar() | Pilar |
| caso_base.py | Función caso_base(): lanzar cada trabajo al llegar en el centro con más GPUs libres | Sofía |
| 04_caso_base.ipynb | Caso base en las dos semanas | Sofía |
| 05_barrido_co2.ipynb | Barrido del precio interno del CO2 y topes de CO2 | Lola |
| 06_sensibilidades.ipynb | Sensibilidades | Lola |
| datos/procesados/ | CSV que usa el modelo (formato en FORMATO_CSV.md) | |
| figuras/ | Figuras del informe | |

## Instalación

```
pip install -r requirements.txt
```

El solver es HiGHS (paquete highspy), que se instala con lo anterior.

## Cómo reproducir los resultados

Los CSV de `datos/procesados/` ya están en el repositorio, así que basta con ejecutar en orden los notebooks 03, 04, 05 y 06 (Restart & Run All). Cada resolución del modelo tarda unos minutos (límite de 5 por resolución): el 05 hace 18 y el 06, 13.

El solver para con un gap del 0,5 %, así que al repetir una resolución la luz y el CO2 pueden variar en décimas.

Los notebooks 01 y 02 generan esos CSV desde los datos originales, que no están en el repositorio por su tamaño (carpeta `datos/brutos/`): la traza cluster-trace-gpu-v2020 de Alibaba, el Excel de subastas de EEX y, para descargar los datos de ENTSO-E, un token en un archivo `token.txt` en esta carpeta, que no se sube.

## Normas

- Cada una edita solo sus notebooks.
- Antes de trabajar: Pull. Al terminar: Commit y Push.
- Antes de dar un notebook por terminado: Restart & Run All sin errores.
