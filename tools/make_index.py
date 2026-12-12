# -*- coding: utf-8 -*-
"""把 mods/ 文件夹里的每个 .json 自动汇总成 index.json（自动算 sha256）。
用法：  python tools/make_index.py
以后你加了自己的 Mod，只要把它丢进 mods/ 再运行一次这个脚本、重新上传 index.json 就行。
"""
import hashlib, json, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MODS = os.path.join(ROOT, "mods")
INDEX = os.path.join(ROOT, "index.json")
APP_VER = os.path.join(ROOT, "app", "version.json")

def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 16), b""):
            h.update(chunk)
    return h.hexdigest()

def main():
    items, bad = [], 0
    for name in sorted(os.listdir(MODS)):
        if not name.endswith(".json"):
            continue
        p = os.path.join(MODS, name)
        try:
            mod = json.load(open(p, encoding="utf-8"))
        except Exception as e:
            print("  [跳过] %s 不是合法 JSON: %s" % (name, e)); bad += 1; continue
        if not mod.get("actions"):
            print("  [跳过] %s 没有 actions" % name); bad += 1; continue
        items.append({
            "id": mod.get("id") or os.path.splitext(name)[0],
            "name": mod.get("name", ""),
            "engine": mod.get("engine", "any"),
            "target": mod.get("target", "save"),
            "version": str(mod.get("version", "1.0.0")),
            "author": mod.get("author", ""),
            "description": mod.get("description", ""),
            "url": "mods/" + name,
            "sha256": sha256(p),
            "tags": mod.get("tags", []),
        })
        print("  [ok] %-20s %s" % (name, items[-1]["sha256"][:12]))

    latest = {"version": "1.1.0", "notes": "还没有发布软件更新包。", "url": "", "sha256": "", "size": 0}
    if os.path.exists(APP_VER):
        try:
            v = json.load(open(APP_VER, encoding="utf-8"))
            latest.update({k: v.get(k, latest[k]) for k in ("version", "notes", "url", "sha256", "size")})
        except Exception as e:
            print("  [警告] app/version.json 读不了: %s" % e)

    data = {"app": "game_editor", "format": 1, "latest": latest, "mods": items}
    json.dump(data, open(INDEX, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    print("\n已写入 index.json：%d 个 Mod，%d 个被跳过。" % (len(items), bad))
    print("别忘了把 index.json 重新上传到 GitHub。")
    return 0

if __name__ == "__main__":
    sys.exit(main())
