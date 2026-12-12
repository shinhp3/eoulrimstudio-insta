#!/usr/bin/env python3
"""인스타 피드용 4:5 (1080x1350) 이미지 만들기.

사용법:
  python3 tools/make_ig.py SRC OUT [--focus-x 0.5] [--focus-y 0.5] [--mode crop|pad]

- crop (기본): 4:5로 잘라 냄. focus-x / focus-y(0~1)로 남길 위치를 정함 (0.5 = 가운데).
- pad: 자르지 않고 4:5 캔버스 안에 사진 전체를 넣음. 여백은 사진 가장자리 색의 평균으로 채움.
  가로로 긴 사진에서 잔이 잘릴 것 같을 때 사용.
"""
import argparse
from PIL import Image, ImageOps, ImageStat

W, H = 1080, 1350


def edge_color(img):
    w, h = img.size
    strips = [img.crop((0, 0, w, max(1, h // 50))), img.crop((0, h - max(1, h // 50), w, h)),
              img.crop((0, 0, max(1, w // 50), h)), img.crop((w - max(1, w // 50), 0, w, h))]
    means = [ImageStat.Stat(s).mean for s in strips]
    return tuple(int(sum(m[i] for m in means) / len(means)) for i in range(3))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("src")
    ap.add_argument("out")
    ap.add_argument("--focus-x", type=float, default=0.5)
    ap.add_argument("--focus-y", type=float, default=0.5)
    ap.add_argument("--mode", choices=["crop", "pad"], default="crop")
    a = ap.parse_args()

    img = ImageOps.exif_transpose(Image.open(a.src)).convert("RGB")
    w, h = img.size
    if min(w, h) < 1080:
        print(f"경고: 원본이 작아요 ({w}x{h}px). 짧은 쪽이 1080px보다 작아서 흐릿하게 보일 수 있어요")

    if a.mode == "pad":
        scale = min(W / w, H / h)
        resized = img.resize((round(w * scale), round(h * scale)), Image.LANCZOS)
        canvas = Image.new("RGB", (W, H), edge_color(img))
        canvas.paste(resized, ((W - resized.width) // 2, (H - resized.height) // 2))
        out = canvas
    else:
        target = W / H
        if w / h > target:  # 가로가 넓음 → 좌우를 자름
            cw, ch = round(h * target), h
        else:  # 세로가 김 → 위아래를 자름
            cw, ch = w, round(w / target)
        left = min(max(0, round(a.focus_x * w - cw / 2)), w - cw)
        top = min(max(0, round(a.focus_y * h - ch / 2)), h - ch)
        out = img.crop((left, top, left + cw, top + ch)).resize((W, H), Image.LANCZOS)

    out.save(a.out, "JPEG", quality=90, progressive=True)
    print(f"{a.out} {out.size[0]}x{out.size[1]}")


if __name__ == "__main__":
    main()
