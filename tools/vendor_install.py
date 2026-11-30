# -*- coding: utf-8 -*-
"""把依赖装进仓库内的 vendor/ 目录（沙箱只允许写工作区，pip 自带的临时目录写不进去）。

做法：直接读 PyPI 镜像的 /simple/<pkg>/ 索引，挑匹配 cp312-win_amd64 或 py3-none-any 的
wheel，下载后按 wheel 规范解压到 vendor/。sdist 则用 tarfile 解出顶层包目录。
用法：python tools/vendor_install.py jieba matplotlib scipy scikit-learn
"""
import io
import os
import re
import sys
import tarfile
import urllib.request
import zipfile

MIRROR = "https://pypi.tuna.tsinghua.edu.cn/simple/{pkg}/"
VENDOR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "vendor")
UA = "pip/26.2.1"  # 镜像对浏览器 UA 返回 403，对 pip UA 放行
PYTAG = "cp312"


def norm(name):
    return name.lower().replace("_", "-")


def index_links(pkg):
    url = MIRROR.format(pkg=pkg)
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA}), timeout=30) as r:
        html = r.read().decode("utf-8", "replace")
    out = []
    for href in re.findall(r'href="([^"]+)"', html):
        base = href.split("#")[0]
        fname = base.rsplit("/", 1)[-1]
        full = base if base.startswith("http") else urllib.parse.urljoin(url, base)
        out.append((fname, full))
    return out


def _ver_key(fname):
    """从文件名里抠版本号，用于挑选最新版（避免装到 py2 时代的老包）。"""
    m = re.search(r"-(\d+(?:\.\d+)*)(?:\.post\d+)?(?:\.tar\.gz|\.zip|-)", fname)
    if not m:
        return (0,)
    return tuple(int(x) for x in m.group(1).split("."))


def pick(links, pkg):
    """优先 cp312 win_amd64 wheel，其次纯 py3 wheel，最后 sdist；同档取版本最高。"""
    wheels, sdists = [], []
    for fname, full in links:
        f = fname.lower()
        v = _ver_key(fname)
        if f.endswith(".whl"):
            if "win_amd64" in f and PYTAG in f:
                wheels.append((0, v, fname, full))
            elif "none-any" in f and "py3" in f:
                wheels.append((1, v, fname, full))
        elif f.endswith((".tar.gz", ".zip")):
            sdists.append((9, v, fname, full))
    for group in (wheels, sdists):
        if group:
            group.sort(key=lambda x: (x[0], x[1]), reverse=False)
            # 同档内按版本降序
            best_tier = group[0][0]
            same = [g for g in group if g[0] == best_tier]
            same.sort(key=lambda x: x[1], reverse=True)
            return same[0][2], same[0][3]
    return None


def download(url, dest):
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA}), timeout=120) as r:
        data = r.read()
    with open(dest, "wb") as f:
        f.write(data)
    return len(data)


def install_wheel(path):
    with zipfile.ZipFile(path) as z:
        names = z.namelist()
        for n in names:
            if n.endswith("/"):
                continue
            target = os.path.join(VENDOR, n)
            os.makedirs(os.path.dirname(target), exist_ok=True)
            with z.open(n) as src, open(target, "wb") as dst:
                dst.write(src.read())
    return len([n for n in names if not n.endswith("/")])


def install_sdist(path, pkg):
    """不整包解压（sdist 里常有 Windows 非法名/超长路径），只挑 <root>/<pkg>/ 下的文件逐个写。"""
    tmp = os.path.join(VENDOR, "_sdist")
    os.makedirs(tmp, exist_ok=True)
    pkgdir = norm(pkg).replace("-", "_")
    wanted = {pkg.lower(), pkgdir, pkg.lower().replace("_", "-")}
    written = 0

    def handle(name, data):
        nonlocal written
        parts = name.split("/")
        if len(parts) < 2:
            return
        root, rest = parts[0], parts[1:]
        if rest[0].lower() not in wanted:
            return
        target = os.path.join(VENDOR, *rest)
        os.makedirs(os.path.dirname(target), exist_ok=True)
        with open(target, "wb") as f:
            f.write(data)
        written += 1

    if path.endswith(".zip"):
        with zipfile.ZipFile(path) as z:
            for n in z.namelist():
                if n.endswith("/"):
                    continue
                try:
                    handle(n, z.read(n))
                except Exception:
                    continue
    else:
        with tarfile.open(path) as t:
            for m in t.getmembers():
                if not m.isfile():
                    continue
                try:
                    fh = t.extractfile(m)
                    if fh is None:
                        continue
                    handle(m.name, fh.read())
                except Exception:
                    continue
    return written


def main():
    os.makedirs(VENDOR, exist_ok=True)
    pkgs = sys.argv[1:] or ["jieba"]
    for pkg in pkgs:
        print(f"== {pkg}")
        try:
            links = index_links(pkg)
        except Exception as e:
            print("  索引失败:", type(e).__name__, e)
            continue
        choice = pick(links, pkg)
        if not choice:
            print("  无合适文件", len(links), "条链接")
            continue
        _, fname, full = (0,) + choice
        dest = os.path.join(VENDOR, "_dl_" + fname)
        try:
            size = download(full, dest)
        except Exception as e:
            print("  下载失败:", type(e).__name__, str(e)[:80])
            continue
        print(f"  {fname}  {size/1e6:.1f} MB")
        try:
            n = install_wheel(dest) if fname.endswith(".whl") else install_sdist(dest, pkg)
            print(f"  解出 {n} 个文件")
        except Exception as e:
            print("  解包失败:", type(e).__name__, str(e)[:100])
        finally:
            try:
                os.remove(dest)
            except Exception:
                pass


if __name__ == "__main__":
    import urllib.parse  # noqa: E402  (urljoin 需要)
    main()
