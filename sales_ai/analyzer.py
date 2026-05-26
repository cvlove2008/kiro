"""
模块 2: 统计分析 + 异常检测
---------------------------
职责: 从干净数据里"挖事实"。
- 维度聚合: 按产品/地区/月份汇总
- 趋势计算: 环比增长率
- 异常检测: 用 Z-Score 识别离群点(经典统计方法)
"""
import pandas as pd
import numpy as np


def aggregate(df: pd.DataFrame) -> dict:
    """多维度聚合: 一次性算出所有"切片"指标"""
    return {
        "by_product": df.groupby("product")[["units", "revenue", "profit"]]
                        .sum().sort_values("revenue", ascending=False),
        "by_region":  df.groupby("region")[["units", "revenue", "profit"]]
                        .sum().sort_values("revenue", ascending=False),
        "by_month":   df.groupby("month")[["units", "revenue", "profit"]]
                        .sum(),
        "by_category": df.groupby("category")[["units", "revenue", "profit"]]
                         .sum().sort_values("revenue", ascending=False),
    }


def month_over_month(by_month: pd.DataFrame) -> pd.DataFrame:
    """环比增长率: 本月 vs 上月,反映趋势"""
    mom = by_month.copy()
    mom["revenue_mom_%"] = by_month["revenue"].pct_change() * 100
    mom["profit_mom_%"] = by_month["profit"].pct_change() * 100
    return mom.round(2)


def detect_anomalies(df: pd.DataFrame, z_threshold: float = 2.0) -> pd.DataFrame:
    """
    异常检测: Z-Score 方法
    -----------------------
    思路: 对每个产品,计算它每笔交易销量的"标准分数"
          z = (x - 均值) / 标准差
          |z| > 阈值(通常 2 或 3) 就认为是异常
    应用场景: 突然爆单(可能爆款) 或 销量崩盘(可能缺货/质量问题)
    """
    results = []
    for product, g in df.groupby("product"):
        mean, std = g["units"].mean(), g["units"].std()
        if std == 0 or pd.isna(std):
            continue
        g = g.assign(z=(g["units"] - mean) / std)
        anomalies = g[g["z"].abs() > z_threshold]
        results.append(anomalies)
    if not results:
        return pd.DataFrame()
    return pd.concat(results)[["date", "product", "region", "units", "z"]]
