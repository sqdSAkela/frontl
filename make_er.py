# -*- coding: utf-8 -*-
"""Рисует ER-диаграмму базы данных «Дневник тренировок»."""
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch, Rectangle

FONT = "DejaVu Sans"
plt.rcParams["font.family"] = FONT

GREEN = "#14532d"
HEAD = "#14532d"
INK = "#16222e"
LINE = "#8aa0b4"

fig, ax = plt.subplots(figsize=(12.4, 7.7), dpi=170)
ax.set_xlim(0, 15.2)
ax.set_ylim(0, 9.4)
ax.axis("off")


def table(x, y, w, title, rows):
    """rows: (marker, name, type)"""
    h = 0.62 + 0.33 * len(rows) + 0.14
    ax.add_patch(
        FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0,rounding_size=0.10",
                       fc="white", ec=LINE, lw=1.3, zorder=3)
    )
    ax.add_patch(
        FancyBboxPatch((x, y + h - 0.55), w, 0.55, boxstyle="round,pad=0,rounding_size=0.10",
                       fc=HEAD, ec=HEAD, lw=1.0, zorder=4)
    )
    ax.add_patch(Rectangle((x, y + h - 0.55), w, 0.12, fc=HEAD, ec="none", zorder=4))
    ax.text(x + 0.18, y + h - 0.28, title, color="white", fontsize=15, fontweight="bold",
            va="center", zorder=5)
    for i, (mark, name, typ) in enumerate(rows):
        yy = y + h - 0.80 - i * 0.33
        if mark:
            ax.text(x + 0.18, yy, mark, fontsize=11, color="#b45309", fontweight="bold",
                    va="center", zorder=5)
        ax.text(x + 0.62, yy, name, fontsize=13.5, color=INK, va="center", zorder=5)
        ax.text(x + w - 0.16, yy, typ, fontsize=12, color="#64748b", va="center",
                ha="right", zorder=5)
        if i < len(rows) - 1:
            ax.plot([x + 0.14, x + w - 0.14], [yy - 0.165, yy - 0.165],
                    color="#e2e8f0", lw=0.8, zorder=4)
    return {"x0": x, "x1": x + w, "y0": y, "y1": y + h}


users = table(0.45, 4.95, 4.4, "users", [
    ("PK", "id", "INTEGER"),
    ("", "name", "TEXT"),
    ("", "email", "TEXT UNIQUE"),
    ("", "password_hash", "TEXT"),
    ("", "role", "TEXT"),
    ("", "created_at", "TEXT"),
])
sessions = table(0.45, 1.05, 4.4, "sessions", [
    ("PK", "token", "TEXT"),
    ("FK", "user_id", "INTEGER"),
    ("", "created_at", "TEXT"),
    ("", "expires_at", "TEXT"),
])
exercises = table(5.75, 6.45, 4.4, "exercises", [
    ("PK", "id", "INTEGER"),
    ("FK", "user_id", "INTEGER"),
    ("", "name", "TEXT"),
    ("", "muscle_group", "TEXT"),
])
workouts = table(5.75, 3.05, 4.4, "workouts", [
    ("PK", "id", "INTEGER"),
    ("FK", "user_id", "INTEGER"),
    ("", "date", "TEXT"),
    ("", "title", "TEXT"),
    ("", "note", "TEXT"),
    ("", "created_at", "TEXT"),
])
sets = table(10.7, 2.35, 4.05, "workout_sets", [
    ("PK", "id", "INTEGER"),
    ("FK", "workout_id", "INTEGER"),
    ("FK", "exercise_id", "INTEGER"),
    ("", "weight", "REAL"),
    ("", "reps", "INTEGER"),
    ("", "position", "INTEGER"),
])


def link(p1, p2, rad=0.0, one="1", many="N"):
    ax.add_patch(
        FancyArrowPatch(p1, p2, arrowstyle="-|>", mutation_scale=14, lw=1.4,
                        color=GREEN, connectionstyle=f"arc3,rad={rad}", zorder=2,
                        shrinkA=0, shrinkB=2)
    )
    mx, my = (p1[0] + p2[0]) / 2, (p1[1] + p2[1]) / 2
    ax.text(mx - 0.14, my + 0.14, one, fontsize=12, color=GREEN, fontweight="bold", ha="center")
    ax.text(mx + 0.16, my - 0.20, many, fontsize=12, color=GREEN, fontweight="bold", ha="center")


link((users["x1"], 6.95), (exercises["x0"], 7.55), rad=-0.08)
link((users["x1"], 5.65), (workouts["x0"], 4.55), rad=0.06)
link((2.65, users["y0"]), (2.65, sessions["y1"]), one="1", many="N")
link((workouts["x1"], 4.05), (sets["x0"], 4.25), rad=0.05)
link((exercises["x1"], 7.30), (12.7, sets["y1"]), rad=-0.18)

ax.text(0.45, 9.15, "ER-диаграмма базы данных «Дневник тренировок»",
        fontsize=17, fontweight="bold", color=GREEN)
ax.text(0.45, 8.80, "5 таблиц, 4 внешних ключа; PK — первичный ключ, FK — внешний ключ",
        fontsize=12, color="#64748b")

fig.tight_layout(pad=0.3)
fig.savefig("er_diagram.png", facecolor="white")
print("saved er_diagram.png")
