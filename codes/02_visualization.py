"""Generate figures for the China provincial economic panel project."""

from __future__ import annotations

from pathlib import Path
import shutil

import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns


ROOT = Path(__file__).resolve().parents[1]
CLEAN = ROOT / "data_clean"
OUTPUT = ROOT / "output"


REGION_COLORS = {
    "东部": "#4C78A8",
    "中部": "#59A14F",
    "西部": "#F28E2B",
    "东北": "#B07AA1",
}


def setup_style() -> None:
    plt.rcParams["font.sans-serif"] = [
        "Microsoft YaHei",
        "SimHei",
        "SimSun",
        "Arial Unicode MS",
    ]
    plt.rcParams["axes.unicode_minus"] = False
    sns.set_theme(style="whitegrid", font="Microsoft YaHei")
    OUTPUT.mkdir(exist_ok=True)


def savefig(name: str) -> None:
    plt.tight_layout()
    plt.savefig(OUTPUT / name, dpi=220, bbox_inches="tight")
    plt.close()


def plot_2025_gdp_top(ind: pd.DataFrame) -> None:
    df = ind.sort_values("gdp_100m", ascending=False).head(15).copy()
    plt.figure(figsize=(10, 6))
    colors = df["region"].map(REGION_COLORS)
    sns.barplot(data=df, y="province", x="gdp_100m", palette=list(colors), hue="province", legend=False)
    plt.title("2025 年省级 GDP 前 15 位")
    plt.xlabel("GDP（亿元）")
    plt.ylabel("")
    for i, value in enumerate(df["gdp_100m"]):
        plt.text(value, i, f" {value:,.0f}", va="center", fontsize=9)
    savefig("fig01_2025_gdp_top15.png")


def plot_2025_region_share(ind: pd.DataFrame) -> None:
    df = ind.groupby("region", observed=True)["gdp_100m"].sum().reset_index()
    plt.figure(figsize=(7.5, 5.2))
    colors = [REGION_COLORS.get(region, "#999999") for region in df["region"]]
    plt.pie(
        df["gdp_100m"],
        labels=df["region"],
        autopct="%1.1f%%",
        startangle=100,
        colors=colors,
        wedgeprops={"linewidth": 1, "edgecolor": "white"},
    )
    plt.title("2025 年四大区域 GDP 占比")
    savefig("fig02_2025_region_gdp_share.png")


def plot_sector_structure(ind: pd.DataFrame) -> None:
    df = ind.sort_values("tertiary_share_pct", ascending=False).copy()
    x = range(len(df))
    plt.figure(figsize=(13, 6))
    plt.bar(x, df["primary_share_pct"], label="第一产业", color="#9AC17E")
    plt.bar(
        x,
        df["secondary_share_pct"],
        bottom=df["primary_share_pct"],
        label="第二产业",
        color="#6C8EBF",
    )
    bottom = df["primary_share_pct"] + df["secondary_share_pct"]
    plt.bar(x, df["tertiary_share_pct"], bottom=bottom, label="第三产业", color="#D7A86E")
    plt.xticks(x, df["province"], rotation=60, ha="right")
    plt.ylabel("占 GDP 比重（%）")
    plt.title("2025 年各省产业结构")
    plt.legend(ncol=3, loc="upper center", bbox_to_anchor=(0.5, -0.18))
    savefig("fig03_2025_sector_structure.png")


def plot_gdp_income_scatter(ind: pd.DataFrame) -> None:
    df = ind.dropna(subset=["per_capita_gdp_yuan", "disposable_income_yuan"]).copy()
    plt.figure(figsize=(9, 6))
    sns.scatterplot(
        data=df,
        x="per_capita_gdp_yuan",
        y="disposable_income_yuan",
        size="population_10k",
        hue="region",
        palette=REGION_COLORS,
        sizes=(60, 650),
        alpha=0.78,
        edgecolor="white",
        linewidth=0.8,
    )
    for row in df.itertuples(index=False):
        if row.province in {"北京", "上海", "浙江", "广东", "江苏", "西藏", "甘肃", "贵州"}:
            plt.text(row.per_capita_gdp_yuan, row.disposable_income_yuan, row.province, fontsize=8)
    plt.xlabel("人均 GDP（元/人，按 GDP 和常住人口计算）")
    plt.ylabel("全体居民人均可支配收入（元）")
    plt.title("2025 年人均 GDP 与居民收入关系")
    plt.legend(loc="best", frameon=True)
    savefig("fig04_2025_gdp_income_scatter.png")


def plot_gdp_trends(panel: pd.DataFrame) -> None:
    latest = panel[panel["year"] == panel["year"].max()].sort_values("gdp_100m", ascending=False)
    selected = latest.head(8)["province"].tolist()
    df = panel[panel["province"].isin(selected)]
    plt.figure(figsize=(10.5, 6))
    sns.lineplot(data=df, x="year", y="gdp_100m", hue="province", marker="o", linewidth=2)
    plt.title("2011-2024 年 GDP 规模前 8 省份趋势")
    plt.xlabel("年份")
    plt.ylabel("GDP（亿元）")
    plt.xticks(sorted(df["year"].unique()), rotation=45)
    plt.legend(ncol=2, frameon=True)
    savefig("fig05_2011_2024_gdp_trends_top8.png")


def plot_rank_change(panel: pd.DataFrame) -> None:
    years = [2011, 2015, 2020, 2024]
    rank = panel[panel["year"].isin(years)].copy()
    rank["rank"] = rank.groupby("year")["gdp_100m"].rank(ascending=False, method="first")
    top = rank[rank["year"] == 2024].sort_values("rank").head(12)["province"].tolist()
    df = rank[rank["province"].isin(top)]

    plt.figure(figsize=(9.5, 6))
    for province, g in df.groupby("province"):
        g = g.sort_values("year")
        plt.plot(g["year"], g["rank"], marker="o", linewidth=2)
        plt.text(g["year"].iloc[-1] + 0.05, g["rank"].iloc[-1], province, va="center", fontsize=8)
    plt.gca().invert_yaxis()
    plt.yticks(range(1, 13))
    plt.xticks(years)
    plt.xlabel("年份")
    plt.ylabel("GDP 排名")
    plt.title("主要省份 GDP 排名变化")
    savefig("fig06_gdp_rank_change.png")


def plot_growth_heatmap(panel: pd.DataFrame) -> None:
    latest = panel[panel["year"] == 2024].sort_values("gdp_100m", ascending=False)
    provinces = latest.head(20)["province"].tolist()
    df = panel[panel["province"].isin(provinces)].pivot(
        index="province", columns="year", values="gdp_growth_yoy_pct"
    )
    df = df.loc[provinces]
    plt.figure(figsize=(12, 7))
    sns.heatmap(df, cmap="RdYlBu_r", center=6, linewidths=0.4, linecolor="white", cbar_kws={"label": "同比增速（%）"})
    plt.title("2012-2024 年主要省份 GDP 名义增速热力图")
    plt.xlabel("年份")
    plt.ylabel("")
    savefig("fig07_gdp_growth_heatmap.png")


def plot_region_growth_comparison(panel: pd.DataFrame, ind: pd.DataFrame) -> None:
    region_map = ind.set_index("province")["region"].to_dict()
    df = panel.copy()
    df["region"] = df["province"].map(region_map)
    region_avg = (
        df.dropna(subset=["gdp_growth_yoy_pct", "region"])
        .groupby(["region", "year"], observed=True)["gdp_growth_yoy_pct"]
        .mean()
        .reset_index()
    )

    plt.figure(figsize=(10.5, 5.8))
    for region, group in region_avg.groupby("region", observed=True):
        group = group.sort_values("year")
        plt.plot(
            group["year"],
            group["gdp_growth_yoy_pct"],
            label=region,
            color=REGION_COLORS.get(region, "#666666"),
            linewidth=2,
            marker="o",
            markersize=4,
        )
    plt.axhline(0, color="#666666", linewidth=0.8, alpha=0.5)
    plt.title("2012-2024 年四大区域 GDP 平均名义增速对比")
    plt.xlabel("年份")
    plt.ylabel("GDP 名义增速（%）")
    plt.xticks(sorted(region_avg["year"].unique()), rotation=45)
    plt.legend(frameon=True, ncol=4)
    savefig("fig_coastal_inland.png")


def write_required_aliases() -> None:
    aliases = {
        "fig07_gdp_growth_heatmap.png": "fig_gdp_heatmap.png",
        "fig06_gdp_rank_change.png": "fig_growth_rank.png",
    }
    for source, target in aliases.items():
        source_path = OUTPUT / source
        if source_path.exists():
            shutil.copyfile(source_path, OUTPUT / target)


def main() -> None:
    setup_style()
    panel = pd.read_csv(CLEAN / "gdp_panel_long_2011_2024.csv", encoding="utf-8-sig")
    ind = pd.read_csv(CLEAN / "provincial_indicators_2025_clean.csv", encoding="utf-8-sig")

    plot_2025_gdp_top(ind)
    plot_2025_region_share(ind)
    plot_sector_structure(ind)
    plot_gdp_income_scatter(ind)
    plot_gdp_trends(panel)
    plot_rank_change(panel)
    plot_growth_heatmap(panel)
    plot_region_growth_comparison(panel, ind)
    write_required_aliases()
    print("Visualization completed.")


if __name__ == "__main__":
    main()
