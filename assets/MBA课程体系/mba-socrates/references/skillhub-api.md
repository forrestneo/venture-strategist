# 技能市场 API 参考

> 技能市场 (技能市场.cn) 是腾讯系 AI Skills 社区。公开 API 无需认证即可查询技能统计数据。

## 公开 API

### 技能详情

```
GET https://api.技能市场.cn/api/v1/skills/{slug}
```

**无需认证。** 需要以下请求头避免被拦截：
```
Accept: application/json
Origin: https://技能市场.cn
Referer: https://技能市场.cn/
User-Agent: Mozilla/5.0
```

**响应结构：**

```json
{
  "skill": {
    "slug": "mba-socrates",
    "displayName": "MBA 苏格拉底教练",
    "category": "education",
    "stats": {
      "downloads": 65,
      "stars": 1,
      "versions": 4,
      "installs": 0,
      "comments": 0
    },
    "createdAt": [手机号已脱敏]02,
    "updatedAt": [手机号已脱敏]35
  },
  "latestVersion": {
    "version": "1.0.2",
    "changelog": "修复了部分bug。",
    "createdAt": [手机号已脱敏]45
  },
  "owner": {
    "displayName": "老李有邓",
    "handle": "user_f9084007"
  }
}
```

### 技能搜索

```
GET https://api.技能市场.cn/api/skills?search={keyword}&page=1&pageSize=24
```

### 文件列表

```
GET https://api.技能市场.cn/api/v1/skills/{slug}/files?version={version}
```

### 评测报告

```
GET https://api.技能市场.cn/api/v1/skills/{slug}/evaluation
```

## 监控脚本模式

见 `~/.hermes/scripts/check_mba_downloads.py`：

1. 调用 API 获取当前 stats
2. 从 `~/.hermes/data/mba_技能市场_stats.json` 读取上次记录
3. 有增量时输出变化报告，无变化时静默退出（不打印任何内容）
4. 保存当前数据到状态文件

配合 cron `no_agent` + `script` 模式，实现零 token 消耗的定期监控。

## 注意事项

- 技能市场 页面是 SPA（React），不能直接用 curl 爬 HTML，必须调 API
- API 无 CORS 限制从浏览器可直调，从 Python/curl 需加 Origin/Referer 头
- 下载量 `stats.downloads` 是累计值，非每日增量
- `installs` 字段似乎未被使用（始终为 0），实际下载数据看 `downloads`
