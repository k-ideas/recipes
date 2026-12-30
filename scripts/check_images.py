#!/usr/bin/env python3
"""检查图片里有没有元数据。只打印文件名和字段名，不打印值。

用法：python3 scripts/check_images.py <文件>...
非图片文件跳过；任何一项不通过、或没装 exiftool，退出码非 0。
"""
import json
import os
import shutil
import subprocess
import sys

ALLOWED = {"JPEG": {".jpg", ".jpeg"}, "PNG": {".png"}, "WEBP": {".webp"}, "Extended WEBP": {".webp"}}
IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".webp", ".heic", ".heif", ".gif", ".tif", ".tiff",
              ".bmp", ".avif", ".svg", ".dng"}
BAD_GROUPS = {"EXIF", "XMP", "IPTC", "MakerNotes", "Photoshop", "MPF", "QuickTime"}
PNG_STRUCTURAL = {"ImageWidth", "ImageHeight", "BitDepth", "ColorType", "Compression", "Filter",
                  "Interlace", "Palette", "Transparency", "BackgroundColor", "Gamma",
                  "SRGBRendering", "SignificantBits", "PixelsPerUnitX", "PixelsPerUnitY",
                  "PixelUnits", "WhitePointX", "WhitePointY", "RedX", "RedY", "GreenX", "GreenY",
                  "BlueX", "BlueY", "AnimationFrames", "AnimationPlays", "ProfileName"}  # ProfileName 属于 ICC


def require_exiftool():
    if not shutil.which("exiftool"):
        sys.exit("没有找到 exiftool，无法检查图片（macOS：brew install exiftool）。")


def read_tags(path):
    """返回 {(family0, family1, tag): value}。读不出来返回 {}。"""
    out = subprocess.run(["exiftool", "-j", "-a", "-G0:1", "-s", os.path.abspath(path)],
                         capture_output=True).stdout
    try:
        data = json.loads(out.decode("utf-8", "replace"))[0]
    except (ValueError, IndexError):
        return {}
    tags = {}
    for key, value in data.items():
        parts = key.split(":")
        if len(parts) >= 2:
            tags[(parts[0], parts[-2], parts[-1])] = value
    return tags


def image_type(path, tags):
    """按文件内容判断类型；不是图片（也不是视频）返回 None。"""
    mime = str(tags.get(("File", "File", "MIMEType"), ""))
    if mime.startswith(("image/", "video/")):
        return str(tags.get(("File", "File", "FileType"), "未知"))
    return None


def forbidden_fields(tags):
    found = set()
    for group0, group1, name in tags:
        bad = (group0 in BAD_GROUPS or "Comment" in name
               or (group0 == "PNG" and group1 == "PNG" and name not in PNG_STRUCTURAL))
        if bad:
            found.add(f"{group1}:{name}")
    return sorted(found)


def check(path):
    """返回问题列表；空列表表示通过。"""
    tags = read_tags(path)
    kind = image_type(path, tags)
    ext = os.path.splitext(path)[1].lower()
    if kind is None:
        return ["扩展名是图片，但内容不是可识别的图片"] if ext in IMAGE_EXTS else []
    if kind not in ALLOWED:
        return [f"不允许的类型 {kind}（只允许 jpg、jpeg、png、webp）"]
    problems = []
    if ext not in ALLOWED[kind]:
        problems.append(f"扩展名和真实类型 {kind} 不一致")
    return problems + forbidden_fields(tags)


def main(argv):
    require_exiftool()
    failed = False
    for path in argv:
        problems = check(path) if os.path.isfile(path) else ["文件不存在"]
        if problems:
            failed = True
            print(f"不通过 {path}: {', '.join(problems)}", file=sys.stderr)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
