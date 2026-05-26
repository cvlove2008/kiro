"""
模块 3: AI 智能洞察生成器
-------------------------
职责: 把"数字事实"翻译成"人话洞察"。

两种实现:
1) 规则引擎(rule-based): 不依赖外部 API,确定性强,适合生产环境兜底
2) LLM 增强(可选):     调用大模型,生成更自然、更深入的分析建议

真正的"数据分析 AI"通常是两者结合:
  规则保证不出错 + LLM 提升表达力和发现新视角
"""
from __future__ import annotations
import os
import pandas as pd


# ---------- 1) 规则引擎: 把数据变成结构化洞察 ----------
def rule_based_insights(agg: dict, mom: pd.DataFrame, anomalies: pd.DataFrame) -> list[str]:
    insights = []

    # 洞察 A: 明星产品
    top_product = agg["by_product"].index[0]
    top_rev = agg["by_product"].iloc[0]["revenue"]
    total_rev = agg["by_product"]["revenue"].sum()
    insights.append(
        f"明星产品: 「{top_product}」营收 {top_rev:,.0f} 元,"
        f"占总营收 {top_rev / total_rev * 100:.1f}%。"
    )

    # 洞察 B: 区域分布
    top_region = agg["by_region"].index[0]
    insights.append(f"重点区域: 「{top_region}」是销售主战场,需保持资源倾斜。")

    # 洞察 C: 趋势分析
    if "revenue_mom_%" in mom.columns:
        last = mom.iloc[-1]
        rate = last["revenue_mom_%"]
        if pd.notna(rate):
            trend = "强劲增长" if rate > 10 else ("温和增长" if rate > 0 else "下滑")
            insights.append(
                f"趋势: 最新月份({mom.index[-1]})营收环比 {rate:+.1f}%,呈{trend}态势。"
            )

    # 洞察 D: 异常事件
    if not anomalies.empty:
        for _, row in anomalies.iterrows():
            tag = "爆单" if row["z"] > 0 else "异常下滑"
            insights.append(
                f"⚠️ {tag}预警: {row['date'].date()} 「{row['product']}」"
                f"在{row['region']}卖出 {row['units']} 件 (z={row['z']:.2f})。"
            )

    # 洞察 E: 利润率最高品类
    cat = agg["by_category"].copy()
    cat["margin_%"] = cat["profit"] / cat["revenue"] * 100
    best_margin = cat.sort_values("margin_%", ascending=False).iloc[0]
    insights.append(
        f"高毛利品类: 「{best_margin.name}」毛利率 {best_margin['margin_%']:.1f}%,"
        f"建议加大推广。"
    )

    return insights


# ---------- 2) LLM 增强(可选): 让 AI 给出更深的分析 ----------
def llm_insights(insights: list[str], df_summary: str) -> str:
    """
    把规则引擎产出的事实喂给 LLM,让它给出"建议"。
    注意: 这一步是可选的。没有 API key 也能跑前面所有分析。
    """
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        return "[未设置 OPENAI_API_KEY,跳过 LLM 增强分析]"

    try:
        from openai import OpenAI
    except ImportError:
        return "[未安装 openai 包,跳过 LLM 增强分析]"

    client = OpenAI(api_key=api_key)
    prompt = (
        "你是一名资深销售数据分析师。基于以下事实给出 3 条可落地的运营建议,"
        "每条不超过 30 字,带优先级(高/中/低)。\n\n"
        f"数据概览:\n{df_summary}\n\n"
        f"已发现的事实:\n" + "\n".join(f"- {x}" for x in insights)
    )
    resp = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[{"role": "user", "content": prompt}],
        temperature=0.3,
    )
    return resp.choices[0].message.content
