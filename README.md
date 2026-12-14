# Qwerty Metrics

基于 Python AST 的代码度量工具，统计圈复杂度、函数行数、类耦合度，输出终端、JSON 与单文件 HTML 可视化报告。运行时零第三方依赖，仅使用标准库。

## 功能

| 能力 | 说明 |
| --- | --- |
| 圈复杂度 CC | 函数/方法级判定点计数，覆盖 if/for/while/except/assert/条件表达式、布尔运算、match 分支、推导式条件 |
| 函数行数 | 物理行数、逻辑行数、嵌套深度、参数个数 |
| 类耦合度 CBO | 可解析的类引用去重计数，含继承、注解、构造与调用；同时给出模块 Ce/Ca 与不稳定性 |
| 风险分级 | 按 CC 与函数行数取更严重一档，分为低/中/高/极高 |
| 健康分 | 由复杂度、超长函数、高耦合与文件规模加权扣分，0-100 |
| 报告 | 终端表格、JSON、自包含 HTML（SVG 图表、表格排序与筛选） |

度量结果统一落在结构体 `QwertyMetricResult`（`qwerty/models.py`），作为所有报告格式的唯一数据源。

## 安装

```bash
python -m pip install -e .
```

需要 Python 3.10 及以上版本。

## 使用

```bash
qwerty <路径>                      # 终端报告
qwerty <路径> -f json              # JSON 输出到标准输出
qwerty <路径> -f html -o report.html
qwerty <路径> --top 30 --exclude "tests/*"
python -m qwerty <路径>            # 未安装时直接运行
```

常用参数：

| 参数 | 说明 |
| --- | --- |
| `path` | 待分析的文件或目录，默认当前目录 |
| `-f, --format` | `text` / `json` / `html` |
| `-o, --output` | 输出文件；`html` 未指定时写入 `qwerty-report.html` |
| `--top` | 热点榜单条数，默认 15 |
| `--exclude` | 按相对路径通配排除，可重复 |

退出码：`0` 正常，`1` 未找到可分析文件，`2` 路径不存在。

## 项目结构

```
qwerty/
  analyzer.py            扫描编排、定义遍历、聚合统计
  discover.py            文件发现、排除规则、模块名推导
  models.py              QwertyMetricResult 等数据结构
  rules.py               阈值、风险分级、健康分
  metrics/cyclomatic.py  圈复杂度与嵌套深度
  metrics/lines.py       物理行/逻辑行统计
  metrics/coupling.py    类引用解析
  reporters/             text / json / html 报告
  cli.py                 命令行入口
examples/sample_project/ 演示用小型项目
examples/qwerty-report.html 演示报告
tests/                   27 项 pytest 用例
docs/大作业报告.md        课程论文（含分工与提交规划）
```

## 测试

```bash
python -m pytest -q
```

## 四人分工与提交规划

评分中的平时成绩按 GitHub 提交记录计算，建议组长建仓后开四个分支，每个功能点单独提交，避免一次性大提交。

| 成员 | 负责模块 | 建议提交内容 | 建议提交数 |
| --- | --- | --- | --- |
| 组长 A | `models.py`、`rules.py`、`analyzer.py`、`discover.py` | 数据模型、阈值规则、扫描编排、聚合统计、README | 8-10 |
| 成员 B | `metrics/cyclomatic.py`、`metrics/lines.py` | 判定点遍历、嵌套深度、行数统计及对应单元测试 | 6-8 |
| 成员 C | `metrics/coupling.py`、导入解析 | 类引用解析、Ce/Ca 计算、耦合用例与跨模块用例 | 6-8 |
| 成员 D | `reporters/`、`cli.py`、`examples/` | 终端报告、JSON、HTML 可视化、CLI 参数、示例项目 | 8-10 |

建议提交信息格式：`feat(metrics): 支持 match 分支复杂度统计`、`test(coupling): 补充相对导入解析用例`、`docs(report): 完成测试章节`。

## 指标口径

- 圈复杂度 = 判定点数量 + 1；嵌套函数与 lambda 单独度量，不重复计入外层。
- 类耦合度只统计可解析的类引用：项目内定义的类、导入的首字母大写符号、模块属性形式的类；排除内置类、`self`/`cls`、`typing` 泛型名。
- 健康分与风险阈值见 [rules.py](qwerty/rules.py) 与报告中的「指标口径」卡片。
