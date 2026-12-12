# game_editor 在线源（Mod 库 + 更新）

这个仓库就是修改器「⑥ 在线 / Mod / 更新」里填的那个**在线源地址**。

- `index.json` —— 清单：Mod 列表 + 最新软件版本
- `mods/*.json` —— 每个 Mod 一个文件，声明式动作，不含任何可执行代码
- `app/version.json` —— 软件更新信息（可选）
- `tools/make_index.py` —— 加完 Mod 后运行它，自动重算 sha256 并重建 index.json

## 用法

在修改器里打开 ⑥ 页，把下面这行填进「在线源」，然后点「保存并刷新」：

```
https://zhangmingjian6666-max.github.io/game-editor-mods/
```

## 自己加一个 Mod

1. 照 `mods/money-max.json` 的样子写一个新的 `mods/我的mod.json`
2. `python tools/make_index.py`
3. 把新文件和 `index.json` 一起上传

动作白名单见修改器 ⑦ 说明页 / 主 README。**没在白名单里的动作会被直接拒绝**，所以谁上传了坏 Mod 也执行不了代码。
