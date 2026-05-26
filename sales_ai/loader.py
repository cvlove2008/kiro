"""
模块 1: 数据加载与清洗
----------------------
职责: 把"脏数据"变成"干净的、可分析的 DataFrame"
这是所有数据分析项目的第一步,也叫 ETL 的 E 和 T。
"""
import pandas as pd


def load_sales(csv_path: str) -> pd.DataFrame:
    """加载并清洗销售数据"""
    # 1) 读取 CSV
    df = pd.read_csv(csv_path)

    # 2) 类型转换: 日期字符串 -> datetime,方便按月/周分组
    df["date"] = pd.to_datetime(df["date"])

    # 3) 清洗: 去掉空值、负数等明显错误
    df = df.dropna()
    df = df[(df["units"] > 0) & (df["unit_price"] > 0)]

    # 4) 派生字段: 这一步是"特征工程"的雏形
    #    在原始数据基础上算出"营收"和"利润",后面分析直接用
    df["revenue"] = df["units"] * df["unit_price"]
    df["profit"] = (df["unit_price"] - df["cost"]) * df["units"]
    df["month"] = df["date"].dt.to_period("M").astype(str)

    return df.reset_index(drop=True)
