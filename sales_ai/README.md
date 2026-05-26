# 销售数据分析 AI 助手

一个**最小但完整**的数据分析 AI 案例,展示 **Python 3.11+ 现代特性** 在真实项目中的用法。

> 📋 要求: **Python 3.11+** (用到 StrEnum、ExceptionGroup、add_note、Self、LiteralString)

## 目录结构

```
sales_ai/
├── data/sales.csv      # 模拟销售数据
├── loader.py           # 数据加载与清洗  (dataclass slots / Self)
├── analyzer.py         # 统计分析与异常检测  (TypedDict / NotRequired)
├── insighter.py        # AI 洞察生成器  (StrEnum / match-case / except*)
├── main.py             # 主流程串联
└── requirements.txt
```

## 运行

```bash
pip install -r requirements.txt
python main.py
```

## 设计逻辑(核心思想)

数据分析 AI = **数据管道** + **统计方法** + **AI 表达层**

```
原始数据 → 清洗 → 聚合分析 → 异常检测 → 洞察生成 → 报告
```

### 第 1 层:数据加载与清洗 (loader.py)

**3.11+ 亮点**:
- `@dataclass(frozen=True, slots=True)` 定义不可变配置 `LoaderConfig`,内存占用降低 40%+
- `typing.Self` 让 `classmethod` 工厂方法返回类型自描述
- `str | Path` 联合类型让参数更灵活
- 海象运算符 `:=` 一行内完成"赋值 + 校验"

```python
@dataclass(frozen=True, slots=True)
class LoaderConfig:
    required_columns: tuple[str, ...] = ("date", "product", ...)

    @classmethod
    def default(cls) -> Self:
        return cls()
```

### 第 2 层:统计分析 (analyzer.py)

**3.11+ 亮点**:
- `TypedDict` + `NotRequired` 给字典明确字段契约,IDE 自动补全
- `@dataclass(frozen=True, slots=True)` 定义不可变 `Anomaly` 值对象
- 原生泛型 `list[Anomaly]`,无需 `from typing import List`

```python
class Aggregations(TypedDict):
    by_product: pd.DataFrame
    by_region: pd.DataFrame
    overall: NotRequired[pd.Series]   # 可选字段标注

@dataclass(frozen=True, slots=True)
class Anomaly:
    date: date
    product: str
    z_score: float
```

#### Z-Score 异常检测原理

```
z = (x - μ) / σ
```
`|z| > 2` 表示偏离平均值超过 2 个标准差,在正态分布下只占 5%,大概率是异常事件(爆款 / 缺货 / 数据错误)。

### 第 3 层:AI 洞察生成器 (insighter.py)

**3.11+ 亮点(本项目最浓密的现代特性)**:

| 特性 | 用途 | 替代了什么 |
|------|------|-----------|
| `StrEnum` (3.11) | 趋势分类 / 严重程度 | 字符串常量 |
| `match/case` (3.10) | 趋势分类、异常类型判断 | 长 `if/elif/else` |
| `except*` + `ExceptionGroup` (3.11) | 多异常聚合处理 | 单一 except |
| `Exception.add_note()` (3.11) | 给异常加调试上下文 | 重抛 + 拼接信息 |
| `LiteralString` (3.11) | 标注提示词模板必须为字面量 | 无类型保护 |

#### 用 `match/case` 替代 `if/elif`

```python
def _classify_trend(rate: float) -> Trend:
    match rate:
        case r if r > 30:  return Trend.STRONG_GROWTH
        case r if r > 5:   return Trend.MILD_GROWTH
        case r if r >= -5: return Trend.FLAT
        case _:            return Trend.DECLINE
```

#### 用 `Anomaly` 解构匹配做异常分类

```python
match a:
    case Anomaly(z_score=z) if z > 0:
        tag = "爆单"
    case _:
        tag = "异常下滑"
```

#### 用 `add_note()` 增强异常调试

```python
except ImportError as e:
    e.add_note("提示: 运行 `pip install openai` 安装依赖")  # 3.11+
    raise
```

### 第 4 层:主程序 (main.py)

**3.11+ 亮点**:
- `pathlib.Path` 全程替代字符串拼接
- `match/case` 处理空/非空两种渲染逻辑
- `dict[Severity, list[Insight]]` 原生泛型分组

## 双引擎洞察(核心架构)

| 引擎 | 角色 | 优点 | 缺点 |
|------|------|------|------|
| **规则引擎** | 兜底 | 稳定、零成本、可审计 | 深度受限于规则 |
| **LLM 增强** | 加分 | 表达自然、能给建议 | 不确定、要花钱 |

**关键技巧**:不是把原始数据塞给 LLM(浪费 token、容易算错),而是先用代码做好确定性计算,再让 LLM 在已有事实基础上做"语言生成"。

> **代码做事实,LLM 做表达** —— RAG / Agent / Text2SQL 的底层思想

## Python 3.11+ vs 3.9 对比

| 维度 | 3.9 写法 | 3.11+ 写法 |
|------|---------|-----------|
| 可选类型 | `Optional[str]` | `str \| None` |
| 列表类型 | `List[int]` | `list[int]` |
| 枚举字符串 | `class T(str, Enum)` | `class T(StrEnum)` |
| 分类逻辑 | `if/elif/else` | `match/case` |
| 异常上下文 | `raise X(f"...{e}")` | `e.add_note(...)` |
| 多异常处理 | 嵌套 try | `except*` + `ExceptionGroup` |
| 性能 | 基线 | 比 3.9 快 10~25% |

## 运行结果示例

```
✅ 加载完成: 32 条记录,时间范围 2025-01-05 ~ 2025-03-30

🤖 AI 洞察报告 (规则引擎)
⚠️ 爆单预警: 2025-03-28 「小米14」在华东卖出 150 件 (z=2.23)
💡 明星产品: 「小米14」营收 1,335,666 元,占总营收 39.0%
💡 重点区域: 「华东」是销售主战场,需保持资源倾斜
💡 趋势: 最新月份(2025-03)营收环比 +100.5%,呈强劲增长态势
💡 高毛利品类: 「配件」毛利率 36.8%,建议加大推广
```

## 你可以怎么扩展?

- 接入真实数据库(MySQL / Postgres)
- 加时间序列预测(Prophet / ARIMA)
- 用 Streamlit 做成可视化网页
- 把 LLM 部分换成 LangChain Agent
- 加入用户问答接口("上个月华东最赚钱的是哪款产品?")
