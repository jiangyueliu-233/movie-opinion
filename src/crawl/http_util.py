# -*- coding: utf-8 -*-
"""最小 HTTP 工具：只用 stdlib urllib（本机 Python 无 requests）。

设计约束（G0 硬约束）：
- 不携带任何人工登录态，只模拟普通浏览器 UA + 自动 cookie 罐。
- 猫眼在无 cookie 时会对 www.maoyan.com 无限 302，先访问首页拿到 uuid/_csrf 即正常。
- 每次请求之间强制 sleep，默认 3s，避免触发风控。
- 任何异常都返回 (None, 错误描述)，不抛出，便于探针脚本逐项记录。
"""
import gzip
import http.cookiejar
import time
import urllib.error
import urllib.parse
import urllib.request

UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36")
UA_MOBILE = ("Mozilla/5.0 (iPhone; CPU iPhone OS 16_6 like Mac OS X) "
             "AppleWebKit/605.1.15 (KHTML, like Gecko) Version/16.6 Mobile/15E148 Safari/604.1")

_JAR = http.cookiejar.CookieJar()
_OPENER = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(_JAR))
_WARMED = set()
_last_call = [0.0]


def warmup(host="https://www.maoyan.com/"):
    """猫眼需要先拿 cookie，否则任何路径都会 302 回自身。"""
    if host in _WARMED:
        return
    _WARMED.add(host)
    try:
        req = urllib.request.Request(host, headers={"User-Agent": UA})
        with _OPENER.open(req, timeout=20) as r:
            r.read()
    except Exception:
        pass


def fetch(url, referer=None, delay=3.0, timeout=20, mobile=False):
    """GET 一个 URL，返回 (status, text, headers, err)。err 为 None 表示成功。"""
    if "maoyan.com" in url:
        warmup()
    wait = delay - (time.time() - _last_call[0])
    if wait > 0:
        time.sleep(wait)
    headers = {
        "User-Agent": UA_MOBILE if mobile else UA,
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
        "Accept-Encoding": "gzip, deflate",
        "Connection": "keep-alive",
    }
    if referer:
        headers["Referer"] = referer
    req = urllib.request.Request(url, headers=headers)
    try:
        with _OPENER.open(req, timeout=timeout) as r:
            raw = r.read()
            enc = (r.headers.get("Content-Encoding") or "").lower()
            if "gzip" in enc:
                try:
                    raw = gzip.decompress(raw)
                except Exception:
                    pass
            text = raw.decode("utf-8", "replace")
            _last_call[0] = time.time()
            return r.status, text, dict(r.headers), None
    except urllib.error.HTTPError as e:
        _last_call[0] = time.time()
        try:
            body = e.read().decode("utf-8", "replace")
        except Exception:
            body = ""
        return e.code, body, dict(e.headers or {}), f"HTTPError {e.code}"
    except Exception as e:
        _last_call[0] = time.time()
        return None, "", {}, f"{type(e).__name__}: {str(e)[:120]}"


def encode(s):
    return urllib.parse.quote(s)
