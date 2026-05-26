"""
主程序: 串联整个数据分析 AI 流程
=================================
流程图:
   CSV 数据
      │
      ▼
  [loader] 加载 + 清洗 + 特征工程
      │
      ▼
  [analyzer] 多维聚合 + 环比 + 异常检测
      │
      ▼
  [insighter] 规则引擎洞察 (+ 可选 LLM 增强)
      │
      ▼
   报告输出
"""
from pathlib import Path
from loader import load_sales
from analyzer import aggregate, month_over_month, detect_anomalies
from insighter import rule_based_insights, llm_insights


def run(csv_path: str):
    # Step 1: 加载
    df = load_sales(csv_path)
    print(f"✅ 加载完成: {len(df)} 条记录,时间范围 "
          f"{df['date'].min().date()} ~ {df['date'].max().date()}\n")

    # Step 2: 分析
    agg = aggregate(df)
    mom = month_over_month(agg["by_month"])
    anomalies = detect_anomalies(df, z_threshold=2.0)

    print("📊 各产品销售汇总:")
    print(agg["by_product"], "\n")

    print("📈 月度环比趋势:")
    print(mom, "\n")

    print("🔍 异常交易:")
    print(anomalies if not anomalies.empty else "无明显异常", "\n")

    # Step 3: 洞察生成
    insights = rule_based_insights(agg, mom, anomalies)
    print("=" * 50)
    print("🤖 AI 洞察报告 (规则引擎)")
    print("=" * 50)
    for i, s in enumerate(insights, 1):
        print(f"{i}. {s}")

    # Step 4: 可选 - LLM 增强
    print("\n" + "=" * 50)
    print("🧠 LLM 运营建议 (可选)")
    print("=" * 50)
    summary = f"产品数 {df['product'].nunique()},区域数 {df['region'].nunique()}," \
              f"总营收 {df['revenue'].sum():,.0f} 元"
    print(llm_insights(insights, summary))


if __name__ == "__main__":
    csv = Path(__file__).parent / "data" / "sales.csv"
    run(str(csv))
