# Formato de los CSV (datos/procesados/)

Normas para todos los archivos:

- Separador coma y punto decimal.
- Tiempo en UTC. t va de 1 a 168: t = 1 es el lunes de 00:00 a 01:00 UTC.
- semana: `invierno` (3-9 feb 2025) o `verano` (7-13 jul 2025).
- centro: `Madrid`, `Dublin`, `Estocolmo`, `Francfort` (sin tildes, siempre igual).

## precios.csv (Lola)

| columna | tipo | unidad |
| --- | --- | --- |
| semana | texto | |
| centro | texto | |
| t | entero 1-168 | |
| pi | real | €/kWh |

## co2.csv (Lola)

| columna | tipo | unidad |
| --- | --- | --- |
| semana | texto | |
| centro | texto | |
| t | entero 1-168 | |
| k | real | kg CO2/kWh |

## temperatura.csv (Sofía)

| columna | tipo | unidad |
| --- | --- | --- |
| semana | texto | |
| centro | texto | |
| t | entero 1-168 | |
| temp | real | °C |
| PUE | real | adimensional (1,1 a 1,5) |

## centros.csv (Sofía)

| columna | tipo | unidad |
| --- | --- | --- |
| centro | texto | |
| zona_entsoe | texto | ES, IE_SEM, SE_3, DE_LU |
| tipo_gpu | texto | H100 o A100 |
| G | entero | GPUs |
| p | real | kW por GPU |
| velocidad | real | relativa (A100 = 1) |
| E | real | kWh por hora |

## trabajos.csv (Sofía)

| columna | tipo | unidad |
| --- | --- | --- |
| j | entero | identificador del trabajo |
| r | entero 1-168 | hora de llegada |
| D | entero 1-168 | última hora en que puede estar en marcha |
| g | entero | GPUs que necesita |
| d_ref | entero | horas en una GPU de referencia (A100) |
| clase_plazo | texto | urgente, normal o flexible |
| solo_madrid | 0/1 | 1 si sus datos no pueden salir de España |

## duraciones.csv (Sofía)

| columna | tipo | unidad |
| --- | --- | --- |
| j | entero | |
| centro | texto | |
| d | entero | horas que tarda j en ese centro (redondeado hacia arriba) |

La energía por hora se calcula en el modelo: e_jc,tau = g_j * p_c * PUE_c,tau (kWh).
