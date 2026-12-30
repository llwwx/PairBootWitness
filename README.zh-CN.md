[English](README.md) · **简体中文** · [持续集成](https://github.com/llwwx/PairBootWitness/actions/workflows/ci.yml)

<img src="assets/banner.zh-CN.svg" alt="PairBootWitness · 每个站点只投一票" width="100%">

**按 ID 配对前后测量值，再按站点重采样，避免同一地点的多个地块重复计权。**

[快速开始](#快速开始) · [集成示例](#集成示例) · [输入与输出](#输入与输出) · [命令行参考](#命令行参考) · [开发验证](#开发验证)

## 一分钟试跑

北部站点有两个样方，南部只有一个。若直接对三个样方重采样，北部权重是南部的两倍。用 `clusters` 可让两站等权。

在仓库根目录用 Python 3.11 或更高版本运行

```bash
python pairbootwitness.py examples/sites.json --json
```

[输入](examples/sites.json) → [完整报告](examples/sites.report.json)，`REVIEW`，退出码 `1`。

<img src="assets/concept.zh-CN.svg" alt="北站均值 +4，南站 −2。等权均值为 +1，95% 区间从 −2 到 +4。" width="100%">

> 宣布效果提升前先看下界。这里仅有两个独立站点，区间下界低于零。

<details>
<summary>查看 JSON 示例</summary>

报告中的 `summary`

```json
{"paired_units":3,"mean_delta":1.0,"ci_lower":-2.0,"ci_upper":4.0,"draws":500,"clusters":2}
```

</details>

## 不同规模的站点如何计权？

用 `clusters` 对象把每个配对 ID 映射到非空站点名。先核对两组 ID 完全一致，再按站点计算 `after − before` 均值。每次有放回抽取与站点数相等的站点均值，至少需要两个站点。点估计和区间都针对**各站点均值的等权平均**。

`details.cluster_means` 中北部均值为 4，南部为 −2。等权结果是 1，省略 `clusters` 按样本计权则为 2。区间下端 −2 低于 `min_lower: 0`。小样例仅展示权重差异，若站点之间也相关，独立性假设仍不成立。

## 为什么用 PairBootWitness

- 行序变化破坏按位置配对。
- 某个样本没有对应项。
- 独立重采样丢失配对关系。

## 工作原理

按唯一的样本 ID 对齐两批观测。配对不完整时报告缺项，避免分别重采样破坏同一样本前后的对应关系。配对完整后，用固定随机种子重采样差值或站点均值。

## 快速开始

在仓库根目录使用 **Python 3.11 或更高版本** 即可运行，只需标准库。

```bash
python pairbootwitness.py examples/clean.json
python -m pip install .
pairbootwitness examples/clean.json --json
```

下一条命令预期返回退出码 1。查看报告即可定位触发复核的原因。

```bash
pairbootwitness examples/flagged.json
```

<img src="assets/demo.zh-CN.svg" alt="PairBootWitness 终端实录，clean.json 退出码 0，flagged.json 退出码 1" width="100%">

## 集成示例

### 只改一处，验证判定边界

在内存中修改通过检查的样例，观察判定如何改变。原文件保持不变。

```python
import json
from pathlib import Path
from pairbootwitness import analyze

path = Path("examples/clean.json")
payload = json.loads(path.read_text(encoding="utf-8"))
assert analyze(payload, path.parent)["ok"]
payload["min_lower"] = 1.5
report = analyze(payload, path.parent)
assert not report["ok"]
print(report["summary"])
```

预期摘要

```json
{
  "paired_units": 2,
  "mean_delta": 1.0,
  "ci_lower": 1.0,
  "ci_upper": 1.0,
  "draws": 200
}
```

### 持续集成检查

安装后可在流水线中运行通过样例并保存 JSON 报告。将输入路径换成自己的文件即可执行相同检查。

```bash
pairbootwitness examples/clean.json --json > report.json
```

## 输入与输出

`before` 与 `after` 均为包含 `id` 和 `value` 的数组，每侧的 ID 不可重复。`draws` 为 100 到 10,000 的整数，`seed` 为非负整数，`confidence` 严格介于 0 和 1 之间。每次的重采样单元数乘以 `draws` 不得超过 2,000,000。可用 `min_lower` 约束区间下端。

下表列出 [clean.json](examples/clean.json) 和 [flagged.json](examples/flagged.json) 的字段。括号内为集合大小，横线表示该样例未提供此字段。

| 输入字段 | clean | flagged |
| --- | --- | --- |
| `before` | 数组 (2) | 数组 (2) |
| `after` | 数组 (2) | 数组 (1) |
| `draws` | `200` | `200` |
| `min_lower` | `0.9` | — |

报告包含版本 `schema_version`、布尔判定 `ok`、摘要 `summary` 和明细 `details`。以下为两份样例的实测摘要。

| 摘要字段 | clean | flagged |
| --- | --- | --- |
| `paired_units` | `2` | — |
| `mean_delta` | `1.0` | — |
| `ci_lower` | `1.0` | — |
| `ci_upper` | `1.0` | — |
| `draws` | `200` | — |
| `before` | — | `2` |
| `after` | — | `1` |
| `matched` | — | `1` |

[clean.report.json](examples/clean.report.json) · [flagged.report.json](examples/flagged.report.json)

## 命令行参考

```text
pairbootwitness [-h] [--version] [--json] input
```

使用 `--json` 输出结构化报告，`--version` 查看版本，`-h` 显示帮助。

| 退出码 | 含义 |
| ---: | --- |
| 0 | 输入通过了所配置的检查。 |
| 1 | 输入有效，检查结果需要复核。请查看 `details`。 |
| 2 | 命令或输入有误。请查看标准错误流后再试。 |

## 适用范围与限制

百分位区间假设重采样单元（配对样本或站点均值）独立且可交换。结果不能证明因果关系。

## 相关项目

[SciPy](https://github.com/scipy/scipy) 支持通用的配对自助法。PairBootWitness 先按样本 ID 核对配对完整性，再用指定的随机种子重采样配对差值或站点均值，计算百分位区间。

## 开发验证

<img src="assets/badges.zh-CN.svg" alt="Python 3.11+，仅用标准库，版本 0.1.0，0BSD" width="490">

仓库的[工作流](.github/workflows/ci.yml)覆盖 Linux、Windows、macOS 和 Python 3.11、3.12。可在干净的环境中从仓库根目录用 Bash 复核。

```bash
python -m pip install build "ruff==0.17.8"
ruff check .
ruff format --check .
python -m build
python -m pip install dist/*.whl
python -m unittest discover -s tests -v
python tools/check_release.py
```

[测试](tests/) · [贡献指南](CONTRIBUTING.md) · [更新记录](CHANGELOG.md)

## 许可证

[Zero-Clause BSD (0BSD)](LICENSE)
