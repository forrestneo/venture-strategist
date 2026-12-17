# HTML 报告与地图标注指南

本技能除 Markdown/Word 报告外，还能产出一份**自包含 HTML 报告**：单文件、图片内嵌、
离线可看、手机可读，适合直接发给决策者。核心亮点是**把铺位与竞品标注在真实地图上**。

## 一、地图标注怎么做（高德静态地图）

用高德地图静态地图接口生成带标记的图片，无需前端开发：

```bash
# 环境变量 AMAP_KEY 需已配置
curl -s -G "https://restapi.amap.com/v3/staticmap" \
  --data-urlencode "location=109.000936,34.306956" \
  --data-urlencode "markers=large,0xFF0000,A:109.000936,34.306956|mid,0x1E90FF,B:109.000491,34.306821" \
  --data "zoom=16&size=750*500&scale=1&key=$AMAP_KEY" -o map.png
```

**参数要点**：

| 参数 | 说明 |
|------|------|
| `location` | 地图中心经纬度（`经度,纬度`，GCJ-02）。用高德 `place/text` 或 `place/around` 拿到 |
| `zoom` | 14=片区全景，16=商圈，18=单排铺位细节 |
| `size` | 宽*高，`scale=2` 时上限 512×384（高分屏用） |
| `markers` | `尺寸,颜色,标签:经纬度`，多组用 `|` 分隔。尺寸 `large/mid/small`，颜色 `0xRRGGBB`，标签仅单字符（A–Z、0–9） |

**约定**：目标铺位用**红色 large + A**，直接竞品用**蓝色 mid + B/C/D…**，
其他相关点用**灰色 mid**。地图上只出现字母，中文名称放在 HTML 图例里
（静态地图不支持中文标签，别试图往图里叠中文）。

**多张图**：建议出一张 `zoom=16` 的商圈全景 + 一张 `zoom=18` 的铺位细节图。

**一键打开链接**：HTML 中提供 `https://uri.amap.com/marker?position=经度,纬度&name=铺位名`，
点击可在高德地图 App/网页中查看该点。

## 二、取坐标的常用接口

```bash
# 1) 按名称查 POI（拿目标铺位坐标）
curl -s -G "https://restapi.amap.com/v3/place/text" \
  --data-urlencode "keywords=辣子曰 麻辣烫冒菜" --data-urlencode "city=西安" \
  --data "offset=10&key=$AMAP_KEY"

# 2) 周边检索（拿竞品与数量，count 即该半径内的门店总数）
curl -s -G "https://restapi.amap.com/v3/place/around" \
  --data-urlencode "location=109.000936,34.306956" \
  --data-urlencode "keywords=火锅" --data "radius=1000&offset=25&key=$AMAP_KEY"
```

`place/around` 返回的 `count` 字段可直接用作"竞品密度"的分母，很有说服力；
每个 POI 的 `location` 字段即为标注所需坐标。

## 三、生成 HTML 报告

先准备数据 JSON（见下），再调用脚本：

```bash
python3 scripts/generate_report_html.py --input report.json --asset-dir ./maps -o 评估报告.html
```

脚本把地图图片转成 base64 内嵌，产出**单文件 HTML**，无需外链、离线可看。

## 四、数据 JSON 结构

```json
{
  "title": "标题",
  "date": "2026年9月10日",
  "stage": "桌面评估",
  "site": {"name": "铺位名", "address": "地址", "location": "经度,纬度"},
  "conclusion": "谨慎偏不推荐",
  "conclusion_level": "warn",
  "summary": "结论说明，可含 <b>加粗</b>",
  "highlights": ["要点1", "要点2"],
  "metrics": [{"label": "1km内火锅店", "value": "62 家", "trend": "bad"}],
  "maps": [{"img": "map.png", "caption": "图注"}],
  "legend": [{"code": "A", "name": "目标铺位", "color": "#e53935"}],
  "competitors": [{"name": "店名", "distance": "150m", "note2": "人均59", "note": "说明"}],
  "financial": {"rows": [{"k": "租售比", "v": "13.49%", "judge": "合理", "level": "ok"}], "note": "假设说明"},
  "scores": {"M": {"name": "商圈与客群", "weight": 22, "score": 4, "level": "ok", "note": "…"}},
  "total": {"score": 61.6, "grade": "谨慎", "level": "warn"},
  "risks": [{"risk": "…", "basis": "…", "consequence": "…", "advice": "…"}],
  "next_steps": ["…"],
  "sources": ["高德地图 POI（日期）"]
}
```

- `conclusion_level` / `trend` / `level` 取值：`ok`（绿）、`warn`（橙）、`bad`（红）；
- `score` 为 `null` 时维度显示"待核"；
- 所有字段可选，缺失自动跳过；`summary`、`highlights` 内可写少量 HTML。

## 五、质量要求

1. 地图必须真实标注目标铺位，且与竞品可区分；
2. 图片必须 base64 内嵌（保证单文件可离线打开/发送）；
3. 结论置顶，财务假设必须显式标注"假设/待核"；
4. 数字千分位、带单位；未核实数据标 `【待核】`；
5. 交付时同时给出 HTML（可视化）与 Word/Markdown（可编辑归档）。
