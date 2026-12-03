# -*- coding: utf-8 -*-
"""
hw-m2 第 1 题：批量坐标转换
------------------------------------------------------------
读 points_12.csv，按每行的 epsg 列确定源坐标系，
在【同一次遍历】中同时生成两份投影坐标结果：

    points_3857.csv  —— EPSG:3857 Web 墨卡托（网页地图用）
    points_4548.csv  —— EPSG:4548 CGCS2000 3 度带 CM 117°E（厦门本地量算用）

运行方式：在本文件所在目录（m2/）执行
    python convert.py
"""

import csv
import os

from pyproj import CRS, Transformer

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
SRC_CSV = os.path.join(BASE_DIR, "points_12.csv")

# 输出固定 8 列，顺序不能变
OUT_FIELDS = ["point_id", "name", "type", "lon", "lat", "x", "y", "source_epsg"]

# 目标坐标系：输出文件名 -> 目标 EPSG 代码
TARGETS = {
    "points_3857.csv": 3857,
    "points_4548.csv": 4548,
}


def main():
    with open(SRC_CSV, "r", encoding="utf-8-sig", newline="") as f:
        src_rows = list(csv.DictReader(f))

    # 同一「源坐标系 + 目标坐标系」只建一次 Transformer，缓存复用
    transformers = {}

    def get_transformer(src_epsg, dst_epsg):
        key = (src_epsg, dst_epsg)
        if key not in transformers:
            # always_xy=True：输入输出一律按 (经度, 纬度) / (x, y) 顺序，
            # 否则 EPSG:4326 会按 (纬度, 经度) 轴序解释，结果直接错位
            transformers[key] = Transformer.from_crs(
                CRS.from_epsg(src_epsg),
                CRS.from_epsg(dst_epsg),
                always_xy=True,
            )
        return transformers[key]

    # 一次遍历，同时产出两个目标坐标系的结果
    results = {fname: [] for fname in TARGETS}

    for row in src_rows:
        # 关键：源坐标系从数据的 epsg 列读取，不写死 4326
        src_epsg = int(str(row["epsg"]).strip())
        lon = float(row["lon"])
        lat = float(row["lat"])

        for fname, dst_epsg in TARGETS.items():
            x, y = get_transformer(src_epsg, dst_epsg).transform(lon, lat)
            results[fname].append(
                {
                    "point_id": row["point_id"],
                    "name": row["name"],
                    "type": row["type"],
                    "lon": row["lon"],  # 原始值原样保留，便于对照
                    "lat": row["lat"],
                    "x": f"{x:.2f}",  # 单位米，保留 2 位小数
                    "y": f"{y:.2f}",
                    "source_epsg": src_epsg,
                }
            )

    for fname in TARGETS:
        out_path = os.path.join(BASE_DIR, fname)
        with open(out_path, "w", encoding="utf-8-sig", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=OUT_FIELDS)
            writer.writeheader()
            writer.writerows(results[fname])
        print(f"已生成 {fname}：{len(results[fname])} 行数据")


if __name__ == "__main__":
    main()
