#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
把上游 CatVodSpider 自动同步到自己的仓库 kangshao99/jiu99：
  1. 下载上游 spider.jar 存到本仓库，按实际文件算 MD5
  2. 拉取上游 demo.json，spider 指向本仓库的 spider.jar
  3. 补齐站点分组、清掉站名里的 Telegram 推广、玩偶站补回备用域名
上游一更新，脚本重跑就跟着变；内容没变则不会产生新提交。
"""
import base64
import hashlib
import json
import re
import sys
import urllib.request

# ---- 上游 ----
UP_JSON = "https://raw.githubusercontent.com/ggrrttyyiii/CatVodSpider/refs/heads/main/json/demo.json"
# 上游 jar 的几处来源，按顺序尝试
UP_JARS = [
    "https://oss-chat-bucket.oss-cn-beijing.aliyuncs.com/picture/console/chatres/"
    "7fd101e440d84afa8608480893e72180oCgWiEVQ.png",
    "https://raw.githubusercontent.com/ggrrttyyiii/CatVodSpider/refs/heads/main/spider.jar",
]
PROXIES = ["https://gh.dpik.top/", "https://gh-proxy.com/", ""]   # 空串 = 直连

# ---- 自己 ----
OWN_RAW = "https://raw.githubusercontent.com/kangshao99/jiu99/main"

GROUPS = {
    "douban": "其他", "config": "工具", "HJZhenCai": "网盘", "csp_Wogg": "网盘",
    "cy_hetunmanju": "短剧", "红果·短剧": "短剧", "AppXY": "短剧",
    "华数": "影视", "AppV7_Fz": "影视", "AppV7_Zjdr": "影视", "AppV7_Dsx": "影视",
    "MaiTian": "影视", "mtq": "影视", "mino": "影视", "AppRJ": "影视", "symx": "影视",
    "KanJuMe": "影视", "Mhdy": "影视", "Mahua": "影视", "YunYun": "影视", "dongpian": "影视",
    "Gulu": "影视", "ShanJu": "影视", "Gz360": "影视", "YunDuo": "影视", "hanju": "影视",
    "JpysWorld": "影视", "App99": "影视", "半日99": "影视", "AppDramaPingguo": "影视",
    "橘子": "影视", "Jianpian": "影视", "南瓜视频APP": "影视",
    "xifan": "动漫", "共和国": "动漫", "Ciyuancheng": "动漫", "Bili": "动漫",
    "直播": "直播", "YXZB": "直播",
    "瓜子体育": "体育", "Kanqiu": "体育",
    "tingshijie": "音乐听书", "qishui": "音乐听书", "KuKuMusic": "音乐听书",
    "AppTd": "其他", "FirstAid": "其他", "push_agent": "工具",
}

WOGG_HOSTS = ["https://www.wogg.live", "https://www.wogg.net", "https://woggpan.333232.xyz/"]

UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                    "(KHTML, like Gecko) Chrome/156.0.0.0 Safari/537.36"}


def get(url, binary=False):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=60) as r:
        data = r.read()
    return data if binary else data.decode("utf-8")


def with_proxy(url, binary=False):
    last = None
    for p in PROXIES:
        try:
            return get(p + url, binary)
        except Exception as e:
            last = e
    raise RuntimeError("全部尝试失败 %s -> %s" % (url, last))


def clean_name(name):
    name = re.sub(r"[┃|｜]{0,2}\s*(推荐)?反馈群\s*[:：]?\s*https?://\S+", "", name)
    name = re.sub(r"https?://t\.me/\S+", "", name)
    return name.strip(" ┃|｜-")


def build_spider():
    """下载上游 jar，落盘 spider.jar，返回带真实 MD5 的 spider 字符串"""
    blob = None
    for src in UP_JARS:
        try:
            blob = with_proxy(src, binary=True)
            if blob[:2] == b"PK":          # 是 zip/jar
                break
        except Exception as e:
            print("jar 来源失败:", src, "->", e)
        blob = None
    if blob is None:
        raise SystemExit("上游 jar 下载失败")

    md5 = hashlib.md5(blob).hexdigest().upper()
    with open("spider.jar", "wb") as f:
        f.write(blob)
    print("spider.jar 已更新，MD5 =", md5, "大小", len(blob))
    return "%s/spider.jar;md5;%s" % (OWN_RAW, md5)


def main():
    spider = build_spider()
    data = json.loads(with_proxy(UP_JSON))
    data["spider"] = spider

    added = 0
    for s in data.get("sites", []):
        key = s.get("key", "")
        if not s.get("group"):
            added += 1
        s["group"] = GROUPS.get(key, s.get("group") or "其他")

        if isinstance(s.get("name"), str):
            s["name"] = clean_name(s["name"])

        if key == "csp_Wogg":
            ext = s.get("ext")
            if isinstance(ext, str):
                try:
                    ext = json.loads(base64.b64decode(ext))
                except Exception:
                    ext = {}
            ext = ext if isinstance(ext, dict) else {}
            urls = [u for u in (ext.get("site_urls") or []) if u]
            for h in WOGG_HOSTS:
                if h not in urls:
                    urls.append(h)
            ext["site_urls"] = urls
            s["ext"] = ext

    with open("cat.json", "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
        f.write("\n")

    print("cat.json 已生成：%d 个站点，本次补分组 %d 个" % (len(data.get("sites", [])), added))
    return 0


if __name__ == "__main__":
    sys.exit(main())