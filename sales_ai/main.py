"""
主程序: 串联整个数据分析 AI 流程  (Python 3.11+)
================================================
3.11+ 现代特性:
- pathlib.Path 全程替代字符串拼接
- match/case 用于结构化输出格式化
- 原生泛型类型注解
- f-string 嵌套表达式 (3.12 进一步强化)

流程:
   CSV 数据 → loader → analyzer → insighter → 报告
"""
from pathlib import Path

from analyzer import Anomaly, aggregate, detect_anomalies, month_over_month
from insighter import Insight, Severity, llm_insights, rule_based_insights
from loader import load_sales


SEPARATOR = "=" * 60


def _print_section(title: str) -> None:
    print(f"\n{SEPARATOR}\n{title}\n{SEPARATOR}")


def _format_anomalies(anomalies: list[Anomaly]) -> str:
    """用 match/case 处理空/非空两种情况"""
    match anomalies:
        case []:
            return "无明显异常"
        case items:
            lines = [
                f"  - {a.date} {a.product:<12} {a.region}  units={a.units:<4} z={a.z_score:+.2f}"
                for a in items
            ]
            return "\n".join(lines)


def _group_by_severity(insights: list[Insight]) -> dict[Severity, list[Insight]]:
    """按严重程度分组,使用 dict 推导式 + 默认值"""
    result: dict[Severity, list[Insight]] = {s: [] for s in Severity}
    for ins in insights:
        result[ins.severity].append(ins)
    return result


def run(csv_path: Path) -> None:
    # Step 1: 加载
    df = load_sales(csv_path)
    print(
        f"✅ 加载完成: {len(df)} 条记录,时间范围 "
        f"{df['date'].min().date()} ~ {df['date'].max().date()}"
    )

    # Step 2: 分析
    agg = aggregate(df)
    mom = month_over_month(agg["by_month"])
    anomalies = detect_anomalies(df, z_threshold=2.0)

    _print_section("📊 各产品销售汇总")
    print(agg["by_product"])

    _print_section("📈 月度环比趋势")
    print(mom)

    _print_section("🔍 异常交易")
    print(_format_anomalies(anomalies))

    # Step 3: 规则引擎洞察 - 按严重程度分组展示
    insights = rule_based_insights(agg, mom, anomalies)
    _print_section("🤖 AI 洞察报告 (规则引擎)")
    grouped = _group_by_severity(insights)
    for severity in (Severity.CRITICAL, Severity.WARNING, Severity.INFO):
        for ins in grouped[severity]:
            print(ins.render())

    # Step 4: LLM 增强 (可选)
    _print_section("🧠 LLM 运营建议 (可选)")
    summary = (
        f"产品数 {df['product'].nunique()},"
        f"区域数 {df['region'].nunique()},"
        f"总营收 {df['revenue'].sum():,.0f} 元"
    )
    print(llm_insights(insights, summary))


if __name__ == "__main__":
    csv_path = Path(__file__).parent / "data" / "sales.csv"
    run(csv_path)
