"""Clean source data for the China provincial economic panel project.

Inputs:
    data_raw/nbs_gdp_long_2011_2025.csv
    data_raw/provincial_indicators_2025.csv

Outputs:
    data_clean/gdp_panel_long_2011_2024.csv
    data_clean/gdp_panel_wide_2011_2024.csv
    data_clean/provincial_indicators_2025_clean.csv
    data_clean/gdp_panel.csv
    data_clean/latest_year.csv
    data_clean/data_dictionary.csv
    output/data_quality_summary.md
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data_raw"
CLEAN = ROOT / "data_clean"
OUTPUT = ROOT / "output"

GDP_LONG = RAW / "nbs_gdp_long_2011_2025.csv"
INDICATORS_2025 = RAW / "provincial_indicators_2025.csv"


PROVINCE_SUFFIX = {
    "北京市": "北京",
    "天津市": "天津",
    "河北省": "河北",
    "山西省": "山西",
    "内蒙古自治区": "内蒙古",
    "辽宁省": "辽宁",
    "吉林省": "吉林",
    "黑龙江省": "黑龙江",
    "上海市": "上海",
    "江苏省": "江苏",
    "浙江省": "浙江",
    "安徽省": "安徽",
    "福建省": "福建",
    "江西省": "江西",
    "山东省": "山东",
    "河南省": "河南",
    "湖北省": "湖北",
    "湖南省": "湖南",
    "广东省": "广东",
    "广西壮族自治区": "广西",
    "海南省": "海南",
    "重庆市": "重庆",
    "四川省": "四川",
    "贵州省": "贵州",
    "云南省": "云南",
    "西藏自治区": "西藏",
    "陕西省": "陕西",
    "甘肃省": "甘肃",
    "青海省": "青海",
    "宁夏回族自治区": "宁夏",
    "新疆维吾尔自治区": "新疆",
}

FULL_NAME = {v: k for k, v in PROVINCE_SUFFIX.items()}

REGION_ORDER = ["东部", "中部", "西部", "东北"]


def ensure_dirs() -> None:
    CLEAN.mkdir(exist_ok=True)
    OUTPUT.mkdir(exist_ok=True)


def strip_text(value: object) -> object:
    if pd.isna(value):
        return value
    return str(value).replace("\t", "").strip()


def clean_gdp_panel() -> pd.DataFrame:
    df = pd.read_csv(GDP_LONG, encoding="utf-8-sig")
    df.columns = ["province_full", "year", "gdp_100m"]
    df["province_full"] = df["province_full"].map(strip_text)
    df["province"] = df["province_full"].map(PROVINCE_SUFFIX)
    df["year"] = pd.to_numeric(df["year"], errors="coerce").astype("Int64")
    df["gdp_100m"] = pd.to_numeric(df["gdp_100m"], errors="coerce")
    df = df.dropna(subset=["province", "year"])
    df = df[(df["year"] >= 2011) & (df["year"] <= 2024)].copy()
    df["year"] = df["year"].astype(int)

    df = df.sort_values(["province", "year"]).reset_index(drop=True)
    df["gdp_growth_yoy_pct"] = (
        df.groupby("province")["gdp_100m"].pct_change() * 100
    ).round(2)

    cols = ["province", "province_full", "year", "gdp_100m", "gdp_growth_yoy_pct"]
    panel = df[cols]

    wide = panel.pivot(index=["province", "province_full"], columns="year", values="gdp_100m")
    wide = wide.reset_index()
    wide.columns = [str(col) if isinstance(col, int) else col for col in wide.columns]

    panel.to_csv(CLEAN / "gdp_panel_long_2011_2024.csv", index=False, encoding="utf-8-sig")
    wide.to_csv(CLEAN / "gdp_panel_wide_2011_2024.csv", index=False, encoding="utf-8-sig")
    panel.to_csv(CLEAN / "gdp_panel.csv", index=False, encoding="utf-8-sig")
    return panel


def clean_2025_indicators() -> pd.DataFrame:
    df = pd.read_csv(INDICATORS_2025, encoding="utf-8-sig")
    df = df.rename(
        columns={
            "地区分类": "region",
            "省份": "province",
            "GDP(亿元)": "gdp_100m",
            "GDP增速(%)": "gdp_growth_pct",
            "第一产业(亿元)": "primary_industry_100m",
            "第二产业(亿元)": "secondary_industry_100m",
            "第三产业(亿元)": "tertiary_industry_100m",
            "常住人口(万人)": "population_10k",
            "城镇化率(%)": "urbanization_pct",
            "人口自然增长率(‰)": "natural_growth_per_mille",
            "全体居民可支配收入(元)": "disposable_income_yuan",
            "城镇可支配收入(元)": "urban_income_yuan",
            "农村可支配收入(元)": "rural_income_yuan",
            "社消零售总额(亿元)": "retail_sales_100m",
            "社消增速(%)": "retail_growth_pct",
            "固投增速(%)": "fixed_asset_investment_growth_pct",
            "一般公共预算收入(亿元)": "public_budget_revenue_100m",
            "财政收入增速(%)": "fiscal_revenue_growth_pct",
        }
    )
    df["province"] = df["province"].map(strip_text)
    df["province_full"] = df["province"].map(FULL_NAME)
    df["year"] = 2025

    numeric_cols = [c for c in df.columns if c not in {"region", "province", "province_full"}]
    for col in numeric_cols:
        df[col] = pd.to_numeric(df[col], errors="coerce")

    df["per_capita_gdp_yuan"] = (df["gdp_100m"] / df["population_10k"] * 10000).round(0)
    df["primary_share_pct"] = (df["primary_industry_100m"] / df["gdp_100m"] * 100).round(2)
    df["secondary_share_pct"] = (df["secondary_industry_100m"] / df["gdp_100m"] * 100).round(2)
    df["tertiary_share_pct"] = (df["tertiary_industry_100m"] / df["gdp_100m"] * 100).round(2)

    region_cat = pd.CategoricalDtype(REGION_ORDER, ordered=True)
    df["region"] = df["region"].astype(region_cat)
    df = df.sort_values(["region", "gdp_100m"], ascending=[True, False]).reset_index(drop=True)

    output_cols = [
        "year",
        "region",
        "province",
        "province_full",
        "gdp_100m",
        "gdp_growth_pct",
        "per_capita_gdp_yuan",
        "primary_industry_100m",
        "secondary_industry_100m",
        "tertiary_industry_100m",
        "primary_share_pct",
        "secondary_share_pct",
        "tertiary_share_pct",
        "population_10k",
        "urbanization_pct",
        "natural_growth_per_mille",
        "disposable_income_yuan",
        "urban_income_yuan",
        "rural_income_yuan",
        "retail_sales_100m",
        "retail_growth_pct",
        "fixed_asset_investment_growth_pct",
        "public_budget_revenue_100m",
        "fiscal_revenue_growth_pct",
    ]
    clean = df[output_cols]
    clean.to_csv(CLEAN / "provincial_indicators_2025_clean.csv", index=False, encoding="utf-8-sig")
    clean.to_csv(CLEAN / "latest_year.csv", index=False, encoding="utf-8-sig")
    return clean


def write_dictionary() -> None:
    rows = [
        ("province", "省份简称", "文本"),
        ("province_full", "省份全称", "文本"),
        ("year", "年份", "年"),
        ("region", "区域分类", "东部/中部/西部/东北"),
        ("gdp_100m", "地区生产总值", "亿元"),
        ("gdp_growth_yoy_pct", "GDP 同比增速，按 GDP 面板计算", "%"),
        ("gdp_growth_pct", "GDP 实际增速", "%"),
        ("per_capita_gdp_yuan", "按 GDP 和常住人口计算的人均 GDP", "元/人"),
        ("primary_industry_100m", "第一产业增加值", "亿元"),
        ("secondary_industry_100m", "第二产业增加值", "亿元"),
        ("tertiary_industry_100m", "第三产业增加值", "亿元"),
        ("primary_share_pct", "第一产业占 GDP 比重", "%"),
        ("secondary_share_pct", "第二产业占 GDP 比重", "%"),
        ("tertiary_share_pct", "第三产业占 GDP 比重", "%"),
        ("population_10k", "年末常住人口", "万人"),
        ("urbanization_pct", "常住人口城镇化率", "%"),
        ("natural_growth_per_mille", "人口自然增长率", "‰"),
        ("disposable_income_yuan", "全体居民人均可支配收入", "元"),
        ("urban_income_yuan", "城镇居民人均可支配收入", "元"),
        ("rural_income_yuan", "农村居民人均可支配收入", "元"),
        ("retail_sales_100m", "社会消费品零售总额", "亿元"),
        ("retail_growth_pct", "社会消费品零售总额增速", "%"),
        ("fixed_asset_investment_growth_pct", "固定资产投资增速", "%"),
        ("public_budget_revenue_100m", "一般公共预算收入", "亿元"),
        ("fiscal_revenue_growth_pct", "财政收入增速", "%"),
    ]
    pd.DataFrame(rows, columns=["variable", "description", "unit"]).to_csv(
        CLEAN / "data_dictionary.csv", index=False, encoding="utf-8-sig"
    )


def write_quality_summary(panel: pd.DataFrame, ind2025: pd.DataFrame) -> None:
    panel_missing = int(panel["gdp_100m"].isna().sum())
    ind_missing = ind2025.isna().sum()
    missing_lines = [
        f"- {col}: {int(count)}"
        for col, count in ind_missing.items()
        if int(count) > 0
    ]
    if not missing_lines:
        missing_lines = ["- 2025 年横截面指标未发现缺失值。"]

    region_summary = (
        ind2025.groupby("region", observed=True)
        .agg(provinces=("province", "count"), gdp_100m=("gdp_100m", "sum"))
        .reset_index()
    )
    region_rows = "\n".join(
        f"| {row.region} | {int(row.provinces)} | {row.gdp_100m:.2f} |"
        for row in region_summary.itertuples(index=False)
    )

    text = f"""# 数据质量检查摘要

## 面板数据

- 数据文件：`data_clean/gdp_panel_long_2011_2024.csv`
- 年份范围：{panel['year'].min()}-{panel['year'].max()}
- 省份数量：{panel['province'].nunique()}
- 观测值数量：{len(panel)}
- GDP 缺失值数量：{panel_missing}

## 2025 年横截面数据

- 数据文件：`data_clean/provincial_indicators_2025_clean.csv`
- 省份数量：{ind2025['province'].nunique()}
- 指标列数量：{len(ind2025.columns)}
- 主要缺失值：
{chr(10).join(missing_lines)}

## 区域 GDP 汇总

| 区域 | 省份数 | GDP 合计(亿元) |
|---|---:|---:|
{region_rows}
"""
    (OUTPUT / "data_quality_summary.md").write_text(text, encoding="utf-8")


def main() -> None:
    ensure_dirs()
    panel = clean_gdp_panel()
    ind2025 = clean_2025_indicators()
    write_dictionary()
    write_quality_summary(panel, ind2025)
    print("Data cleaning completed.")
    print(f"Panel rows: {len(panel)}, provinces: {panel['province'].nunique()}")
    print(f"2025 rows: {len(ind2025)}, provinces: {ind2025['province'].nunique()}")


if __name__ == "__main__":
    main()
