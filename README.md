# Venture Strategist（创业军师）

> A "generate first, judge later" decision engine for startup ideas — 一个把"先生成、后评判"固化的创业商机终审决策工具。

像军师一样：先让多个 skill 按各自标准把点子谋划清楚、产出证据，再按失败率先验判断该不该干。**绝不先定结论再倒推证据。**

[![version](https://img.shields.io/badge/version-5.0.0-orange.svg)](https://github.com/forrestneo/venture-strategist)
[![skills](https://img.shields.io/badge/libs-45-blue.svg)]()
[![license](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)

---

## 为什么存在 / Why

大多数"点子评估"是先有判断再找理由，本质是自我说服。Venture Strategist 反过来：

1. **证据先行** — 没跑出各 skill 的产出之前，禁止给出"可做/不可做"的结论。
2. **结论来自产出** — verdict 的每条理由必须能指回某个 skill 的具体产出，指不回就删掉。
3. **失败率先验** — 从"这件事大概率会死"出发，成功案例当幸存者偏差；必产 kill line + 18 个月现金流测试 + "凭什么是那 1%"。

## 核心工作流 / Workflow

**阶段一 · 生成（产出证据）**
1. 锁定评估对象 → 收敛成具体产品（名字/卖给谁/怎么卖/怎么交付/怎么定价）
2. 调用各 skill 产出 → 用户画像、五维评分、精益画布、六引擎、财务双向验算、竞品尽调
3. 汇总证据 → 证据汇总表
4. 波士顿矩阵定位 → 明星/现金牛/问号/瘦狗象限卡
5. 生成阶段最后一环

**阶段二 · 评判（产出 verdict）**
6. 反共识复核 → 反共识 / 10 倍速 / 别人贪婪警告
7. 红队评委团 → 6 类评委攻击，逐个标 SURVIVE/WOUNDED/KILLED
8. 硬否决扫描 → 6 条红线（跑道<18月、交叉红标≥3、五维<40、无不公平优势、制度红线、瘦狗格）
9. 终审裁决 → 可行/有条件通过/需重验/否决 + 翻案条件 + kill line
10. 三段式交付 → HTML 报告（结论前置）

## 内置资产 / What's inside

| 类别 | 数量 | 说明 |
|---|---|---|
| `references/` | 18 份自建方法论 | 编排/评分/信条/红队/BCG/基准/失败案例/财务/追问/商业模式/PMF/竞品六维/kill line/创始人心理/执行24步/投资人法则/逆向生存法则/第一性原理组合创新 |
| `assets/` | 45 个素材库 / 1151 文件 | 吞并 131 个公开 skill 后去重、去品牌、脱敏重组；每库带 `00-来源与口径卡.md` |
| `templates/` | 2 | 产出包落盘模板、三段式 HTML 报告骨架 |
| `scripts/` | 1 | `verify_finance.py` 纯 stdlib 财务双向验算 |

**研究对象**包括：单伟建（更坏假设法/不看赛道看门槛）、芒格（必败清单/逆向）、段永平（不为清单）、张磊（动态护城河）、朱啸虎（3S/现金流）、江南春（定位五路径）、傅盛（破局点）、刘润（救命→治病→养生/18月现金），以及第一性原理、组合创新、十倍速转折点。所有观点标注"经验性观点非统计规律"+出处时效。

## 安装 / Install

```bash
# 方式一：克隆到 WorkBuddy / Claude 用户级 skills 目录
git clone https://github.com/forrestneo/venture-strategist.git ~/.workbuddy/skills/venture-strategist

# 方式二：下载 zip 解压
# 解压到 ~/.workbuddy/skills/venture-strategist/
```

重启会话即可调用。

## 用法 / Usage

```
用 Venture Strategist 判一下 [某个想法]
```

触发词：`venture-strategist`、`Venture Strategist`、`创业军师`、`先生成再评判`、`判这个点子能不能做`、`创业终审`、`用skill跑一遍再判断`。

## 口径与诚实性 / Honesty

- 所有评分输入假设标 `【待核】`，集中列在产出包末尾。
- 竞品价格多为厂商自报，标注"未经独立审计"。
- 不替用户编造公司、部门、职务、书名、客户名。
- 失败率数字是**保守决策先验**，用于压力测试，主流统计口径不同但方向一致，对外引用标注"非精审计统计"。

## License

MIT — 见 [LICENSE](LICENSE)。素材库 `assets/` 内为公开 skill 重写整合，已去品牌、脱敏联系方式；原方法论版权归各自作者。

---

*Built for [WorkBuddy](https://www.workbuddy.cn/) · by forrestneo*
