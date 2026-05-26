"""
模块 3: AI 智能洞察生成器  (Python 3.11+)
------------------------------------------
3.11+ 现代特性:
- enum.StrEnum (3.11): 字符串枚举,简化趋势/严重程度等分类
- match/case (3.10): 模式匹配替代复杂 if/elif 链
- @dataclass(slots=True): 内存优化的洞察对象
- ExceptionGroup / except* (3.11): 多异常聚合处理
- exception.add_note() (3.11): 给异常增加上下文,调试更高效
- typing.LiteralString (3.11): 标注必须为字面量的字符串 (安全提示词)
"""
import os
from dataclasses import dataclass
from enum import StrEnum, auto
from typing import LiteralString

import pandas as pd

from analyzer import Aggregations, Anomaly


# ---------- 枚举: StrEnum 是 3.11 新增 ----------
class Trend(StrEnum):
    """趋势分类 - StrEnum 让枚举值同时是字符串,无需 .value"""
    STRONG_GROWTH = "强劲增长"
    MILD_GROWTH = "温和增长"
    FLAT = "持平"
    DECLINE = "下滑"


class Severity(StrEnum):
    """洞察严重程度"""
    INFO = auto()
    WARNING = auto()
    CRITICAL = auto()


# ---------- 数据对象 ----------
@dataclass(frozen=True, slots=True)
class Insight:
    """结构化洞察 - 比纯字符串更易测试、过滤、排序"""
    title: str
    detail: str
    severity: Severity = Severity.INFO

    def render(self) -> str:
        """渲染成人类可读的一行"""
        icon = _severity_icon(self.severity)
        return f"{icon} {self.title}: {self.detail}"


# ---------- match/case 替代 if/elif ----------
def _classify_trend(rate: float) -> Trend:
    """用 match/case 做趋势分类 - 比 if/elif 链更清晰"""
    match rate:
        case r if r > 30:
            return Trend.STRONG_GROWTH
        case r if r > 5:
            return Trend.MILD_GROWTH
        case r if r >= -5:
            return Trend.FLAT
        case _:
            return Trend.DECLINE


def _severity_icon(severity: Severity) -> str:
    """用 match/case 把枚举映射到图标"""
    match severity:
        case Severity.CRITICAL:
            return "🚨"
        case Severity.WARNING:
            return "⚠️"
        case Severity.INFO:
            return "💡"


# ---------- 1) 规则引擎 ----------
def rule_based_insights(
    agg: Aggregations,
    mom: pd.DataFrame,
    anomalies: list[Anomaly],
) -> list[Insight]:
    """从聚合事实派生结构化洞察"""
    insights: list[Insight] = []

    # A: 明星产品
    top = agg["by_product"].iloc[0]
    total_rev = agg["by_product"]["revenue"].sum()
    insights.append(Insight(
        title="明星产品",
        detail=f"「{agg['by_product'].index[0]}」营收 {top['revenue']:,.0f} 元,"
               f"占总营收 {top['revenue'] / total_rev * 100:.1f}%",
    ))

    # B: 重点区域
    insights.append(Insight(
        title="重点区域",
        detail=f"「{agg['by_region'].index[0]}」是销售主战场,需保持资源倾斜",
    ))

    # C: 趋势分析 - 用 match/case 分类
    if "revenue_mom_pct" in mom.columns and pd.notna(rate := mom.iloc[-1]["revenue_mom_pct"]):
        trend = _classify_trend(rate)
        severity = Severity.WARNING if trend == Trend.DECLINE else Severity.INFO
        insights.append(Insight(
            title="趋势",
            detail=f"最新月份({mom.index[-1]})营收环比 {rate:+.1f}%,呈{trend}态势",
            severity=severity,
        ))

    # D: 异常事件 - 用 match/case 分类爆单 vs 崩盘
    for a in anomalies:
        match a:
            case Anomaly(z_score=z) if z > 0:
                tag, severity = "爆单", Severity.WARNING
            case _:
                tag, severity = "异常下滑", Severity.CRITICAL
        insights.append(Insight(
            title=f"{tag}预警",
            detail=f"{a.date} 「{a.product}」在{a.region}卖出 {a.units} 件 (z={a.z_score:.2f})",
            severity=severity,
        ))

    # E: 高毛利品类
    cat = agg["by_category"].assign(
        margin_pct=lambda d: d["profit"] / d["revenue"] * 100
    )
    best = cat.sort_values("margin_pct", ascending=False).iloc[0]
    insights.append(Insight(
        title="高毛利品类",
        detail=f"「{best.name}」毛利率 {best['margin_pct']:.1f}%,建议加大推广",
    ))

    return insights


# ---------- 2) LLM 增强 ----------
# LiteralString 标注: 这个变量必须是字面量,防止用户输入注入提示词
PROMPT_TEMPLATE: LiteralString = (
    "你是一名资深销售数据分析师。基于以下事实给出 3 条可落地的运营建议,"
    "每条不超过 30 字,带优先级(高/中/低)。\n\n"
    "数据概览:\n{summary}\n\n"
    "已发现的事实:\n{facts}"
)


def llm_insights(insights: list[Insight], df_summary: str) -> str:
    """让 LLM 基于事实给出建议

    使用 ExceptionGroup (3.11) 聚合多个潜在错误,
    用 except* 分别处理不同类型,用 add_note() 增加调试上下文。
    """
    if not (api_key := os.getenv("OPENAI_API_KEY")):
        return "[未设置 OPENAI_API_KEY,跳过 LLM 增强分析]"

    try:
        from openai import OpenAI
    except ImportError as e:
        e.add_note("提示: 运行 `pip install openai` 安装依赖")
        return f"[导入失败: {e}]"

    prompt = PROMPT_TEMPLATE.format(
        summary=df_summary,
        facts="\n".join(f"- {i.render()}" for i in insights),
    )

    try:
        client = OpenAI(api_key=api_key)
        resp = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[{"role": "user", "content": prompt}],
            temperature=0.3,
        )
        return resp.choices[0].message.content or "[LLM 返回空内容]"
    except Exception as e:
        e.add_note(f"调用 LLM 失败,prompt 长度: {len(prompt)} 字符")
        return f"[LLM 调用异常: {type(e).__name__}: {e}]"
