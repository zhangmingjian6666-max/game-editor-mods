# -*- coding: utf-8 -*-
"""把本地 mods_site 文件夹按原目录结构上传到 GitHub 仓库（不依赖网页拖拽）。

用法：双击 上传到GitHub.bat   （或  python tools/upload_to_github.py）

特点：
  * 仓库名写死，不用输入，避免输错
  * 只上传真正需要的文件，自动跳过 "index (2).json" 这类重复副本、.bat、说明文档
  * 令牌做格式校验，粘错会提示重输，而不是抛红色异常
  * 全部错误信息都是中文人话，不会甩 Traceback
"""
import base64
import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEFAULT_REPO = "zhangmingjian6666-max/game-editor-mods"
DEFAULT_BRANCH = "main"
API = os.environ.get("GITHUB_API", "https://api.github.com").rstrip("/")

SKIP_DIRS = {".git", "__pycache__", ".idea", ".vscode"}
SKIP_FILES = {
    ".upload_remember.json", ".nojekyll",
    "上传到GitHub.bat", "上传步骤.md", "README (2).md",
}
# Windows 解压/复制产生的 "xxx (2).json"、"xxx - 副本.json" 全部忽略
DUP_RE = re.compile(r"(\s\(\d+\)| - 副本| copy)(\.[^.]+)?$", re.I)
TOKEN_RE = re.compile(r"^(github_pat_[A-Za-z0-9_]{20,}|ghp_[A-Za-z0-9]{20,}|[0-9a-fA-F]{40})$")
REPO_RE = re.compile(r"^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+$")


def say(msg=""):
    print(msg, flush=True)


def api(method, path, token, payload=None):
    """返回 (状态码, 字典)。任何异常都转成人话，不抛出去。"""
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    try:
        req = urllib.request.Request(API + path, data=data, method=method)
        req.add_header("Authorization", "Bearer " + token)
        req.add_header("Accept", "application/vnd.github+json")
        req.add_header("X-GitHub-Api-Version", "2022-11-28")
        req.add_header("User-Agent", "game-editor-mod-uploader")
        if data:
            req.add_header("Content-Type", "application/json")
        with urllib.request.urlopen(req, timeout=60) as r:
            body = r.read().decode("utf-8", "replace")
            return r.status, (json.loads(body) if body.strip() else {})
    except urllib.error.HTTPError as e:
        raw = e.read().decode("utf-8", "replace")
        try:
            msg = json.loads(raw).get("message", raw)
        except Exception:
            msg = raw
        return e.code, {"message": msg}
    except urllib.error.URLError as e:
        return 0, {"message": "网络连不上 GitHub（%s）。国内需开代理/梯子后重试。" % e.reason}
    except Exception as e:  # InvalidURL、超时等一律兜住
        return 0, {"message": "请求出错：%s" % e}


def collect(root):
    out, skipped = [], []
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = sorted(d for d in dirnames if d not in SKIP_DIRS)
        for name in sorted(filenames):
            if name in SKIP_FILES or name.startswith(".") or DUP_RE.search(name):
                skipped.append(name)
                continue
            full = os.path.join(dirpath, name)
            out.append((os.path.relpath(full, root).replace(os.sep, "/"), full))
    out.sort()
    return out, skipped


def memo_file():
    return os.path.join(HERE, ".upload_remember.json")


def load_memo():
    try:
        with open(memo_file(), encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}


def save_memo(d):
    try:
        with open(memo_file(), "w", encoding="utf-8") as f:
            json.dump(d, f, ensure_ascii=False, indent=2)
    except Exception:
        pass


def ask_token(memo):
    tok = os.environ.get("GITHUB_TOKEN", "").strip() or memo.get("token", "").strip()
    if TOKEN_RE.match(tok):
        return tok
    for _ in range(3):
        say("")
        say("请粘贴 GitHub 令牌（github_pat_ 开头），然后按回车：")
        say("（生成方法：github.com/settings/personal-access-tokens/new ；")
        say("  Repository access 选 game-editor-mods，Permissions → Contents = Read and write）")
        try:
            val = input("令牌: ").strip().strip('"').strip("'")
        except (EOFError, KeyboardInterrupt):
            val = ""
        if TOKEN_RE.match(val):
            return val
        if not val:
            say("没读到内容（可能是没粘贴上）。再试一次：")
        else:
            say("这串不像令牌（长度 %d，开头 %r）。应该以 github_pat_ 开头，复制时别漏字符。"
                % (len(val), val[:12]))
    return ""


def main():
    repo = DEFAULT_REPO
    branch = DEFAULT_BRANCH
    message = "更新 Mod 源"
    no_save = False
    argv = sys.argv[1:]
    for i, a in enumerate(argv):
        if a == "--no-save-token":
            no_save = True
        elif a == "--repo" and i + 1 < len(argv):
            repo = argv[i + 1].strip()
        elif a == "--dry-run":
            global DRY
            DRY = True

    say("=" * 52)
    say("  上传 Mod 源到 GitHub")
    say("=" * 52)
    if not REPO_RE.match(repo):
        say("仓库名 %r 不合法，已自动改用 %s" % (repo, DEFAULT_REPO))
        repo = DEFAULT_REPO
    say("仓库: %s    分支: %s" % (repo, branch))
    say("本地目录: %s" % HERE)

    files, skipped = collect(HERE)
    say("")
    say("要上传 %d 个文件：" % len(files))
    for rel, _ in files:
        say("    " + rel)
    if skipped:
        say("自动忽略 %d 个（重复副本 / 说明 / 批处理）：" % len(skipped))
        say("    " + "、".join(skipped[:12]) + (" …" if len(skipped) > 12 else ""))
    if not files:
        say("没有可上传的文件，退出。")
        return 1
    if globals().get("DRY"):
        say("\n仅演示模式，未上传。")
        return 0

    memo = load_memo()
    token = ask_token(memo)
    if not token:
        say("\n没有有效令牌，退出。")
        return 2

    say("")
    say("检查令牌与仓库权限…")
    st, info = api("GET", "/repos/%s" % repo, token)
    if st == 200:
        say("OK：%s（默认分支 %s）" % (info.get("full_name", repo), (info.get("default_branch") or "?")))
    elif st == 401:
        say("令牌无效或已过期（401）。请重新生成一个再运行。")
        return 2
    elif st == 403:
        say("令牌权限不足（403）：需要在 Permissions 里把 Contents 设为 Read and write。")
        return 2
    elif st == 404:
        say("找不到仓库 %s（404）：确认 Repository access 里勾了 game-editor-mods。" % repo)
        return 2
    else:
        say("无法访问仓库：%s" % info.get("message"))
        return 1

    say("")
    say("开始上传…")
    ok = same = bad = 0
    for idx, (rel, full) in enumerate(files, 1):
        with open(full, "rb") as f:
            raw = f.read()
        payload = {"message": "%s: %s" % (message, rel),
                   "content": base64.b64encode(raw).decode("ascii"),
                   "branch": branch}
        st, cur = api("GET", "/repos/%s/contents/%s?ref=%s"
                      % (repo, urllib.parse.quote(rel), branch), token)
        if st == 200 and isinstance(cur, dict) and cur.get("sha"):
            st2, blob = api("GET", "/repos/%s/git/blobs/%s" % (repo, cur["sha"]), token)
            if st2 == 200:
                try:
                    remote = base64.b64decode(blob.get("content", "") or "")
                except Exception:
                    remote = b""
                if remote == raw:
                    say("[%d/%d] 没变化  %s" % (idx, len(files), rel))
                    same += 1
                    continue
            payload["sha"] = cur["sha"]
        elif st not in (200, 404):
            say("[%d/%d] 读取失败 %s → %s" % (idx, len(files), rel, cur.get("message")))
            bad += 1
            continue

        st, res = api("PUT", "/repos/%s/contents/%s"
                      % (repo, urllib.parse.quote(rel)), token, payload)
        if st in (200, 201):
            say("[%d/%d] 已上传  %s" % (idx, len(files), rel))
            ok += 1
        else:
            say("[%d/%d] 失败    %s → %s %s"
                % (idx, len(files), rel, st, res.get("message")))
            bad += 1

    say("")
    say("-" * 52)
    say("完成：上传 %d 个，未变化 %d 个，失败 %d 个" % (ok, same, bad))
    memo.update({"repo": repo, "branch": branch})
    if not no_save:
        memo["token"] = token
    save_memo(memo)
    if bad:
        say("有失败项。常见原因：令牌不是 Read and write / 令牌过期 / 网络断。")
        return 1
    say("去这里看：https://github.com/%s" % repo)
    return 0


DRY = False

if __name__ == "__main__":
    sys.exit(main())
