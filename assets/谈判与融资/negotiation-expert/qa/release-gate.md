# 发布门禁 release-gate

## 结构
- [x] SKILL.md + 可解析 YAML  
- [x] name=negotiation-expert  
- [x] package.json / _meta.json 版本 1.0.0 一致  
- [x] references/assets/scripts/qa/listing 非空  
- [ ] zip 由 pack-skill 生成且无 .DS_Store（打包时勾）  

## 内容
- [x] description 含触发与排除  
- [x] 红线与输出契约  
- [x] 审计脚本可运行  
- [x] source-map / playbook / phrasebook / prd-audit  
- [x] 回归 Prompt ≥30  

## 安全
- [x] 无密钥/绝对路径/真实客户名  
- [x] demo 为合成对话  

## 完成态声明
- 结构合规：打包验证通过后勾选  
- 专业深度：source-map ≥80% 已声明达标  
