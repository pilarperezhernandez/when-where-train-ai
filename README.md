# When and where to train AI

An optimisation model that decides **in which data centre and at what hour** each AI training job should run, to spend less on electricity and emit less CO2 without missing deadlines.

Final project for **Optimisation and Simulation**, 3rd year of the Degree in Mathematical Engineering and Artificial Intelligence (iMAT), Universidad Pontificia Comillas ICAI, 2026-2027.

## The problem

A company trains AI models in four data centres: Madrid, Dublin, Stockholm and Frankfurt. Today it launches every job as soon as it arrives, in the centre with most free GPUs. But electricity does not cost or pollute the same in every country and at every hour, and many jobs could wait.

The model plans one week with 200 jobs. It respects each job's deadline, the GPUs and contracted power of each centre, and the jobs whose data cannot leave Spain.

## Results

Two weeks of 2025, with CO2 valued at about its market price (0.08 €/kg):

| | Baseline (winter / summer) | Model (winter / summer) | Change |
|---|---:|---:|---:|
| Electricity (€) | 116.4 / 76.3 | 89.2 / 54.8 | −23% / −28% |
| CO2 (kg) | 208.8 / 202.9 | 138.2 / 142.3 | −34% / −30% |
| Late jobs | 19 / 24 | 0 / 0 | |

The solver stops at a 0.5% gap, so repeating a run can change the CO2 by about 1 kg. Total energy is practically the same. The saving comes from using it in Stockholm and in Madrid's sunny hours.

![GPUs in use in each centre and hour, winter week](figuras/03_uso_gpus_invierno.png)

**How much does polluting less cost?** Raising the internal CO2 price λ moves more load to clean hours. Avoiding CO2 is cheaper than buying an emission allowance up to λ = 0.2 €/kg in winter and λ = 0.1 €/kg in summer.

![Electricity cost against CO2 for each value of λ](figuras/frontera_coste_co2.png)

The figures come from the original report and are labelled in Spanish.

## The model

A mixed-integer linear program (MIP), indexed by time and written in Pyomo.

- **Decision:** `x[j, c, t] = 1` if job *j* starts in centre *c* at hour *t*. It is the only binary variable.
- **Objective:** minimise electricity cost + λ · CO2.
- **Constraints:** one centre and one start per job, release times, deadlines, uninterrupted execution, GPUs and power per centre and hour.

Only feasible starts are created, which leaves 16,392 binary variables out of 134,400 possible. HiGHS solves each week in a few minutes, to a gap of 0.5%.

Every solution is checked by a separate function, `comprobar()`, that recomputes cost, emissions and constraints without using the model. The baseline goes through the same function.

## Run it

```bash
pip install -r requirements.txt
python run_demo.py
```

The demo uses **synthetic data** and takes about a minute. It shows that the code works, but it does not reproduce the results above.

| File | Contents |
|---|---|
| `01_datos_electricidad.ipynb` | Hourly prices and CO2 per kWh (ENTSO-E), CO2 allowance price (EEX) |
| `02_datos_trabajos.ipynb` | Jobs from the Alibaba trace, temperatures, cooling and assumptions |
| `03_modelo.ipynb` | The model step by step on a small example, then the full weeks |
| `04_caso_base.ipynb` | Baseline results |
| `05_barrido_co2.ipynb` | Results for each CO2 price λ and for CO2 caps |
| `06_sensibilidades.ipynb` | Sensitivity analysis |
| `modelo.py` | Loads the data, builds and solves the model, checks solutions |
| `caso_base.py` | Baseline: launch each job on arrival |
| `make_demo_data.py` | Creates the synthetic data |
| `run_demo.py` | Compares baseline and model on the synthetic data |
| `FORMATO_CSV.md` | Format of the data files |
| `figuras/` | Charts made by the notebooks |

The notebooks and code comments are in Spanish. The notebooks keep their original outputs, except the price tables and charts in notebook 01. To run them again you need the real data: a free ENTSO-E token in `token.txt`, and the Alibaba trace and the EEX report in `datos/brutos/`. Notebooks 01 and 02 then create the files that the others read.

## Data

The real data are not included, because the sources have different terms of use.

- **Electricity prices and generation:** [ENTSO-E Transparency Platform](https://transparency.entsoe.eu). The CO2 per kWh is our own calculation from the generation mix and published emission factors.
- **Jobs:** 200 sampled from [Alibaba's cluster-trace-gpu-v2020](https://github.com/alibaba/clusterdata/tree/master/cluster-trace-gpu-v2020), described in Weng et al., *MLaaS in the Wild*, NSDI '22.
- **Temperatures:** [Weather data by Open-Meteo.com](https://open-meteo.com) (CC BY 4.0).
- **CO2 allowance price:** EEX auction report.

## Limitations

- The company is fictional: its GPUs, power, deadlines and share of Spain-only jobs are our assumptions.
- The model knows the prices of the whole week. In practice, day-ahead prices are published the day before, so the plan would have to be updated daily.
- Only two weeks are studied, and prices exclude grid charges and taxes.
- With less capacity or tighter deadlines, some scenarios have no solution. Without Stockholm, the electricity saving falls from 23% to 14%.

## Authors

Lola Mancebo Olivares, Pilar Pérez Hernández and Sofía Sánchez Guillán.
