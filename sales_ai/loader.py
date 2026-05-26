"""
模块 1: 数据加载与清洗  (Python 3.11+)
--------------------------------------
职责: 把"脏数据"变成"干净的、可分析的 DataFrame"

3.11+ 现代特性:
- 原生泛型类型注解 (PEP 585): list[str] / dict[str, ...]
- pathlib.Path 作为参数类型,接受 str | Path
- @dataclass(slots=True) 定义不可变配置对象,内存更省、属性访问更快
- typing.Self 让 classmethod 返回类型自描述
"""
from dataclasses import dataclass, field
from pathlib import Path
from typing import Self

import pandas as pd


@dataclass(frozen=True, slots=True)
class LoaderConfig:
    """加载器配置: 不可变 + slots 优化内存

    使用 frozen=True 保证配置一旦创建不可修改 (线程安全)
    使用 slots=True 替代 __dict__,内存占用降低 40%+
    """
    required_columns: tuple[str, ...] = (
        "date", "product", "category", "region",
        "units", "unit_price", "cost",
    )
    drop_negative_price: bool = True
    drop_zero_units: bool = True

    @classmethod
    def default(cls) -> Self:
        """工厂方法,Self 类型让子类继承时返回正确类型"""
        return cls()


def load_sales(csv_path: str | Path, config: LoaderConfig | None = None) -> pd.DataFrame:
    """加载并清洗销售数据

    Args:
        csv_path: CSV 文件路径,接受 str 或 Path
        config:   加载配置,None 时使用默认配置

    Returns:
        清洗 + 派生字段后的 DataFrame
    """
    config = config or LoaderConfig.default()
    path = Path(csv_path)

    # 1) 读取 CSV
    if not path.exists():
        raise FileNotFoundError(f"销售数据文件不存在: {path}")
    df = pd.read_csv(path)

    # 2) 列校验 - 用集合差集快速找出缺失列
    if missing := set(config.required_columns) - set(df.columns):
        raise ValueError(f"CSV 缺少必需列: {sorted(missing)}")

    # 3) 类型转换
    df["date"] = pd.to_datetime(df["date"])

    # 4) 清洗
    df = df.dropna()
    if config.drop_zero_units:
        df = df[df["units"] > 0]
    if config.drop_negative_price:
        df = df[df["unit_price"] > 0]

    # 5) 特征工程 - 把"交易记录"升级为"业务指标"
    df = df.assign(
        revenue=df["units"] * df["unit_price"],
        profit=(df["unit_price"] - df["cost"]) * df["units"],
        month=df["date"].dt.to_period("M").astype(str),
    )

    return df.reset_index(drop=True)
