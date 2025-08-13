import subprocess
from pathlib import Path
from calc_inflow_and_level import calc_inflow
import os

PROJECT_ROOT = Path(__file__).resolve().parent.parent

def main():
    shp_path = PROJECT_ROOT / 'shp_file' / 'lake.shp'
    slf_path = PROJECT_ROOT / 'hydro_model' / 'results.slf'
    result_path = PROJECT_ROOT / 'result_csv' / 'inflow_timeseries.csv'
    cas_path = PROJECT_ROOT / 'hydro_model' / 't2d.cas'

    subprocess.run(["telemac2d.py", "--ncsize", "6", cas_path], check=True, cwd=os.path.dirname(cas_path))

    calc_inflow(shp_path, slf_path, result_path)


if __name__=='__main__':
    main()
