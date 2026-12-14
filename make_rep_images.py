# -*- coding: utf-8 -*-
"""Готовит рисунки для отчёта: склейка скриншотов и обрезка полей."""
from PIL import Image

BG = (242, 245, 248)


def crop(name, box):
    im = Image.open(f"screenshots/{name}").convert("RGB")
    return im.crop(box)


def pair(images, out, height=760, gap=28, pad=18):
    scaled = []
    for im in images:
        w = round(im.width * height / im.height)
        scaled.append(im.resize((w, height), Image.LANCZOS))
    width = sum(im.width for im in scaled) + gap * (len(scaled) - 1) + pad * 2
    canvas = Image.new("RGB", (width, height + pad * 2), BG)
    x = pad
    for im in scaled:
        canvas.paste(im, (x, pad))
        x += im.width + gap
    canvas.save(f"screenshots/{out}")
    print(out, canvas.size)


def single(name, box, out):
    im = crop(name, box)
    im.save(f"screenshots/{out}")
    print(out, im.size)


pair([crop("login.png", (430, 185, 850, 675)),
      crop("workouts.png", (0, 0, 1280, 780))], "pair_login_list.png")

pair([crop("workout.png", (0, 0, 1280, 690)),
      crop("form.png", (0, 0, 1280, 845))], "pair_card_form.png")

single("admin.png", (0, 55, 1280, 352), "admin_trim.png")
single("login.png", (410, 180, 870, 690), "login_trim.png")
single("workouts.png", (0, 0, 1280, 800), "list_trim.png")
print("done")
