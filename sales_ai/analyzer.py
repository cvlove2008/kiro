"""
模块 2: 统计分析 + 异常检测  (Python 3.11+)
-------------------------------------------
3.11+ 现代特性:
- TypedDict: 给字典字面量明确的字段契约,IDE 能自动补全和类型检查
- @dataclass(frozen=True, slots=True): 不可变 + 内存优化的异常记录
- 原生泛型 (list[X], dict[K, V]),无需 from typing import
- typing.NotRequired: 标记可选字段
"""
from dataclasses import dataclass
from datetime import date
from typing import NotRequired, TypedDict

import pandas as pd


# ---------- 类型契约 ----------
class Aggregations(TypedDict):
    """聚合结果的结构化契约 - IDE 自动补全友好"""
    by_product: pd.DataFrame
    by_region: pd.DataFrame
    by_month: pd.DataFrame
    by_category: pd.DataFrame
    overall: NotRequired[pd.Series]  # 可选字段


@dataclass(frozen=True, slots=True)
class Anomaly:
    """单条异常记录 - 不可变值对象"""
    date: date
    product: str
    region: str
    units: int
    z_score: float

    @property
    def is_spike(self) -> bool:
        """是否为爆单 (正向异常)"""
        return self.z_score > 0


# ---------- 分析函数 ----------
def aggregate(df: pd.DataFrame) -> Aggregations:
    """多维度聚合: 一次性算出所有"切片"指标"""
    metrics = ["units", "revenue", "profit"]
    return Aggregations(
        by_product=df.groupby("product")[metrics].sum().sort_values("revenue", ascending=False),
        by_region=df.groupby("region")[metrics].sum().sort_values("revenue", ascending=False),
        by_month=df.groupby("month")[metrics].sum(),
        by_category=df.groupby("category")[metrics].sum().sort_values("revenue", ascending=False),
    )


def month_over_month(by_month: pd.DataFrame) -> pd.DataFrame:
    """环比增长率: 本月 vs 上月,反映趋势"""
    return by_month.assign(
        revenue_mom_pct=by_month["revenue"].pct_change() * 100,
        profit_mom_pct=by_month["profit"].pct_change() * 100,
    ).round(2)


def detect_anomalies(df: pd.DataFrame, z_threshold: float = 2.0) -> list[Anomaly]:
    """Z-Score 异常检测

    z = (x - μ) / σ ,|z| > 阈值 视为异常 (爆单或崩盘)

    Returns:
        Anomaly 列表 (使用 dataclass 而非裸 DataFrame,类型更明确)
    """
    anomalies: list[Anomaly] = []

    for product, group in df.groupby("product"):
        mean = group["units"].mean()
        std = group["units"].std()
        if std == 0 or pd.isna(std):
            continue

        z_scores = (group["units"] - mean) / std
        outliers = group.assign(z=z_scores).query("abs(z) > @z_threshold")

        anomalies.extend(
            Anomaly(
                date=row.date.date(),
                product=str(product),
                region=row.region,
                units=int(row.units),
                z_score=float(row.z),
            )
            for row in outliers.itertuples(index=False)
        )

    return anomalies
