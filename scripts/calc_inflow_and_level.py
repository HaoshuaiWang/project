import sys
import os
import numpy as np
import pandas as pd
import geopandas as gpd
from shapely.geometry import Polygon
from concurrent.futures import ProcessPoolExecutor
from functools import partial
import time
from data_manip.formats.selafin import Selafin
from data_manip.computation.volume import volume_calculation


def process_time_step(t, slf_path, selected_elems, x, y, depth_index, fs_index):
    from data_manip.formats.selafin import Selafin
    from data_manip.computation.volume import volume_calculation
    import numpy as np

    slf = Selafin(slf_path)
    all_vars = np.array(slf.get_values(t))
    water_depth = all_vars[depth_index]
    water_depth[water_depth < 0] = 0

    v, _, _ = volume_calculation(selected_elems, water_depth, x, y, x_ref=0)

    fs = all_vars[fs_index]
    node_set = set()
    for elem in selected_elems:
        node_set.update(elem)
    filtered_nodes = [i for i in node_set if water_depth[i] > 0.5]
    if filtered_nodes:
        fs_in_reservoir = [fs[i] for i in filtered_nodes]
        avg_level = np.mean(fs_in_reservoir)
    else:
        avg_level = np.nan

    return v, avg_level


def calc_inflow(shp_path, slf_path, result_path):
    # 1. 读取水库边界
    gdf = gpd.read_file(shp_path)
    polygon = gdf.geometry.iloc[0]  # 假设只有一个多边形

    # 2. 读取 slf 文件
    slf = Selafin(slf_path)
    x = slf.meshx
    y = slf.meshy
    ikle = slf.ikle2

    # 3. 筛选三角形单元：重心在水库内
    selected_elems = []
    for elem in ikle:
        pts = [(x[i], y[i]) for i in elem]
        tri = Polygon(pts)
        centroid = tri.centroid
        if polygon.contains(centroid):
            selected_elems.append(elem)
    selected_elems = np.array(selected_elems)

    # 4. 获取水深和自由表面变量索引
    varnames = [v.strip().upper() for v in slf.varnames]
    if "WATER DEPTH" in varnames:
        depth_index = varnames.index("WATER DEPTH")
    else:
        print("SLF文件中未找到'WATER DEPTH'变量")
        sys.exit(1)

    if "FREE SURFACE" in varnames:
        fs_index = varnames.index("FREE SURFACE")
    else:
        print("SLF文件中未找到'FREE SURFACE'变量")
        sys.exit(1)

    # 5. 并行处理每个时间步
    times = np.array(slf.tags['times'])
    T = len(times)
    print(f"开始并行处理 {T} 个时间步...")
    n_threads = os.cpu_count() or 4

    with ProcessPoolExecutor(max_workers=n_threads) as executor:
        func = partial(process_time_step,
                       slf_path=slf_path,
                       selected_elems=selected_elems,
                       x=x, y=y,
                       depth_index=depth_index,
                       fs_index=fs_index)
        results = list(executor.map(func, range(T)))

    # 6. 拆分结果并计算流量 Q=ΔV/Δt
    volumes, avg_levels = zip(*results)
    volumes = np.array(volumes)
    avg_levels = np.array(avg_levels)
    dt = np.diff(times)
    dV = np.diff(volumes)
    Q = dV / dt

    # 7. 输出结果
    os.makedirs(os.path.dirname(result_path), exist_ok=True)
    df = pd.DataFrame({
        "time": times[:-1],
        "inflow": Q,
        "avg_water_level": avg_levels[:-1]
    })
    df.to_csv(result_path, index=False, float_format="%.4f")

    print(f"分析完成，结果已保存到 {result_path}")


if __name__ == '__main__':
    shp_path = "../shp_file/lake.shp"
    slf_path = "../hydro_model/results.slf"
    result_path = "../result_csv/inflow_timeseries.csv"
    start_time = time.time()
    calc_inflow(shp_path, slf_path, result_path)
    end_time = time.time()
    print(f"Running time: {end_time - start_time:.2f}秒")
