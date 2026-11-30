# -*- coding: utf-8 -*-
"""WP-05：分层抽样 300 条，生成盲标工具。

抽样设计（这是 RQ2 的关键，不能随手抽）
- 两个平台各 150 条；
- 平台内按「评论级评分折算到 10 分制」分三桶各 50 条：neg(≤4) / neu(4~8) / pos(≥8)；
- 分桶抽样保证每个「评分—文本」组合都有足够样本，才能估计 P(文本态度 | 评分桶) 并跨平台比；
- 若某桶不足 50 条则全取（猫眼负面仅占 3.3%，约 128 条）；
- 只抽长度 ≥6 字的评论；同平台内文本去重；随机种子固定 42，可复现。

标注时**不显示评分**（盲标），否则标注者会被锚定，量到的就不是「文字态度」了。
"""
import json
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from nlp.common import ROOT  # noqa: E402

SEED = 42
PER_BUCKET = 50
MIN_LEN = 6


def bucket(norm10):
    if pd.isna(norm10):
        return None
    if norm10 >= 8:
        return "pos"
    if norm10 <= 4:
        return "neg"
    return "neu"


def main():
    df = pd.read_csv(os.path.join(ROOT, "data_processed", "corpus.csv"), encoding="utf-8-sig")
    df["text"] = df["text"].fillna("").astype(str).str.strip()
    df = df[df["text"].str.len() >= MIN_LEN].copy()
    df["bucket"] = df["star_norm10"].map(bucket)
    df = df[df["bucket"].notna()]

    rng = np.random.default_rng(SEED)
    picked = []
    for plat in ["douban", "maoyan"]:
        sub = df[df["platform"] == plat].drop_duplicates(subset=["text"])
        for b in ["neg", "neu", "pos"]:
            pool = sub[sub["bucket"] == b]
            n = min(PER_BUCKET, len(pool))
            take = pool.sample(n=n, random_state=int(rng.integers(1 << 31)))
            picked.append(take)
            print(f"  {plat}/{b}: 池 {len(pool)} → 取 {n}")
    out = pd.concat(picked, ignore_index=True)
    out = out.sample(frac=1.0, random_state=SEED).reset_index(drop=True)   # 打乱顺序，避免桶相邻
    out["anno_id"] = [f"A{i+1:03d}" for i in range(len(out))]
    keep = ["anno_id", "platform", "film", "text", "star_norm10", "bucket"]
    out[keep].to_csv(os.path.join(ROOT, "annotation", "annotation_samples.csv"), index=False, encoding="utf-8-sig")
    print(f"\n合计 {len(out)} 条 → annotation/annotation_samples.csv")
    print("平台×桶分布：")
    print(pd.crosstab(out["platform"], out["bucket"]))

    # 生成盲标页面：只嵌入 anno_id + 文本，不嵌入评分
    items = [{"id": r.anno_id, "t": r.text} for r in out.itertuples()]
    with open(os.path.join(ROOT, "annotation", "annotate.html"), "w", encoding="utf-8") as f:
        f.write(HTML.replace("__DATA__", json.dumps(items, ensure_ascii=False)))
    print("已生成 annotation/annotate.html（双击打开即可标注，标注进度存浏览器本地）")


HTML = r"""<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="utf-8">
<title>电影评论情感盲标（300 条）</title>
<style>
:root{--bg:#0e1116;--fg:#e6edf3;--dim:#8b949e;--card:#161b22;--line:#30363d;--acc:#2f81f7}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--fg);font:16px/1.7 -apple-system,"Segoe UI","Microsoft YaHei",sans-serif}
.wrap{max-width:820px;margin:0 auto;padding:28px 20px 120px}
h1{font-size:18px;margin:0 0 4px}
.sub{color:var(--dim);font-size:13px;margin-bottom:18px}
.bar{position:fixed;left:0;right:0;bottom:0;background:var(--card);border-top:1px solid var(--line);padding:10px 20px;display:flex;gap:10px;align-items:center;flex-wrap:wrap}
.bar .grow{flex:1}
button{background:#21262d;color:var(--fg);border:1px solid var(--line);border-radius:8px;padding:9px 14px;font-size:15px;cursor:pointer}
button:hover{border-color:var(--acc)}
button.sel{background:#1f6feb;border-color:#1f6feb}
.card{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:22px;min-height:200px}
.txt{font-size:19px;line-height:1.85;white-space:pre-wrap}
.meta{color:var(--dim);font-size:12px;margin-top:14px}
.kbd{display:inline-block;border:1px solid var(--line);border-radius:5px;padding:1px 6px;font-size:12px;color:var(--dim)}
.done{color:#3fb950}
</style></head><body><div class="wrap">
<h1>电影评论情感盲标</h1>
<div class="sub">只判断<b>这条评论对电影的态度</b>，不要猜它是好评区还是差评区。键盘 1=负面 2=中性 3=正面，Backspace 回退。</div>
<div class="card"><div class="txt" id="txt">—</div><div class="meta" id="meta"></div></div>
<div style="height:14px"></div>
<div style="display:flex;gap:10px">
  <button data-v="neg">1 负面</button>
  <button data-v="neu">2 中性</button>
  <button data-v="pos">3 正面</button>
  <button id="skip">跳过</button>
  <button id="back">回退</button>
</div>
<div class="bar"><span id="prog">0 / 0</span><span id="warn" style="color:#d29922;font-size:12px"></span><span class="grow"></span>
<span class="kbd">1</span><span class="kbd">2</span><span class="kbd">3</span>
<button id="exp">导出 CSV</button><button id="show">显示文本</button><button id="push" style="display:none">上传到本地服务</button><button id="rst">清空</button></div>
<div id="modal" style="display:none;position:fixed;inset:0;background:rgba(0,0,0,.72);padding:40px;z-index:9">
  <div style="max-width:760px;margin:0 auto;background:#161b22;border:1px solid #30363d;border-radius:12px;padding:18px">
    <div style="color:#8b949e;font-size:13px;margin-bottom:8px">下面是全部标注结果。点「复制」后粘贴给 DSH 即可；也可手动全选复制。</div>
    <textarea id="txtout" style="width:100%;height:320px;background:#0d1117;color:#e6edf3;border:1px solid #30363d;border-radius:8px;padding:10px;font:13px/1.5 Consolas,monospace" readonly></textarea>
    <div style="margin-top:10px;display:flex;gap:10px">
      <button id="copy">复制</button><button id="close">关闭</button>
    </div>
  </div>
</div>
</div>
<script>
const DATA = __DATA__;
const KEY = "anno_v1";
const SERVER = location.protocol.indexOf("http") === 0;
const store = (() => {
  try { localStorage.setItem("__t", "1"); localStorage.removeItem("__t"); return localStorage; }
  catch (e) { return null; }
})();
let mem = {};
function readAll(){ try { return store ? JSON.parse(store.getItem(KEY) || "{}") : (mem[KEY] || {}); } catch(e){ return {}; } }
function writeAll(o){ try { if (store) store.setItem(KEY, JSON.stringify(o)); else mem[KEY] = o; } catch(e){} }
let S = readAll();
let i = 0;
function save(id, v){
  writeAll(S);
  if (!SERVER) return;
  fetch("/save", {method:"POST", headers:{"Content-Type":"application/json"},
                  body: JSON.stringify({id: id, v: v})})
    .then(r => { if (!r.ok) throw 0;
                 document.getElementById("warn").textContent = "已存盘 " + Object.keys(S).length + " 条"; })
    .catch(() => { document.getElementById("warn").textContent = "⚠ 没连上服务，已暂存浏览器内"; });
}
function render(){
  if (i >= DATA.length){ document.getElementById("txt").textContent = "全部标注完成 ✓ 每条已自动存盘，回来告诉 DSH 即可"; 
    document.getElementById("meta").textContent = ""; }
  else { document.getElementById("txt").textContent = DATA[i].t;
    document.getElementById("meta").textContent = DATA[i].id + " · 第 " + (i+1) + " / " + DATA.length + " 条"; }
  const n = Object.keys(S).length;
  document.getElementById("prog").textContent = n + " / " + DATA.length + " 已标";
}
function set(v){
  if (i >= DATA.length) return;
  const id = DATA[i].id;
  S[id] = v; save(id, v); i++;
  while (i < DATA.length && S[DATA[i].id]) i++;
  render();
}
document.querySelectorAll("[data-v]").forEach(b => b.onclick = () => set(b.dataset.v));
document.getElementById("skip").onclick = () => { i++; render(); };
document.getElementById("back").onclick = () => { if (i>0){ i--; while(i>0 && !S[DATA[i].id]) i--; } render(); };
document.addEventListener("keydown", e => {
  if (e.key === "1") set("neg"); else if (e.key === "2") set("neu"); else if (e.key === "3") set("pos");
  else if (e.key === "Backspace"){ e.preventDefault(); document.getElementById("back").click(); }
});
function csvText(){
  let rows = ["anno_id,label"];
  DATA.forEach(d => { if (S[d.id]) rows.push(d.id + "," + S[d.id]); });
  return rows.join("\n");
}
document.getElementById("exp").onclick = () => {
  const blob = new Blob(["\ufeff" + csvText()], {type:"text/csv;charset=utf-8"});
  const a = document.createElement("a");
  a.href = URL.createObjectURL(blob); a.download = "annotation_labels.csv"; a.click();
};
document.getElementById("show").onclick = () => {
  document.getElementById("txtout").value = csvText();
  document.getElementById("modal").style.display = "block";
  document.getElementById("txtout").select();
};
document.getElementById("close").onclick = () => { document.getElementById("modal").style.display = "none"; };
document.getElementById("copy").onclick = async () => {
  const t = document.getElementById("txtout");
  t.select();
  try { await navigator.clipboard.writeText(t.value); document.getElementById("copy").textContent = "已复制 ✓"; }
  catch (e) { document.execCommand("copy"); document.getElementById("copy").textContent = "已复制 ✓"; }
};
document.getElementById("rst").onclick = () => { if (confirm("清空全部标注？")) { S={}; writeAll(S); if (SERVER) fetch("/reset",{method:"POST"}); i=0; render(); } };
async function boot(){
  const pb = document.getElementById("push");
  if (SERVER){
    try { const r = await fetch("/state"); const j = await r.json();
          Object.assign(S, j);
          document.getElementById("warn").textContent = "服务已连接 · 逐条自动存盘"; }
    catch (e) { document.getElementById("warn").textContent = "⚠ 服务未响应"; }
  } else {
    pb.style.display = "";
    pb.onclick = async () => {
      const ids = Object.keys(S);
      if (!ids.length) { alert("本地没有已标注的数据"); return; }
      pb.textContent = "上传中…";
      let ok = 0;
      for (const id of ids) {
        try {
          const r = await fetch("http://127.0.0.1:8765/save",
            {method:"POST", headers:{"Content-Type":"text/plain"},
             body: JSON.stringify({id: id, v: S[id]})});
          if (r.ok) ok++;
        } catch (e) {}
      }
      pb.textContent = "已上传 " + ok + "/" + ids.length;
    };
    document.getElementById("warn").textContent = "当前是本地文件模式，标完点「上传到本地服务」";
  }
  i = 0;
  while (i < DATA.length && S[DATA[i].id]) i++;
  render();
}
boot();
</script></body></html>
"""


if __name__ == "__main__":
    os.makedirs(os.path.join(ROOT, "annotation"), exist_ok=True)
    main()
