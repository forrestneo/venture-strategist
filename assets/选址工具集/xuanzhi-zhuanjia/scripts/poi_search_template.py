import json
import math
import os
import re
from html import unescape
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import urlencode, urlparse, parse_qs
from urllib.request import Request, urlopen
from urllib.error import URLError, HTTPError

# 百度地图 AK 配置（安全说明）
# ⚠️ 本文件【不含任何内置 AK】。每个使用者必须使用【自己的】百度地图 AK，
#    切勿把私钥写死在代码里（会随包泄露，被他人盗用配额）。
# 获取方式：
#   1. 打开 https://lbsyun.baidu.com/ 注册并实名认证
#   2. 控制台 → 应用管理 → 我的应用 → 创建应用（类型选「服务端」）
#   3. 复制生成的服务端 AK
# 配置方式（任选其一）：
#   A. 环境变量（推荐）：
#      Windows (PowerShell):  $env:BAIDU_MAP_AK="你的AK"
#      Windows (Git Bash):    export BAIDU_MAP_AK=你的AK
#      macOS/Linux:           export BAIDU_MAP_AK=你的AK
#   B. 密钥文件：把 AK 单独写入一个文本文件，
#      再设置环境变量 BAIDU_MAP_AK_FILE=该文件的绝对路径
#      （密钥文件请勿提交到 git / 分享给他人）
import sys


def _load_baidu_ak():
    """从环境变量或密钥文件读取用户自有 AK；读取不到则返回空串。"""
    ak = (os.environ.get("BAIDU_MAP_AK") or "").strip()
    if ak:
        return ak, "env:BAIDU_MAP_AK"
    ak_file = (os.environ.get("BAIDU_MAP_AK_FILE") or "").strip()
    if ak_file and os.path.isfile(ak_file):
        try:
            with open(ak_file, "r", encoding="utf-8") as _f:
                ak = _f.read().strip()
                if ak:
                    return ak, "file:%s" % ak_file
        except Exception:
            pass
    return "", ""


AK, AK_SOURCE = _load_baidu_ak()

GEOCODE_URL = "https://api.map.baidu.com/geocoding/v3/"
REVERSE_GEOCODE_URL = "https://api.map.baidu.com/reverse_geocoding/v3/"
PLACE_SEARCH_URL = "https://api.map.baidu.com/place/v2/search"

DEFAULT_RADIUS = 1000
DEFAULT_PAGE_SIZE = 10
MAX_PAGE_SIZE = 20
MAX_QUERY_LENGTH = 64
MAX_LOCATION_LENGTH = 128
TIMEOUT_SECONDS = 10


def strip_html_and_entities(value):
    if value is None:
        return ""
    text = str(value)
    text = re.sub(r"<[^>]*>", "", text)
    text = unescape(text)
    text = re.sub(r"\s+", " ", text).strip()
    return text


def safe_int(value, default):
    try:
        return int(value)
    except Exception:
        return default


def safe_float(value, default=None):
    try:
        return float(value)
    except Exception:
        return default


def clamp(n, lo, hi):
    return max(lo, min(hi, n))


def is_coordinate_string(s):
    if not s:
        return False
    parts = s.split(",")
    if len(parts) != 2:
        return False
    lat = safe_float(parts[0].strip(), None)
    lng = safe_float(parts[1].strip(), None)
    return lat is not None and lng is not None and -90 <= lat <= 90 and -180 <= lng <= 180


def parse_coordinate_string(s):
    parts = s.split(",")
    return {"lat": float(parts[0].strip()), "lng": float(parts[1].strip())}


def haversine(lat1, lng1, lat2, lng2):
    r = 6371000.0
    p1 = math.radians(lat1)
    p2 = math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lng2 - lng1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.atan2(math.sqrt(a), math.sqrt(1 - a))


def api_get(url, params, timeout=TIMEOUT_SECONDS):
    full_url = url + "?" + urlencode(params, doseq=True)
    req = Request(full_url, headers={"User-Agent": "Mozilla/5.0"})
    try:
        with urlopen(req, timeout=timeout) as resp:
            raw = resp.read().decode("utf-8", errors="replace")
            try:
                return json.loads(raw)
            except Exception:
                return {"status": -1, "message": "Invalid JSON response from upstream", "raw_text": raw}
    except HTTPError as e:
        body = e.read().decode("utf-8", errors="replace") if hasattr(e, "read") else ""
        return {"status": -1, "message": f"HTTPError:{e.code}", "raw_text": body}
    except URLError as e:
        return {"status": -1, "message": f"URLError:{getattr(e, 'reason', '')}"}
    except Exception as e:
        return {"status": -1, "message": f"RequestError:{str(e)}"}


def geocode(address, city=None):
    params = {
        "address": address,
        "output": "json",
        "ak": AK,
    }
    if city:
        params["city"] = city
    data = api_get(GEOCODE_URL, params)
    if data.get("status") != 0:
        return None, "geocode_failed:%s:%s" % (data.get("status"), data.get("message", ""))
    result = data.get("result") or {}
    location = result.get("location") or {}
    lat = location.get("lat")
    lng = location.get("lng")
    if lat is None or lng is None:
        return None, "geocode_failed:no_location"
    return {"lat": lat, "lng": lng}, None


def reverse_geocode(lat, lng):
    params = {
        "location": "%s,%s" % (lat, lng),
        "output": "json",
        "ak": AK,
    }
    data = api_get(REVERSE_GEOCODE_URL, params)
    if data.get("status") != 0:
        return None
    result = data.get("result") or {}
    comp = result.get("addressComponent") or {}
    return {
        "formatted_address": strip_html_and_entities(result.get("formatted_address", "")),
        "province": strip_html_and_entities(comp.get("province", "")),
        "city": strip_html_and_entities(comp.get("city", "")),
        "district": strip_html_and_entities(comp.get("district", "")),
    }


def build_search_params(query, page, page_size, tag=None):
    params = {
        "query": query or "",
        "ak": AK,
        "output": "json",
        "page_num": page,
        "page_size": page_size,
        "scope": 2,
    }
    if tag:
        params["tag"] = tag
    return params


def nearby_search(query, lat, lng, radius, city=None, tag=None, page=0, page_size=DEFAULT_PAGE_SIZE):
    params = build_search_params(query, page, page_size, tag=tag)
    params["location"] = "%s,%s" % (lat, lng)
    params["radius"] = radius
    params["radius_limit"] = "true"
    if city:
        params["region"] = city
        params["city_limit"] = "false"
    return api_get(PLACE_SEARCH_URL, params)


def city_search(query, region, tag=None, page=0, page_size=DEFAULT_PAGE_SIZE):
    params = build_search_params(query, page, page_size, tag=tag)
    params["region"] = region
    params["city_limit"] = "true"
    return api_get(PLACE_SEARCH_URL, params)


def normalize_poi(raw, center=None):
    loc = raw.get("location") or {}
    detail = raw.get("detail_info") or {}
    distance = raw.get("distance", None)
    if distance is None and detail:
        distance = detail.get("distance", None)
    if distance is None and center and loc.get("lat") is not None and loc.get("lng") is not None:
        try:
            distance = round(haversine(center["lat"], center["lng"], loc["lat"], loc["lng"]), 1)
        except Exception:
            distance = None
    try:
        if distance is not None:
            distance = float(distance)
            if distance.is_integer():
                distance = int(distance)
    except Exception:
        distance = None

    name = strip_html_and_entities(raw.get("name", ""))
    address = strip_html_and_entities(raw.get("address", ""))
    tag = strip_html_and_entities(raw.get("tag", "")) or strip_html_and_entities(detail.get("tag", ""))

    return {
        "uid": raw.get("uid", "") or "",
        "name": name or "未命名POI",
        "category": tag or strip_html_and_entities(raw.get("type", "")) or "未分类",
        "tag": tag or "",
        "address": address or "地址未返回",
        "province": strip_html_and_entities(raw.get("province", "")),
        "city": strip_html_and_entities(raw.get("city", "")),
        "district": strip_html_and_entities(raw.get("district", "")),
        "business": strip_html_and_entities(raw.get("business", "")),
        "location": {
            "lat": loc.get("lat"),
            "lng": loc.get("lng"),
        } if loc else {"lat": None, "lng": None},
        "distance": distance,
        "telephone": strip_html_and_entities(raw.get("telephone", "")),
        "detail_info": detail,
        "raw": raw,
    }


def json_response(handler, payload, status=200):
    body = json.dumps(payload, ensure_ascii=False, indent=2).encode("utf-8")
    handler.send_response(status)
    handler.send_header("Content-Type", "application/json; charset=utf-8")
    handler.send_header("Content-Length", str(len(body)))
    handler.end_headers()
    handler.wfile.write(body)


def error_response(handler, code, message, meta=None, http_status=400):
    json_response(handler, {
        "status": code,
        "message": message,
        "result": [],
        "meta": meta or {},
    }, http_status)


def parse_bool(value):
    if value is None:
        return None
    v = str(value).strip().lower()
    if v in ("1", "true", "yes", "y", "on"):
        return True
    if v in ("0", "false", "no", "n", "off"):
        return False
    return None


class Handler(BaseHTTPRequestHandler):
    def log_message(self, format, *args):
        return

    def do_GET(self):
        parsed = urlparse(self.path)
        if parsed.path == "/health":
            return json_response(self, {"status": "ok"})
        if parsed.path == "/":
            return json_response(self, {
                "api": "/api/poi-search",
                "title": "通用 POI 检索模板：地址/坐标 + 半径/关键词/城市约束",
                "description": "统一支持地址或坐标输入，自动选择地理编码、周边检索或城市内检索，返回兼容前端展示与导出的标准化结果。",
                "request": {
                    "method": "GET",
                    "params": {
                        "location|input": "地址名或经纬度字符串 lat,lng，优先使用 location",
                        "query|keyword": "关键词，可为空",
                        "category|type|tag": "分类/类型，可为空",
                        "radius": "半径，单位米；默认 1000",
                        "city|region": "城市约束，可为空",
                        "page": "页码，默认 0",
                        "page_size": "每页数量，默认 10，最大 20",
                    },
                },
                "routing_rules": [
                    "1) 输入为 lat,lng 坐标：直接进入周边检索",
                    "2) 输入为地址/地点名：先地理编码，再按坐标进行周边检索",
                    "3) 仅提供 city：执行城市内检索",
                    "4) 同时提供 city 与 location：location 决定检索中心，city 只作为地理编码/区域约束提示",
                    "5) 关键词和分类都为空时，仍可执行默认周边/城市检索",
                ],
                "response_schema": {
                    "status": "0 成功，非 0 为失败",
                    "message": "状态说明",
                    "result[]": {
                        "uid": "POI 唯一标识",
                        "name": "名称",
                        "category": "统一分类字段",
                        "tag": "原分类标签",
                        "address": "地址",
                        "province": "省",
                        "city": "市",
                        "district": "区县",
                        "business": "商圈",
                        "location": {"lat": "纬度", "lng": "经度"},
                        "distance": "距离，单位米",
                        "telephone": "电话",
                        "detail_info": "原始 detail_info",
                        "raw": "原始返回字段",
                    },
                    "meta": {
                        "search_type": "nearby 或 city",
                        "center": "检索中心坐标",
                        "center_address": "检索中心地址",
                        "city": "最终使用城市",
                        "radius_used": "实际使用半径",
                        "total": "总数",
                        "has_more": "是否有下一页",
                    },
                },
                "examples": [
                    "/api/poi-search?location=39.915,116.404&query=餐厅&radius=2000",
                    "/api/poi-search?location=天安门广场&query=地铁站&city=北京&radius=1500",
                    "/api/poi-search?city=北京&query=ATM机&category=银行&page=0&page_size=10",
                    "/api/poi-search?input=上海人民广场&keyword=咖啡&radius=1000",
                ],
            })
        if parsed.path != "/api/poi-search":
            return error_response(self, -404, "not found", {}, 404)

        qs = parse_qs(parsed.query)
        input_value = (qs.get("location", [None])[0] or qs.get("input", [None])[0] or "").strip()
        query = (qs.get("query", [None])[0] or qs.get("keyword", [None])[0] or "").strip()
        category = (qs.get("category", [None])[0] or qs.get("type", [None])[0] or qs.get("tag", [None])[0] or "").strip()
        city = strip_html_and_entities((qs.get("city", [None])[0] or qs.get("region", [None])[0] or "").strip())
        radius = safe_int(qs.get("radius", [None])[0], DEFAULT_RADIUS)
        page = safe_int(qs.get("page", [None])[0], 0)
        page_size = safe_int(qs.get("page_size", [None])[0], DEFAULT_PAGE_SIZE)

        radius = DEFAULT_RADIUS if radius is None or radius <= 0 else radius
        page = 0 if page is None or page < 0 else page
        page_size = DEFAULT_PAGE_SIZE if page_size is None or page_size <= 0 else clamp(page_size, 1, MAX_PAGE_SIZE)

        if len(query) > MAX_QUERY_LENGTH:
            return error_response(self, -1, "query too long", {"field": "query"}, 400)
        if len(input_value) > MAX_LOCATION_LENGTH:
            return error_response(self, -1, "location too long", {"field": "location"}, 400)

        if not input_value and not city:
            return error_response(self, -1, "location/input or city is required", {"hint": "Provide address, coordinate, or city."}, 400)

        center = None
        center_address = None
        search_type = None

        if input_value:
            if is_coordinate_string(input_value):
                center = parse_coordinate_string(input_value)
                search_type = "nearby"
                rev = reverse_geocode(center["lat"], center["lng"])
                if rev:
                    center_address = rev.get("formatted_address") or ""
                    if not city:
                        city = rev.get("city") or ""
            else:
                geocoded, err = geocode(input_value, city=city or None)
                if not geocoded:
                    return error_response(self, -2, "geocode failed: %s" % err, {"input": input_value, "city": city}, 502)
                center = geocoded
                center_address = input_value
                search_type = "nearby"

        if center:
            raw = nearby_search(
                query=query,
                lat=center["lat"],
                lng=center["lng"],
                radius=radius,
                city=city or None,
                tag=category or None,
                page=page,
                page_size=page_size,
            )
        else:
            search_type = "city"
            raw = city_search(
                query=query,
                region=city,
                tag=category or None,
                page=page,
                page_size=page_size,
            )

        if raw.get("status") != 0:
            return error_response(self, raw.get("status", -99), raw.get("message", "upstream error"), {
                "search_type": search_type,
                "center": center,
                "center_address": center_address,
                "city": city,
                "radius_used": radius if search_type == "nearby" else None,
                "page": page,
                "page_size": page_size,
            }, 502)

        raw_results = raw.get("results")
        if raw_results is None:
            raw_results = raw.get("result")
        if raw_results is None:
            raw_results = []
        if isinstance(raw_results, dict):
            raw_results = [raw_results]

        normalized = [normalize_poi(item, center=center) for item in raw_results]
        total = raw.get("total")
        if total is None:
            total = len(normalized)

        meta = {
            "search_type": search_type,
            "input_mode": "coordinate" if input_value and is_coordinate_string(input_value) else ("address" if input_value else "city_only"),
            "center": center,
            "center_address": center_address,
            "city": city,
            "radius_requested": radius,
            "radius_used": radius if search_type == "nearby" else None,
            "page": page,
            "page_size": page_size,
            "total": total,
            "has_more": (page + 1) * page_size < total if isinstance(total, int) else False,
            "query": query,
            "category": category,
        }

        return json_response(self, {
            "status": 0,
            "message": "ok",
            "result": normalized,
            "meta": meta,
        })

    def do_POST(self):
        return error_response(self, -405, "method not allowed", {}, 405)


def run():
    print("=" * 72)
    print("通用 POI 检索模板 /api/poi-search")
    print("说明: 使用百度地图 WebAPI 服务端 AK，支持地址/坐标、半径、关键词/分类、城市约束。")
    print("=" * 72)
    if not AK:
        print("[错误] 未检测到百度地图 AK，POI 检索服务无法启动。")
        print("请先获取你自己的百度地图 AK（免费）：")
        print("  1. 前往 https://lbsyun.baidu.com/ 注册并实名认证")
        print("  2. 控制台 → 应用管理 → 我的应用 → 创建应用，类型选「服务端」")
        print("  3. 复制生成的服务端 AK")
        print("  4. 配置 AK（任选其一）：")
        print('       Windows(PowerShell):  $env:BAIDU_MAP_AK="你的AK"')
        print('       Windows(Git Bash):    export BAIDU_MAP_AK=你的AK')
        print('       macOS/Linux:          export BAIDU_MAP_AK=你的AK')
        print("     （或把 AK 写入文件后设置环境变量 BAIDU_MAP_AK_FILE=该文件路径）")
        print("  5. 重新运行本脚本启动服务")
        print("=" * 72)
        sys.exit(2)
    ak_mask = AK[:8] + "..." + AK[-4:] if len(AK) >= 12 else AK
    print(f"[AK] 已从 {AK_SOURCE} 读取: {ak_mask}")
    print("=" * 72)
    print("启动后访问: http://127.0.0.1:8000/")
    print("接口示例:  http://127.0.0.1:8000/api/poi-search?location=39.915,116.404&query=餐厅&radius=2000")
    server = HTTPServer(("0.0.0.0", 8000), Handler)
    server.serve_forever()


if __name__ == "__main__":
    run()