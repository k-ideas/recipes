#!/usr/bin/env python3
"""原地清理图片：按 Orientation 把画面转正，再删掉全部元数据，只保留 ICC。

用法：python3 scripts/clean_images.py <图片>...
会覆盖传入的文件，原图请另外保存在仓库外。转正用 macOS 自带的 sips。
"""
import os
import shutil
import subprocess
import sys
import tempfile

sys.dont_write_bytecode = True
from check_images import ALLOWED, image_type, read_tags, require_exiftool

# EXIF Orientation -> 依次执行的 sips 操作
TRANSFORMS = {
    2: [["-f", "horizontal"]],
    3: [["-r", "180"]],
    4: [["-f", "vertical"]],
    5: [["-r", "90"], ["-f", "horizontal"]],
    6: [["-r", "90"]],
    7: [["-r", "270"], ["-f", "horizontal"]],
    8: [["-r", "270"]],
}


def run(cmd):
    # 不回显工具的输出：里面可能带元数据的值
    if subprocess.run(cmd, capture_output=True).returncode != 0:
        raise RuntimeError(f"{cmd[0]} 执行失败")


def orientation(path):
    out = subprocess.run(["exiftool", "-n", "-s3", "-IFD0:Orientation", path],
                         capture_output=True, text=True).stdout.strip()
    if not out:
        out = subprocess.run(["exiftool", "-n", "-s3", "-Orientation", path],
                             capture_output=True, text=True).stdout.strip()
    return int(out.split()[0]) if out else 1


def clean(path):
    path = os.path.abspath(path)
    kind = image_type(path, read_tags(path))
    ext = os.path.splitext(path)[1].lower()
    if kind not in ALLOWED or ext not in ALLOWED[kind]:
        raise RuntimeError("类型不允许，或扩展名和真实类型不一致")
    steps = TRANSFORMS.get(orientation(path), [])
    if steps and kind.endswith("WEBP"):
        raise RuntimeError("带旋转标记的 webp 无法转正，请先转成 jpg")
    if steps and not shutil.which("sips"):
        raise RuntimeError("需要旋转，但没有找到 sips（仅 macOS 自带）")
    # 在临时副本上做完再替换，避免中途失败后下次重复旋转
    with tempfile.TemporaryDirectory() as tmp:
        work = os.path.join(tmp, "image" + ext)
        shutil.copyfile(path, work)
        for step in steps:
            quality = ["-s", "formatOptions", "95"] if kind == "JPEG" else []
            run(["sips", *quality, *step, work])
        run(["exiftool", "-q", "-overwrite_original", "-all=", "--icc_profile:all", work])
        if steps and ("ICC_Profile" in {group for group, _, _ in read_tags(path)}):
            # sips 旋转时会丢掉 ICC，从原图写回
            run(["exiftool", "-q", "-overwrite_original", "-tagsfromfile", path, "-icc_profile", work])
        shutil.copyfile(work, path)


def main(argv):
    require_exiftool()
    failed = False
    for path in argv:
        try:
            clean(path)
        except (RuntimeError, OSError, ValueError) as error:
            failed = True
            print(f"清理失败 {path}: {error}", file=sys.stderr)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
