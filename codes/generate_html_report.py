"""Generate an ECharts HTML dashboard from the cleaned provincial economy data."""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
CLEAN = ROOT / "data_clean"
OUTPUT = ROOT / "output"
HTML_PATH = OUTPUT / "china_provincial_economy_dashboard.html"
MAP_ALIAS_PATH = OUTPUT / "fig_gdp_map.html"


def records_to_json(records) -> str:
    return json.dumps(records, ensure_ascii=False, allow_nan=False, separators=(",", ":"))


def main() -> None:
    OUTPUT.mkdir(exist_ok=True)
    panel = pd.read_csv(CLEAN / "gdp_panel_long_2011_2024.csv", encoding="utf-8-sig")
    ind = pd.read_csv(CLEAN / "provincial_indicators_2025_clean.csv", encoding="utf-8-sig")

    panel["year"] = panel["year"].astype(int)
    years = sorted(panel["year"].unique().tolist())
    provinces = ind["province"].tolist()

    gdp_by_year = {
        str(year): panel[panel["year"] == year].set_index("province")["gdp_100m"].round(2).to_dict()
        for year in years
    }
    gdp_by_year["2025"] = ind.set_index("province")["gdp_100m"].round(2).to_dict()

    top10 = (
        panel[panel["year"] == 2024]
        .sort_values("gdp_100m", ascending=False)
        .head(10)["province"]
        .tolist()
    )
    central = ["山西", "安徽", "江西", "河南", "湖北", "湖南"]
    west = ["四川", "重庆", "陕西", "云南", "广西", "贵州", "新疆", "内蒙古"]
    trend_groups = {
        "top10": top10,
        "central": central,
        "west": west,
    }
    trend_series = {}
    for group_name, group_provinces in trend_groups.items():
        trend_series[group_name] = {
            p: panel[panel["province"] == p].sort_values("year")["gdp_100m"].round(2).tolist()
            for p in group_provinces
        }

    table_records = []
    for row in ind.to_dict(orient="records"):
        def val(key):
            item = row.get(key)
            return None if pd.isna(item) else item

        table_records.append(
            {
                "province": row["province"],
                "region": row["region"],
                "gdp": val("gdp_100m"),
                "growth": val("gdp_growth_pct"),
                "perCapita": None if pd.isna(row["per_capita_gdp_yuan"]) else round(row["per_capita_gdp_yuan"] / 10000, 2),
                "income": val("disposable_income_yuan"),
                "retail": val("retail_sales_100m"),
                "retailGrowth": val("retail_growth_pct"),
                "faiGrowth": val("fixed_asset_investment_growth_pct"),
                "tertiary": val("tertiary_share_pct"),
                "secondary": val("secondary_share_pct"),
                "primary": val("primary_share_pct"),
                "population": val("population_10k"),
            }
        )

    region_summary = (
        ind.groupby("region", observed=True)
        .agg(
            gdp=("gdp_100m", "sum"),
            provinces=("province", "count"),
            retail=("retail_sales_100m", "sum"),
            avg_growth=("gdp_growth_pct", "mean"),
            primary=("primary_share_pct", "mean"),
            secondary=("secondary_share_pct", "mean"),
            tertiary=("tertiary_share_pct", "mean"),
        )
        .reset_index()
    )
    region_records = [
        {
            "region": row["region"],
            "gdp": round(row["gdp"], 2),
            "provinces": int(row["provinces"]),
            "retail": round(row["retail"], 2),
            "avgGrowth": round(row["avg_growth"], 2),
            "primary": round(row["primary"], 2),
            "secondary": round(row["secondary"], 2),
            "tertiary": round(row["tertiary"], 2),
        }
        for row in region_summary.to_dict(orient="records")
    ]

    top_gdp = ind.sort_values("gdp_100m", ascending=False).iloc[0]
    top_per_capita = ind.sort_values("per_capita_gdp_yuan", ascending=False).iloc[0]
    top_growth = ind.sort_values("gdp_growth_pct", ascending=False).iloc[0]
    total_gdp = ind["gdp_100m"].sum()
    east_share = region_summary.loc[region_summary["region"] == "东部", "gdp"].iloc[0] / total_gdp * 100
    corr = ind[["per_capita_gdp_yuan", "disposable_income_yuan"]].corr().iloc[0, 1]

    html = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>中国省级经济面板数据整理与可视化</title>
<script src="https://cdn.jsdelivr.net/npm/echarts@5.4.3/dist/echarts.min.js"></script>
<style>
  :root {{
    --primary:#27496d;
    --secondary:#4f7fa6;
    --accent:#6f9f8f;
    --warm:#c78b54;
    --bg:#f5f7fa;
    --card:#ffffff;
    --text:#263445;
    --muted:#6b7785;
    --border:#dfe6ee;
    --blue-1:#dfeaf3;
    --blue-2:#9fbcd1;
    --blue-3:#5f8fb6;
  }}
  * {{ box-sizing:border-box; }}
  body {{
    margin:0;
    font-family:'Microsoft YaHei','PingFang SC',Arial,sans-serif;
    color:var(--text);
    background:var(--bg);
    line-height:1.7;
  }}
  .header {{
    background:linear-gradient(135deg,#27496d 0%,#1f3c58 58%,#315d69 100%);
    color:white;
    padding:38px 60px 36px;
  }}
  .header-meta {{
    display:flex;
    flex-wrap:wrap;
    gap:18px;
    margin-bottom:14px;
    font-size:13px;
    opacity:.82;
  }}
  .header h1 {{ margin:0 0 10px; font-size:31px; letter-spacing:.5px; }}
  .header p {{ max-width:820px; margin:0; font-size:15px; opacity:.9; }}
  .team-card {{
    max-width:980px;
    margin:16px 0 12px;
    padding:13px 16px;
    border:1px solid rgba(255,255,255,.24);
    background:rgba(255,255,255,.10);
    border-radius:8px;
    font-size:14px;
    line-height:1.9;
  }}
  .badge {{
    display:inline-block;
    margin-top:15px;
    padding:4px 12px;
    border-radius:20px;
    border:1px solid rgba(255,255,255,.32);
    background:rgba(255,255,255,.12);
    font-size:12px;
  }}
  .nav {{
    position:sticky;
    top:0;
    z-index:20;
    display:flex;
    flex-wrap:wrap;
    gap:0;
    padding:0 60px;
    background:var(--card);
    border-bottom:1px solid var(--border);
    box-shadow:0 2px 10px rgba(20,39,57,.07);
  }}
  .nav a {{
    display:block;
    padding:15px 18px 13px;
    color:var(--muted);
    text-decoration:none;
    font-size:14px;
    border-bottom:3px solid transparent;
  }}
  .nav a:hover,.nav a.active {{ color:var(--primary); border-bottom-color:var(--primary); }}
  .container {{ max-width:1400px; margin:0 auto; padding:38px 60px; }}
  .kpi-grid {{
    display:grid;
    grid-template-columns:repeat(auto-fit,minmax(195px,1fr));
    gap:18px;
    margin-bottom:42px;
  }}
  .kpi-card,.chart-card {{
    background:var(--card);
    border:1px solid var(--border);
    border-radius:10px;
    box-shadow:0 2px 10px rgba(29,48,66,.045);
  }}
  .kpi-card {{ padding:22px; }}
  .kpi-label {{ color:var(--muted); font-size:12px; letter-spacing:.5px; margin-bottom:7px; }}
  .kpi-value {{ color:var(--primary); font-size:28px; font-weight:700; }}
  .kpi-sub {{ color:var(--muted); font-size:12px; margin-top:3px; }}
  .kpi-trend {{ margin-top:8px; color:#3f8f67; font-size:12px; }}
  .section {{ margin-bottom:48px; }}
  .section-header {{ display:flex; gap:12px; align-items:center; margin-bottom:22px; }}
  .section-num {{
    width:32px;height:32px;border-radius:50%;
    background:var(--primary); color:white;
    display:flex;align-items:center;justify-content:center;
    font-weight:700;font-size:14px;flex:0 0 auto;
  }}
  .section-title {{ color:var(--primary); font-size:20px; font-weight:700; }}
  .section-desc {{ color:var(--muted); font-size:13px; margin-top:2px; }}
  .chart-card {{ padding:26px; margin-bottom:22px; }}
  .chart-title {{ font-size:16px; font-weight:700; margin-bottom:5px; }}
  .chart-subtitle,.source-note {{ color:var(--muted); font-size:13px; }}
  .chart-subtitle {{ margin-bottom:18px; }}
  .chart-box {{ width:100%; }}
  .controls {{ display:flex; gap:10px; flex-wrap:wrap; align-items:center; margin-bottom:14px; }}
  .ctrl-label {{ color:var(--muted); font-size:13px; }}
  .ctrl-btn,select.ctrl-select {{
    border:1px solid var(--border);
    background:white;
    color:var(--text);
    border-radius:18px;
    padding:6px 14px;
    font-size:13px;
    cursor:pointer;
  }}
  select.ctrl-select {{ border-radius:6px; }}
  .ctrl-btn:hover,.ctrl-btn.active {{ color:white; background:var(--primary); border-color:var(--primary); }}
  .grid-2 {{ display:grid; grid-template-columns:1fr 1fr; gap:22px; }}
  .insight {{
    background:linear-gradient(135deg,#f0f6fb,#e9f2f8);
    border-left:4px solid var(--secondary);
    padding:15px 18px;
    margin:16px 0 0;
    border-radius:0 8px 8px 0;
    font-size:14px;
  }}
  .insight strong {{ color:var(--primary); }}
  .data-table {{ width:100%; border-collapse:collapse; font-size:13px; }}
  .data-table th {{
    background:var(--primary); color:white; text-align:left;
    padding:10px 12px; white-space:nowrap;
  }}
  .data-table td {{ padding:9px 12px; border-bottom:1px solid var(--border); white-space:nowrap; }}
  .data-table tr:nth-child(even) td {{ background:#f8fbff; }}
  .data-table tr:hover td {{ background:#eef6ff; }}
  .rank-badge {{
    display:inline-block; min-width:24px; height:24px; border-radius:50%;
    line-height:24px; text-align:center; color:white; font-weight:700; font-size:12px;
  }}
  .rank-1 {{ background:#c79a2b; }} .rank-2 {{ background:#8e99a3; }}
  .rank-3 {{ background:#9c6a45; }} .rank-other {{ background:var(--secondary); }}
  .footer {{ color:var(--muted); font-size:13px; text-align:center; padding:28px; border-top:1px solid var(--border); background:white; }}
  @media (max-width:900px) {{
    .header,.nav,.container {{ padding-left:22px; padding-right:22px; }}
    .grid-2 {{ grid-template-columns:1fr; }}
    .header h1 {{ font-size:24px; }}
  }}
</style>
</head>
<body>
<div class="header">
  <div class="header-meta">
    <span>项目编号：T-B3</span>
    <span>小组：G01</span>
    <span>作业编号：ex_Team01</span>
    <span>数据区间：2011-2025</span>
    <span>版本：v1</span>
  </div>
  <h1>中国省级经济面板数据整理与可视化</h1>
  <div class="team-card">
    <div><strong>作业类型：</strong>小组作业</div>
    <div><strong>小组成员：</strong>龙昊文（25210204）、潘福璋（25210218）、沈婷婷（25210230）、张璇（25210303）、许博东（25210269）、张梦洁（25210299）、吴小飞（25210261）、高一婷（25210134）</div>
    <div><strong>课程：</strong>数据分析与经济决策</div>
    <div><strong>仓库地址：</strong><a href="https://github.com/xubodong/ds2026-G1-China_Provincial_Economy" target="_blank" style="color:#fff">https://github.com/xubodong/ds2026-G1-China_Provincial_Economy</a></div>
    <div><strong>GitHub Pages：</strong><a href="https://xubodong.github.io/ds2026-G1-China_Provincial_Economy/china_provincial_economy_dashboard.html" target="_blank" style="color:#fff">https://xubodong.github.io/ds2026-G1-China_Provincial_Economy/china_provincial_economy_dashboard.html</a></div>
  </div>
  <p>基于国家统计局国家数据平台数据，整理 31 个省级行政区的 GDP、产业结构、消费、收入与人口指标，展示区域经济分布、增长趋势和结构差异。</p>
  <span class="badge">数据来源：国家统计局国家数据平台： https://data.stats.gov.cn</span>
</div>

<nav class="nav">
  <a href="#overview" class="active">总览</a>
  <a href="#gdp-map">GDP分布</a>
  <a href="#trend">趋势分析</a>
  <a href="#industry">产业结构</a>
  <a href="#bubble">综合比较</a>
  <a href="#dual">消费与增长</a>
  <a href="#table">数据表格</a>
  <a href="#notes">说明</a>
</nav>

<div class="container">
  <div id="overview" class="kpi-grid">
    <div class="kpi-card">
      <div class="kpi-label">2025年31省GDP合计</div>
      <div class="kpi-value">{total_gdp/10000:.1f}<span style="font-size:16px">万亿</span></div>
      <div class="kpi-sub">单位：亿元，按省级数据加总</div>
      <div class="kpi-trend">东部占比约 {east_share:.1f}%</div>
    </div>
    <div class="kpi-card">
      <div class="kpi-label">覆盖省份数量</div>
      <div class="kpi-value">31</div>
      <div class="kpi-sub">不含港澳台</div>
      <div class="kpi-trend">面板与横截面均覆盖完整</div>
    </div>
    <div class="kpi-card">
      <div class="kpi-label">GDP第一大省</div>
      <div class="kpi-value">{top_gdp['province']}</div>
      <div class="kpi-sub">{top_gdp['gdp_100m']/10000:.2f} 万亿元</div>
      <div class="kpi-trend">2025 年省级经济总量第一</div>
    </div>
    <div class="kpi-card">
      <div class="kpi-label">人均GDP最高</div>
      <div class="kpi-value">{top_per_capita['province']}</div>
      <div class="kpi-sub">{top_per_capita['per_capita_gdp_yuan']/10000:.2f} 万元/人</div>
      <div class="kpi-trend">按 GDP 与常住人口计算</div>
    </div>
    <div class="kpi-card">
      <div class="kpi-label">GDP增速最高</div>
      <div class="kpi-value">{top_growth['province']}</div>
      <div class="kpi-sub">{top_growth['gdp_growth_pct']:.1f}%</div>
      <div class="kpi-trend">GDP 实际增速</div>
    </div>
    <div class="kpi-card">
      <div class="kpi-label">收入相关性</div>
      <div class="kpi-value">{corr:.2f}</div>
      <div class="kpi-sub">人均GDP与居民收入相关系数</div>
      <div class="kpi-trend">经济发展与收入水平高度同步</div>
    </div>
  </div>

  <div id="gdp-map" class="section">
    <div class="section-header"><div class="section-num">1</div><div><div class="section-title">各省 GDP 空间分布</div><div class="section-desc">可切换年份观察省级经济总量的空间差异；地图加载失败时自动显示排名柱状图</div></div></div>
    <div class="chart-card">
      <div class="chart-title">省级 GDP 分布（亿元）</div>
      <div class="chart-subtitle">颜色越深表示 GDP 规模越大；支持 2011、2015、2020、2024、2025 年切换</div>
      <div class="controls">
        <span class="ctrl-label">选择年份：</span>
        <button class="ctrl-btn" onclick="updateMap(2011)">2011</button>
        <button class="ctrl-btn" onclick="updateMap(2015)">2015</button>
        <button class="ctrl-btn" onclick="updateMap(2020)">2020</button>
        <button class="ctrl-btn" onclick="updateMap(2024)">2024</button>
        <button class="ctrl-btn active" onclick="updateMap(2025)">2025</button>
      </div>
      <div id="map-chart" class="chart-box" style="height:520px"></div>
      <div class="insight"><strong>经济集聚：</strong>2025 年广东、江苏、山东、浙江继续处于第一梯队，东部地区省份在 GDP 排名前列中占据多数。</div>
      <div class="source-note">数据来源：国家统计局国家数据平台： https://data.stats.gov.cn</div>
    </div>
  </div>

  <div id="trend" class="section">
    <div class="section-header"><div class="section-num">2</div><div><div class="section-title">主要省份 GDP 增长趋势</div><div class="section-desc">追踪 2011-2024 年 GDP 面板，展示经济梯队演变</div></div></div>
    <div class="chart-card">
      <div class="chart-title">GDP 趋势折线图（2011-2024）</div>
      <div class="chart-subtitle">单位：亿元；可切换全国前十、中部六省和西部代表省份</div>
      <div class="controls">
        <span class="ctrl-label">显示组别：</span>
        <button class="ctrl-btn active" onclick="showTrendGroup('top10')">TOP 10</button>
        <button class="ctrl-btn" onclick="showTrendGroup('central')">中部六省</button>
        <button class="ctrl-btn" onclick="showTrendGroup('west')">西部代表</button>
      </div>
      <div id="trend-chart" class="chart-box" style="height:460px"></div>
      <div class="insight"><strong>梯队变化：</strong>2011-2024 年前四位整体稳定，四川、湖北、福建等省份位次上升，第二梯队竞争增强。</div>
    </div>
  </div>

  <div id="industry" class="section">
    <div class="section-header"><div class="section-num">3</div><div><div class="section-title">产业结构分析</div><div class="section-desc">利用 2025 年三次产业增加值计算产业占比，比较区域与省份结构</div></div></div>
    <div class="grid-2">
      <div class="chart-card">
        <div class="chart-title">四大区域平均产业结构（2025）</div>
        <div class="chart-subtitle">区域内各省产业占比的算术平均</div>
        <div id="region-industry-chart" class="chart-box" style="height:360px"></div>
      </div>
      <div class="chart-card">
        <div class="chart-title">省份产业结构对比（2025）</div>
        <div class="chart-subtitle">默认展示第三产业占比较高的 15 个省份</div>
        <div id="province-industry-chart" class="chart-box" style="height:360px"></div>
      </div>
    </div>
    <div class="insight"><strong>服务化差异：</strong>北京、上海第三产业占比明显高于其他省份，制造业强省仍保持较高第二产业占比。</div>
  </div>

  <div id="bubble" class="section">
    <div class="section-header"><div class="section-num">4</div><div><div class="section-title">经济规模与人均水平综合比较</div><div class="section-desc">横轴为 GDP 总量，纵轴为人均 GDP，气泡大小代表社消总额</div></div></div>
    <div class="chart-card">
      <div class="chart-title">2025 年各省综合比较气泡图</div>
      <div class="chart-subtitle">颜色代表区域板块；社消总额缺失的省份以较小气泡显示</div>
      <div id="bubble-chart" class="chart-box" style="height:500px"></div>
      <div class="insight"><strong>规模与质量：</strong>广东、江苏 GDP 总量领先；北京、上海在人均 GDP 和居民收入上更突出。</div>
    </div>
  </div>

  <div id="dual" class="section">
    <div class="section-header"><div class="section-num">5</div><div><div class="section-title">消费规模与 GDP 增速双轴对比</div><div class="section-desc">比较社会消费品零售总额和 GDP 实际增速，观察内需与增长表现</div></div></div>
    <div class="chart-card">
      <div class="chart-title">2025 年社消总额与 GDP 增速</div>
      <div class="chart-subtitle">柱状图为社消零售总额（亿元，左轴），折线为 GDP 增速（%，右轴）</div>
      <div id="dual-chart" class="chart-box" style="height:460px"></div>
      <div class="insight"><strong>消费分化：</strong>广东、江苏、山东、浙江消费规模处于高位，但 GDP 增速并不完全由消费规模决定。</div>
    </div>
  </div>

  <div id="table" class="section">
    <div class="section-header"><div class="section-num">6</div><div><div class="section-title">2025 年省级核心指标表</div><div class="section-desc">可按 GDP、人均 GDP、增速、收入、社消总额排序，并按区域筛选</div></div></div>
    <div class="chart-card">
      <div class="controls">
        <span class="ctrl-label">排序：</span>
        <button class="ctrl-btn active" onclick="sortTable('gdp')">按GDP</button>
        <button class="ctrl-btn" onclick="sortTable('perCapita')">按人均GDP</button>
        <button class="ctrl-btn" onclick="sortTable('growth')">按增速</button>
        <button class="ctrl-btn" onclick="sortTable('income')">按收入</button>
        <button class="ctrl-btn" onclick="sortTable('retail')">按社消</button>
        <span class="ctrl-label" style="margin-left:18px">地区：</span>
        <button class="ctrl-btn active" onclick="filterRegion('all')">全部</button>
        <button class="ctrl-btn" onclick="filterRegion('东部')">东部</button>
        <button class="ctrl-btn" onclick="filterRegion('中部')">中部</button>
        <button class="ctrl-btn" onclick="filterRegion('西部')">西部</button>
        <button class="ctrl-btn" onclick="filterRegion('东北')">东北</button>
      </div>
      <div style="overflow-x:auto;margin-top:12px">
        <table class="data-table">
          <thead><tr><th>排名</th><th>省份</th><th>区域</th><th>GDP（亿元）</th><th>人均GDP（万元）</th><th>GDP增速</th><th>居民收入（元）</th><th>第三产业占比</th><th>社消总额（亿元）</th></tr></thead>
          <tbody id="table-body"></tbody>
        </table>
      </div>
      <div class="source-note">注：2025 年横截面指标为初步统计口径；未披露字段保留为空值。</div>
    </div>
  </div>

  <div id="notes" class="section">
    <div class="section-header"><div class="section-num">7</div><div><div class="section-title">数据说明与方法论</div><div class="section-desc">数据来源、清洗规则、局限性和政策含义</div></div></div>
    <div class="grid-2">
      <div class="chart-card"><div class="chart-title">作业信息</div><ul style="padding-left:20px;font-size:14px;line-height:2"><li>作业类型：小组作业</li><li>小组：第一组（G01）</li><li>项目编号：T-B3</li><li>选题：中国省级经济面板数据整理与可视化</li><li>作业编号：ex_Team01</li><li>版本号：v1</li><li>小组成员：龙昊文（25210204）、潘福璋（25210218）、沈婷婷（25210230）、张璇（25210303）、许博东（25210269）、张梦洁（25210299）、吴小飞（25210261）、高一婷（25210134）</li><li>仓库地址：<a href="https://github.com/xubodong/ds2026-G1-China_Provincial_Economy" target="_blank" style="color:var(--secondary)">https://github.com/xubodong/ds2026-G1-China_Provincial_Economy</a></li><li>GitHub Pages：<a href="https://xubodong.github.io/ds2026-G1-China_Provincial_Economy/china_provincial_economy_dashboard.html" target="_blank" style="color:var(--secondary)">https://xubodong.github.io/ds2026-G1-China_Provincial_Economy/china_provincial_economy_dashboard.html</a></li></ul></div>
      <div class="chart-card"><div class="chart-title">数据来源</div><ul style="padding-left:20px;font-size:14px;line-height:2"><li>国家统计局国家数据平台：<a href="https://data.stats.gov.cn" target="_blank" style="color:var(--secondary)">https://data.stats.gov.cn</a></li></ul></div>
      <div class="chart-card"><div class="chart-title">清洗规则</div><ul style="padding-left:20px;font-size:14px;line-height:2"><li>省份名称统一为简称，并保留全称字段</li><li>金额类指标统一为亿元</li><li>人口为万人，收入为元，比例为百分比</li><li>未披露指标保留为空值，不做插值</li></ul></div>
      <div class="chart-card"><div class="chart-title">局限性</div><ul style="padding-left:20px;font-size:14px;line-height:2"><li>GDP 面板与 2025 横截面来自不同整理口径</li><li>2025 年数据为初步统计数</li><li>部分省份社消、城镇化率、人口自然增长率存在缺失</li></ul></div>
      <div class="chart-card"><div class="chart-title">政策含义</div><ul style="padding-left:20px;font-size:14px;line-height:2"><li>东部地区经济集聚仍然显著</li><li>中西部部分省份具备追赶型增长特征</li><li>产业升级与居民收入提升存在较强关联</li><li>消费规模和增长速度需要结合区域产业结构判断</li></ul></div>
    </div>
  </div>
</div>

<div class="footer">中国省级经济面板数据整理与可视化 · G01 · T-B3 · ex_Team01 · 小组成员：龙昊文（25210204）、潘福璋（25210218）、沈婷婷（25210230）、张璇（25210303）、许博东（25210269）、张梦洁（25210299）、吴小飞（25210261）、高一婷（25210134） · 数据来源：国家统计局国家数据平台： https://data.stats.gov.cn</div>

<script>
const YEARS = {records_to_json(years)};
const GDP_DATA = {records_to_json(gdp_by_year)};
const TREND_YEARS = {records_to_json(years)};
const TREND_GROUPS = {records_to_json(trend_groups)};
const TREND_SERIES = {records_to_json(trend_series)};
const TABLE_DATA = {records_to_json(table_records)};
const REGION_SUMMARY = {records_to_json(region_records)};
const REGION_COLORS = {{'东部':'#4f7fa6','中部':'#6f9f8f','西部':'#c78b54','东北':'#8e7aa8'}};
const MAP_NAMES = {{
  '北京':'北京市','天津':'天津市','河北':'河北省','山西':'山西省','内蒙古':'内蒙古自治区',
  '辽宁':'辽宁省','吉林':'吉林省','黑龙江':'黑龙江省','上海':'上海市','江苏':'江苏省',
  '浙江':'浙江省','安徽':'安徽省','福建':'福建省','江西':'江西省','山东':'山东省',
  '河南':'河南省','湖北':'湖北省','湖南':'湖南省','广东':'广东省','广西':'广西壮族自治区',
  '海南':'海南省','重庆':'重庆市','四川':'四川省','贵州':'贵州省','云南':'云南省',
  '西藏':'西藏自治区','陕西':'陕西省','甘肃':'甘肃省','青海':'青海省','宁夏':'宁夏回族自治区',
  '新疆':'新疆维吾尔自治区'
}};
let mapLoaded = false;
let mapChart, trendChart, regionIndustryChart, provinceIndustryChart, bubbleChart, dualChart;

function fmt(v, digits=0) {{
  if (v === null || v === undefined || Number.isNaN(v)) return '—';
  return Number(v).toLocaleString('zh-CN', {{maximumFractionDigits:digits, minimumFractionDigits:digits}});
}}
function setActive(selector, predicate) {{
  document.querySelectorAll(selector).forEach(btn => btn.classList.toggle('active', predicate(btn)));
}}

async function loadChinaMap() {{
  try {{
    const res = await fetch('https://geo.datav.aliyun.com/areas_v3/bound/100000_full.json');
    const geo = await res.json();
    echarts.registerMap('china', geo);
    mapLoaded = true;
  }} catch(e) {{
    mapLoaded = false;
  }}
}}

function initMap() {{ mapChart = echarts.init(document.getElementById('map-chart')); updateMap(2025); }}
function updateMap(year) {{
  setActive('#gdp-map .ctrl-btn', b => b.textContent.trim() == String(year));
  const data = GDP_DATA[String(year)];
  const rows = Object.entries(data).map(([name,value]) => ({{name, value}})).sort((a,b)=>b.value-a.value);
  const maxVal = Math.max(...rows.map(d=>d.value));
  if (mapLoaded) {{
    mapChart.setOption({{
      tooltip: {{ trigger:'item', formatter:p => p.name ? `<b>${{p.name}}</b><br>GDP：${{fmt(p.value)}} 亿元` : '' }},
      visualMap: {{ min:0, max:maxVal, left:10, bottom:24, text:['高','低'], inRange:{{color:['#dfeaf3','#9fbcd1','#5f8fb6','#27496d']}}, textStyle:{{color:'#6b7785'}} }},
      series: [{{ type:'map', map:'china', roam:true, name:'GDP', label:{{show:false}}, emphasis:{{itemStyle:{{areaColor:'#c78b54'}}}}, data: rows.map(d=>({{name:MAP_NAMES[d.name] || d.name, value:d.value, shortName:d.name}})) }}]
    }}, true);
  }} else {{
    const top = rows.slice(0, 18).reverse();
    mapChart.setOption({{
      tooltip: {{ trigger:'axis', axisPointer:{{type:'shadow'}} }},
      grid: {{left:75,right:35,top:25,bottom:35}},
      xAxis: {{type:'value', axisLabel:{{formatter:v=>(v/10000).toFixed(0)+'万'}}}},
      yAxis: {{type:'category', data: top.map(d=>d.name)}},
      series: [{{type:'bar', data: top.map(d=>d.value), itemStyle:{{color:'#4f7fa6'}}, label:{{show:true,position:'right',formatter:p=>fmt(p.value)}}}}]
    }}, true);
  }}
}}

function initTrend() {{ trendChart = echarts.init(document.getElementById('trend-chart')); showTrendGroup('top10'); }}
function showTrendGroup(group) {{
  setActive('#trend .ctrl-btn', b => (b.getAttribute('onclick') || '').includes(`'${{group}}'`));
  const colors = ['#27496d','#4f7fa6','#6f9f8f','#c78b54','#8e7aa8','#5b9279','#a87157','#7e9eb8','#9aa66f','#607d8b'];
  const series = TREND_GROUPS[group].map((p,i)=>({{name:p,type:'line',smooth:true,symbolSize:5,lineStyle:{{width:2}},itemStyle:{{color:colors[i%colors.length]}},data:TREND_SERIES[group][p]}}));
  trendChart.setOption({{
    tooltip:{{trigger:'axis'}}, legend:{{top:0,type:'scroll'}}, grid:{{left:78,right:35,top:55,bottom:55}},
    xAxis:{{type:'category',data:TREND_YEARS}}, yAxis:{{type:'value',name:'亿元',axisLabel:{{formatter:v=>(v/10000).toFixed(0)+'万'}}}},
    series
  }}, true);
}}

function initIndustry() {{
  regionIndustryChart = echarts.init(document.getElementById('region-industry-chart'));
  provinceIndustryChart = echarts.init(document.getElementById('province-industry-chart'));
  const regions = REGION_SUMMARY.map(d=>d.region);
  regionIndustryChart.setOption({{
    tooltip:{{trigger:'axis',axisPointer:{{type:'shadow'}}}}, legend:{{top:0}}, grid:{{left:65,right:25,top:45,bottom:35}},
    xAxis:{{type:'value',max:100,axisLabel:{{formatter:v=>v+'%'}}}}, yAxis:{{type:'category',data:regions}},
    series:[
      {{name:'第一产业',type:'bar',stack:'total',data:REGION_SUMMARY.map(d=>d.primary),itemStyle:{{color:'#8fb98d'}}}},
      {{name:'第二产业',type:'bar',stack:'total',data:REGION_SUMMARY.map(d=>d.secondary),itemStyle:{{color:'#6c9ec1'}}}},
      {{name:'第三产业',type:'bar',stack:'total',data:REGION_SUMMARY.map(d=>d.tertiary),itemStyle:{{color:'#27496d'}}}}
    ]
  }});
  const rows = [...TABLE_DATA].sort((a,b)=>(b.tertiary||0)-(a.tertiary||0)).slice(0,15).reverse();
  provinceIndustryChart.setOption({{
    tooltip:{{trigger:'axis',axisPointer:{{type:'shadow'}}}}, legend:{{top:0}}, grid:{{left:65,right:25,top:45,bottom:35}},
    xAxis:{{type:'value',max:100,axisLabel:{{formatter:v=>v+'%'}}}}, yAxis:{{type:'category',data:rows.map(d=>d.province)}},
    series:[
      {{name:'第一产业',type:'bar',stack:'total',data:rows.map(d=>d.primary),itemStyle:{{color:'#8fb98d'}}}},
      {{name:'第二产业',type:'bar',stack:'total',data:rows.map(d=>d.secondary),itemStyle:{{color:'#6c9ec1'}}}},
      {{name:'第三产业',type:'bar',stack:'total',data:rows.map(d=>d.tertiary),itemStyle:{{color:'#27496d'}}}}
    ]
  }});
}}

function initBubble() {{
  bubbleChart = echarts.init(document.getElementById('bubble-chart'));
  const regions = ['东部','中部','西部','东北'];
  const series = regions.map(region => ({{
    name:region,type:'scatter',
    data:TABLE_DATA.filter(d=>d.region===region).map(d=>({{name:d.province,value:[d.gdp,d.perCapita,d.retail || 900,d.income]}})),
    symbolSize:v=>Math.max(14,Math.sqrt(v[2])*0.45),
    itemStyle:{{color:REGION_COLORS[region],opacity:.78,borderColor:'#fff',borderWidth:1}},
    label:{{show:true,formatter:p=>p.name,position:'top',fontSize:10,color:'#263445'}}
  }}));
  bubbleChart.setOption({{
    tooltip:{{trigger:'item',formatter:p=>`<b>${{p.name}}</b><br>GDP：${{fmt(p.value[0])}} 亿元<br>人均GDP：${{fmt(p.value[1],2)}} 万元<br>社消总额：${{fmt(p.value[2])}} 亿元<br>居民收入：${{fmt(p.value[3])}} 元`}},
    legend:{{top:0}}, grid:{{left:82,right:42,top:48,bottom:60}},
    xAxis:{{type:'value',name:'GDP（亿元）',axisLabel:{{formatter:v=>(v/10000).toFixed(0)+'万'}}}},
    yAxis:{{type:'value',name:'人均GDP（万元）'}}, series
  }});
}}

function initDual() {{
  dualChart = echarts.init(document.getElementById('dual-chart'));
  const rows = TABLE_DATA.filter(d=>d.retail).sort((a,b)=>b.retail-a.retail).slice(0,20);
  dualChart.setOption({{
    tooltip:{{trigger:'axis',axisPointer:{{type:'cross'}}}}, legend:{{top:0,data:['社消总额（亿元）','GDP增速（%）']}}, grid:{{left:80,right:62,top:55,bottom:90}},
    xAxis:{{type:'category',data:rows.map(d=>d.province),axisLabel:{{rotate:35}}}},
    yAxis:[{{type:'value',name:'亿元',axisLabel:{{formatter:v=>(v/10000).toFixed(0)+'万'}}}},{{type:'value',name:'%',min:0,max:8,axisLabel:{{formatter:v=>v+'%'}}}}],
    series:[
      {{name:'社消总额（亿元）',type:'bar',data:rows.map(d=>d.retail),barMaxWidth:32,itemStyle:{{color:'#6c9ec1'}}}},
      {{name:'GDP增速（%）',type:'line',yAxisIndex:1,data:rows.map(d=>d.growth),smooth:true,lineStyle:{{color:'#c78b54',width:2}},itemStyle:{{color:'#c78b54'}}}}
    ]
  }});
}}

let currentSort = 'gdp';
let currentFilter = 'all';
function renderTable() {{
  let data = TABLE_DATA.filter(d => currentFilter === 'all' || d.region === currentFilter);
  data = data.sort((a,b)=>(b[currentSort] || -Infinity) - (a[currentSort] || -Infinity));
  document.getElementById('table-body').innerHTML = data.map((d,i)=>{{
    const cls = i===0 ? 'rank-1' : i===1 ? 'rank-2' : i===2 ? 'rank-3' : 'rank-other';
    return `<tr><td><span class="rank-badge ${{cls}}">${{i+1}}</span></td><td><strong>${{d.province}}</strong></td><td><span style="color:${{REGION_COLORS[d.region]}};font-weight:700">${{d.region}}</span></td><td>${{fmt(d.gdp)}}</td><td>${{fmt(d.perCapita,2)}}</td><td>${{fmt(d.growth,1)}}%</td><td>${{fmt(d.income)}}</td><td>${{fmt(d.tertiary,2)}}%</td><td>${{fmt(d.retail)}}</td></tr>`;
  }}).join('');
}}
function sortTable(field) {{
  currentSort = field;
  setActive('#table .ctrl-btn', b => {{
    const fn = b.getAttribute('onclick') || '';
    return fn.includes('sortTable') && fn.includes(`'${{field}}'`) || fn.includes('filterRegion') && fn.includes(`'${{currentFilter}}'`);
  }});
  renderTable();
}}
function filterRegion(region) {{
  currentFilter = region;
  setActive('#table .ctrl-btn', b => {{
    const fn = b.getAttribute('onclick') || '';
    return fn.includes('filterRegion') && fn.includes(`'${{region}}'`) || fn.includes('sortTable') && fn.includes(`'${{currentSort}}'`);
  }});
  renderTable();
}}

async function init() {{
  await loadChinaMap();
  initMap();
  initTrend();
  initIndustry();
  initBubble();
  initDual();
  renderTable();
  const charts = [mapChart,trendChart,regionIndustryChart,provinceIndustryChart,bubbleChart,dualChart];
  window.addEventListener('resize',()=>charts.forEach(c=>c && c.resize()));
  const links = document.querySelectorAll('.nav a');
  window.addEventListener('scroll',()=>{{
    let current = '';
    document.querySelectorAll('.section,[id="overview"]').forEach(s=>{{ if(window.scrollY >= s.offsetTop - 125) current = s.id; }});
    links.forEach(a=>a.classList.toggle('active', a.getAttribute('href') === '#' + current));
  }});
}}
init();
</script>
</body>
</html>
"""
    HTML_PATH.write_text(html, encoding="utf-8")
    MAP_ALIAS_PATH.write_text(html, encoding="utf-8")
    print(HTML_PATH)


if __name__ == "__main__":
    main()
