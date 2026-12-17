# 谈判专家（negotiation-expert）v1.2.0

可审计的谈判作战 Skill：会前策略、会中应对、会后纪要审计、艰难对话脚本。

> **免责：** 提供谈判结构化方法，**不构成法律、税务、证券或劳动法律意见**。重大合同请咨询持证专业人士。

## 3 分钟上手

1. 安装本包（Cursor skills 目录或 技能市场）。  
2. 发送：`帮我准备明天和供应商谈降价`（可补充预算/底线/对方立场；没有就写「待定」）。  
3. 若要审计，附上纪要或运行：  
   `python scripts/deal_room_audit.py --input assets/demo-transcript.txt --format markdown`  
   （脚本是**关键词初筛**，须结合上下文复核，不判断动机。）

## 安装

- **Cursor**：将本目录复制到 Cursor skills 目录（或通过 技能市场 安装）。  
- **技能市场**：上传发布包 zip（根目录含 `SKILL.md`）。  

## 快速用法

1. 说明议题、目标、已知底线/对方立场（没有就说「待定」）。  
2. 需要审计时附上纪要文件或粘贴对话。  
3. 可指定模式：`快速` / `标准` / `专业` / `脚本` / `审计`。  

## 离线审计与健康检查

```bash
python scripts/deal_room_audit.py --input assets/demo-transcript.txt --format markdown
python scripts/smoke_test.py
python scripts/package_health_check.py
```

依赖：Python 3.9+ 标准库。

## 限制

- 不提供法律意见，不代理劳动仲裁。  
- 不自动外发邮件或签署合同。  
- 不教唆欺诈或伪造稀缺。  
- 案例卡为方法触发提示，**不是**未公开交易内幕或完整史实记录。  

## 技能市场 / TRACE

上架前评测见 `listing/TRACE-prelisting-evaluation.md`。当前 TRACE 复评：**92/100，建议上架**；发布后 2 周内补对话抽检日志。

## 参考技能整合

本包整合 `参考技能/` 下六包能力。对照表见 `qa/reference-skills-inheritance.md`。  
厚资产包括：negotiator 话术/理论/清单、deal-room 成交协议与示例+审计脚本、assistant 三层全框架、strategy-generator 策略版式、self-ent 快速模板等。

## 版本

1.2.0 — **实质迁入六包参考技能厚资产**，模式绑定加载路由。  
1.1.0 — PRD/蒸馏知识加厚：启发式与张力、三层摘要、时间线近窗。  
1.0.0 — 首发：五模式路由、成交协议摘要、审计脚本、QA/TRACE 材料。
