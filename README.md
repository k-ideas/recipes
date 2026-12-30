# 菜谱

以中餐和中式点心为主的菜谱，正在整理。

## clone 后先启用提交检查

```bash
git config core.hooksPath .githooks
```

需要 `exiftool`（macOS：`brew install exiftool`）。启用后每次提交会清理暂存的图片（按 Orientation 转正，删掉元数据，只留 ICC），清理会覆盖工作区里的文件，原图请放在仓库外。只接受 jpg、jpeg、png、webp。

手动检查：`python3 scripts/check_images.py <图片>`；手动清理：`python3 scripts/clean_images.py <图片>`。
