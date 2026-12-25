"""Creates a small SYNTHETIC data set in demo_data/, in the format modelo.py reads.

The numbers are invented (daily price and CO2 patterns plus noise), so they are only
useful to check that the code runs. They do not reproduce the results in the README.
"""
import os

import numpy as np
import pandas as pd

HOURS = 168
FOLDER = 'demo_data'
# centre: (GPUs, kW per GPU, speed vs A100, mean price EUR/kWh, mean CO2 kg/kWh, solar dip at midday)
CENTRES = {
    'Madrid':    (4, 0.7, 2, 0.12, 0.14, 0.5),
    'Dublin':    (4, 0.4, 1, 0.16, 0.28, 0.1),
    'Estocolmo': (4, 0.4, 1, 0.06, 0.03, 0.0),
    'Francfort': (4, 0.7, 2, 0.13, 0.45, 0.2),
}


def main(n_jobs=60, seed=42):
    rng = np.random.default_rng(seed)
    os.makedirs(FOLDER, exist_ok=True)

    # Price, CO2 and cooling factor (PUE) for every centre and hour
    prices, co2, temperature = [], [], []
    for c, (_, _, _, price, carbon, dip) in CENTRES.items():
        for t in range(1, HOURS + 1):
            hour = (t - 1) % 24
            sun = max(0.0, np.sin((hour - 6) / 12 * np.pi))
            shape = (1 - dip * sun) * rng.uniform(0.9, 1.1)
            base = {'semana': 'demo', 'centro': c, 't': t}
            prices.append({**base, 'pi': price * shape})
            co2.append({**base, 'k': carbon * shape})
            temperature.append({**base, 'PUE': 1.1})

    # Jobs: arrival, length in A100 hours, GPUs, deadline slack
    jobs, durations = [], []
    for j in range(1, n_jobs + 1):
        length = int(rng.integers(12, 31))
        slack = int(rng.choice([0, 12, 48], p=[0.2, 0.5, 0.3]))
        madrid_only = int(rng.random() < 0.15)
        # Deadline measured on the slowest centre the job may use, inside the week
        arrival = int(rng.integers(1, HOURS - length - slack + 1))
        jobs.append({'j': j, 'r': arrival, 'D': arrival + length + slack - 1,
                     'g': int(rng.choice([1, 2], p=[0.8, 0.2])), 'solo_madrid': madrid_only})
        for c, (_, _, speed, *_rest) in CENTRES.items():
            durations.append({'j': j, 'centro': c, 'd': int(np.ceil(length / speed))})

    centres = [{'centro': c, 'G': v[0], 'p': v[1], 'E': 1.25 * v[0] * v[1]} for c, v in CENTRES.items()]
    tables = {'precios': prices, 'co2': co2, 'temperatura': temperature,
              'centros': centres, 'trabajos': jobs, 'duraciones': durations}
    for name, rows in tables.items():
        pd.DataFrame(rows).to_csv(f'{FOLDER}/{name}.csv', index=False)


if __name__ == '__main__':
    main()
    print(f'Synthetic data written to {FOLDER}/')
