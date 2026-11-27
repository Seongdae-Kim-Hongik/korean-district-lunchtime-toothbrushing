# Draws Figures 1-3 from the model results.
import os, json, sys, unicodedata
import numpy as np, pandas as pd, geopandas as gpd
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, FancyArrow
from PIL import Image
H = os.path.dirname(os.path.abspath(__file__)); L = os.path.dirname(os.path.abspath(__file__)); WK = os.path.dirname(os.path.dirname(L)); RES = os.path.join(L, "results_std3")
OUT = os.path.join(L, "figures"); os.makedirs(OUT, exist_ok=True)
J = json.load(open(os.path.join(L, "numbers_brsh.json"), encoding="utf-8"))
TICK = 8; LET = 11; plt.rcParams.update({"font.family": "Arial", "font.size": TICK, "axes.labelsize": TICK, "xtick.labelsize": TICK, "ytick.labelsize": TICK, "legend.fontsize": TICK})
DPI = 600; W = 174 / 25.4; NFC = lambda s: unicodedata.normalize("NFC", str(s))
LAB = {"walking_practice_rate": "Walking practice", "moderate_pa_rate": "MVPA", "public_sports_facilities_per_100k": "Public sports facilities",
       "village_sports_facilities_per_100k": "Village sports facilities", "dentists_per_100k": "Dentists (log)", "tertiary_educated_share": "Tertiary education",
       "basic_livelihood_rate": "Basic-livelihood recipients", "ext__regular_employee_share": "Regular employees", "current_smoking_rate": "Current smoking",
       "high_risk_drinking_rate": "High-risk drinking"}
def letter(fig, ax, s, dx=0.0):
    p = ax.get_position(); fig.text(p.x0 + dx, p.y1 + 0.01, s, fontsize=LET, fontweight="bold", ha="left", va="bottom")
def save(fig, k):
    png = os.path.join(OUT, f"Fig{k}.png"); tif = os.path.join(OUT, f"Fig{k}.tif")
    fig.savefig(png, dpi=DPI, bbox_inches="tight", pad_inches=0.04, facecolor="white"); plt.close(fig)
    im = Image.open(png).convert("RGB"); im.save(tif, dpi=(DPI, DPI), compression="tiff_lzw")
    im.resize((max(1, im.width // 6), max(1, im.height // 6))).save(os.path.join(OUT, f"Fig{k}_preview.png")); os.remove(png); return tif
def scalebar(ax, km=100):
    x0, x1 = ax.get_xlim(); y0, y1 = ax.get_ylim(); Lm = km * 1000; x = x1 - (x1 - x0) * 0.22 - Lm; y = y0 + (y1 - y0) * 0.04; h = (y1 - y0) * 0.008
    for i in range(2): ax.add_patch(Rectangle((x + i * Lm / 2, y), Lm / 2, h, facecolor="black" if i == 0 else "white", edgecolor="black", lw=0.4))
    ax.text(x, y + 2.2 * h, "0", ha="right", va="bottom", fontsize=TICK); ax.text(x + Lm, y + 2.2 * h, f"{km} km", ha="left", va="bottom", fontsize=TICK)
def north(ax):
    x0, x1 = ax.get_xlim(); y0, y1 = ax.get_ylim(); x = x1 - (x1 - x0) * 0.08; y = y1 - (y1 - y0) * 0.16; Ln = (y1 - y0) * 0.07
    ax.add_patch(FancyArrow(x, y, 0, Ln, width=Ln * 0.12, head_width=Ln * 0.45, head_length=Ln * 0.4, length_includes_head=True, color="black"))
    ax.text(x, y + Ln * 1.08, "N", ha="center", va="bottom", fontsize=TICK, fontweight="bold")
G = gpd.read_file(os.environ.get("ST_SHP", os.path.join(WK, "00_shp", "final.shp"))); G = G.set_crs(5179, allow_override=True) if G.crs is None else G
G["sigungu_cd"] = G["sigungu_cd"].astype(str).str.replace(r"\.0$", "", regex=True)
POOL = pd.read_csv(os.path.join(WK, ".", "sk", "02_panel", "EXT_canonical_pool_BRSH_261127.csv"), encoding="utf-8-sig", dtype={"sigungu_cd": str})
CODE = POOL[POOL.year == 2024].assign(fbd_region=lambda d: d.fbd_region.map(NFC)).set_index("fbd_region").sigungu_cd
FO = pd.read_csv(os.path.join(WK, "02_panel", "BRSH_fh_outcomes.csv"), encoding="utf-8-sig"); FO["sigungu_cd"] = FO.fbd_region.map(NFC).map(CODE)
SP = pd.read_csv(os.path.join(RES, "S3_spatial_OR.csv"), encoding="utf-8-sig"); SP["sigungu_cd"] = SP.fbd_region.map(NFC).map(CODE)
assert FO.sigungu_cd.notna().all() and SP.sigungu_cd.notna().all()

def fig1():
    a = FO[FO.year <= 2016].groupby("sigungu_cd").SR.mean(); b = FO[FO.year >= 2020].groupby("sigungu_cd").SR.mean()
    g = G.merge(a.rename("A").reset_index(), on="sigungu_cd", validate="one_to_one").merge(b.rename("B").reset_index(), on="sigungu_cd").merge(SP[["sigungu_cd", "OR", "class"]], on="sigungu_cd")
    assert len(g) == 229
    fig, ax = plt.subplots(1, 3, figsize=(W, W * 0.55)); vmin, vmax = np.floor(min(g.A.min(), g.B.min())), np.ceil(max(g.A.max(), g.B.max()))
    for i, col in enumerate(("A", "B")): g.plot(column=col, ax=ax[i], cmap="viridis", vmin=vmin, vmax=vmax, edgecolor="#444444", linewidth=0.1)
    sm = plt.cm.ScalarMappable(cmap="viridis", norm=plt.Normalize(vmin, vmax)); cb = fig.colorbar(sm, ax=ax[:2], orientation="horizontal", fraction=0.05, pad=0.03, shrink=0.6); cb.set_label("Age–sex standardised prevalence (%)")
    bins = [0, 0.85, 0.95, 1.00, 1.05, 1.18, 99]; labs = ["<0.85", "0.85–0.94", "0.95–0.99", "1.00–1.04", "1.05–1.17", "≥1.18"]
    cols = ["#2166AC", "#67A9CF", "#D1E5F0", "#FDDBC7", "#EF8A62", "#B2182B"]
    k = pd.cut(g.OR, bins, right=False, labels=False)
    for i, c in enumerate(cols): g[k == i].plot(ax=ax[2], color=c, edgecolor="#888888", linewidth=0.1)
    g[g["class"] != "neutral"].boundary.plot(ax=ax[2], color="black", linewidth=0.25)
    hs = [Rectangle((0, 0), 1, 1, facecolor=c, edgecolor="#444444", lw=0.3) for c in cols]
    ax[2].legend(hs, [f"{l} ({int((k == i).sum())})" for i, l in enumerate(labs)], loc="upper center", bbox_to_anchor=(0.5, -0.02), ncol=2, frameon=False, fontsize=TICK, handlelength=1, columnspacing=0.8)
    for x in ax: x.set_axis_off(); x.set_aspect("equal"); scalebar(x); north(x)
    fig.canvas.draw()
    for i, x in enumerate(ax): letter(fig, x, "abc"[i])
    return save(fig, 1)

def fig2():
    hyp = list(LAB); fig, ax = plt.subplots(figsize=(W, W * 0.6)); ys = np.arange(len(hyp))[::-1]
    for y, v in zip(ys, hyp):
        m = J["main"][v]; k4 = J["KH"]["KH_IV"][v]; b = J["between_within"]["between"][v]; w = J["between_within"]["within"][v]
        for off, d, mk, c, lab in ((0.24, m, "o", "black", "Main model"), (0.08, k4, "s", "#1B7837", "Space–time interaction (KH type IV)"), (-0.08, b, "^", "#2166AC", "Between-district"), (-0.24, w, "v", "#B2182B", "Within-district")):
            ax.plot([d["lo"], d["hi"]], [y + off] * 2, color=c, lw=0.9); ax.plot(d["OR"], y + off, mk, color=c, ms=3.8, mfc=c if d["cred"] else "white", label=lab if y == ys[0] else None)
    ax.axvline(1, color="grey", lw=0.6, ls="--"); ax.set_yticks(ys); ax.set_yticklabels([LAB[v] for v in hyp]); ax.set_xlabel("Odds ratio per 1 SD (95% credible interval)")
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.12), ncol=2, frameon=False, fontsize=TICK); ax.spines[["top", "right"]].set_visible(False)
    return save(fig, 2)

def fig3():
    yrs = sorted(int(y) for y in J["year"]); md = [J["year"][str(y)]["median"] for y in yrs]; p10 = [J["year"][str(y)]["p10"] for y in yrs]; p90 = [J["year"][str(y)]["p90"] for y in yrs]
    pw = [J["year_moran"][str(y)]["SR_popw"] for y in yrs]; ye = [J["year_effect"][str(y)] for y in yrs]; mi = [J["year_moran"][str(y)]["I"] for y in yrs]
    fig, ax = plt.subplots(1, 2, figsize=(W, W * 0.50)); fig.subplots_adjust(wspace=0.55, bottom=0.30)
    ax[0].fill_between(yrs, p10, p90, color="#9ECAE1", alpha=0.6, label="10th–90th percentile"); ax[0].plot(yrs, md, "o-", color="#08519C", ms=3, lw=1, label="District median")
    ax[0].plot(yrs, pw, "s--", color="black", ms=2.8, lw=0.8, label="Population-weighted mean"); ax[0].axvline(2019.5, color="grey", ls=":", lw=0.8)
    ax[0].set_ylabel("Prevalence (%)"); ax[0].legend(frameon=False, loc="upper center", bbox_to_anchor=(0.5, -0.15), ncol=1, fontsize=TICK)
    ax[1].plot(yrs, [e["rw1"] for e in ye], "o-", color="black", ms=3, lw=1, label="Year effect (logit, RW1)")
    ax[1].fill_between(yrs, [e["lo"] for e in ye], [e["hi"] for e in ye], color="grey", alpha=0.25)
    ax2 = ax[1].twinx(); ax2.plot(yrs, mi, "^-", color="#B2182B", ms=3, lw=0.8, label="Moran's I"); ax2.set_ylabel("Moran's I", color="#B2182B"); ax2.tick_params(axis="y", colors="#B2182B")
    ax[1].axvline(2019.5, color="grey", ls=":", lw=0.8); ax[1].set_ylabel("Year effect (logit scale)"); ax[1].axhline(0, color="grey", lw=0.5)
    h1, l1 = ax[1].get_legend_handles_labels(); h2, l2 = ax2.get_legend_handles_labels(); ax[1].legend(h1 + h2, l1 + l2, frameon=False, loc="upper center", bbox_to_anchor=(0.5, -0.15), ncol=1, fontsize=TICK)
    for x in ax: x.set_xticks(yrs[::2]); x.spines["top"].set_visible(False)
    fig.canvas.draw()
    for i, x in enumerate(ax): letter(fig, x, "ab"[i], dx=-0.07)
    return save(fig, 3)
if __name__ == "__main__":
    for f in (fig1, fig2, fig3): print(f())
