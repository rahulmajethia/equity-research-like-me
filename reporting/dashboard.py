"""
reporting/dashboard.py — Interactive Dash research terminal.
Launch: python reporting/dashboard.py [--port 8051] [--debug]
"""
from __future__ import annotations
import sys, argparse, datetime as dt
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

try:
    import dash
    from dash import dcc, html, Input, Output, State, dash_table
    import dash_bootstrap_components as dbc
    import plotly.graph_objects as go
    import plotly.express as px
except ImportError:
    print("Install: pip install dash dash-bootstrap-components plotly")
    sys.exit(1)

import pandas as pd
import numpy as np
from utils.logger import get_logger

log = get_logger(__name__)

# ── Design ────────────────────────────────────────────────────────────────────
T = dict(bg0="#080c14",bg1="#0d1220",bg2="#121828",bg3="#1a2235",bg4="#202b40",
         border="#2a3650",amber="#f59e0b",teal="#14b8a6",coral="#f87171",
         blue="#60a5fa",green="#4ade80",muted="#64748b",text="#e2e8f0",text2="#94a3b8")

CARD = {"backgroundColor":T["bg2"],"border":f"1px solid {T['border']}",
        "borderRadius":"8px","padding":"16px","marginBottom":"12px"}

PLOT = dict(paper_bgcolor=T["bg2"],plot_bgcolor=T["bg2"],
            font=dict(color=T["text2"],size=10),
            margin=dict(l=40,r=20,t=30,b=40),
            xaxis=dict(gridcolor=T["border"]),
            yaxis=dict(gridcolor=T["border"]))

# ── Sample data ───────────────────────────────────────────────────────────────
SAMPLE_COMPANIES = pd.DataFrame([
    dict(ticker="NSE:INFY",  name="Infosys",     sector="IT",     bqs=78,eqs=82,mqi=72,gts=74,ev_ebitda=22,pe=26,roic=31,fcf_conv=1.18,rev_growth=14,moat="Narrow",rec="BUY",   pt=1820,price=1580,upside=13.9),
    dict(ticker="NSE:TCS",   name="TCS",         sector="IT",     bqs=82,eqs=86,mqi=80,gts=70,ev_ebitda=24,pe=28,roic=48,fcf_conv=1.22,rev_growth=10,moat="Narrow",rec="HOLD",  pt=3950,price=3840,upside=2.9),
    dict(ticker="NSE:HDFCB", name="HDFC Bank",   sector="BANKING",bqs=74,eqs=75,mqi=78,gts=72,ev_ebitda=0, pe=18,roic=18,fcf_conv=0,   rev_growth=18,moat="Narrow",rec="BUY",   pt=1850,price=1620,upside=14.2),
    dict(ticker="NSE:SUNP",  name="Sun Pharma",  sector="PHARMA", bqs=72,eqs=70,mqi=68,gts=76,ev_ebitda=18,pe=32,roic=22,fcf_conv=1.08,rev_growth=16,moat="Narrow",rec="BUY",   pt=1680,price=1480,upside=13.5),
    dict(ticker="NSE:RELI",  name="Reliance",    sector="ENERGY", bqs=68,eqs=65,mqi=72,gts=68,ev_ebitda=11,pe=24,roic=14,fcf_conv=0.88,rev_growth=12,moat="Wide",  rec="HOLD",  pt=3100,price=2950,upside=5.1),
    dict(ticker="NSE:ASIANP",name="Asian Paints",sector="FMCG",   bqs=80,eqs=84,mqi=76,gts=72,ev_ebitda=42,pe=55,roic=62,fcf_conv=1.15,rev_growth=11,moat="Wide",  rec="HOLD",  pt=3200,price=3050,upside=4.9),
    dict(ticker="NSE:BAJF",  name="Bajaj Finance",sector="NBFC",  bqs=76,eqs=68,mqi=70,gts=80,ev_ebitda=0, pe=28,roic=18,fcf_conv=0,   rev_growth=28,moat="Narrow",rec="BUY",   pt=8200,price=7100,upside=15.5),
    dict(ticker="NSE:ULTRACEM",name="UltraTech", sector="CEMENT", bqs=70,eqs=72,mqi=68,gts=66,ev_ebitda=16,pe=38,roic=16,fcf_conv=0.92,rev_growth=14,moat="Wide",  rec="ACCUMULATE",pt=12500,price=11200,upside=11.6),
])

REC_COLORS = {"BUY":"#16a34a","ACCUMULATE":"#0d9488","HOLD":"#d97706","REDUCE":"#dc2626","SELL":"#991b1b"}

# ── App ────────────────────────────────────────────────────────────────────────
app = dash.Dash(__name__, external_stylesheets=[dbc.themes.CYBORG],
                title="Equity Research Terminal", suppress_callback_exceptions=True)

def mkcard(children, style_override=None):
    s = {**CARD, **(style_override or {})}
    return html.Div(children, style=s)

def metric(label, value, color=T["amber"]):
    return html.Div([
        html.Div(label, style={"color":T["text2"],"fontSize":"9px","textTransform":"uppercase",
                                "fontFamily":"monospace","letterSpacing":"1px","marginBottom":"4px"}),
        html.Div(value, style={"color":color,"fontSize":"20px","fontWeight":"600","fontFamily":"monospace"}),
    ], style={"backgroundColor":T["bg3"],"borderRadius":"6px","padding":"10px 12px",
               "borderTop":f"2px solid {color}"})

app.layout = html.Div([
    # Header
    html.Div([
        html.Div([
            html.Span("⚡", style={"background":T["amber"],"color":T["bg0"],"borderRadius":"4px",
                                    "padding":"2px 6px","fontSize":"14px","marginRight":"8px"}),
            html.Span("Equity Research Terminal", style={"color":T["text"],"fontSize":"14px","fontWeight":"600"}),
            html.Span(" · Fundamentals-First · Institutional Grade",
                      style={"color":T["muted"],"fontSize":"8px","fontFamily":"monospace","letterSpacing":"1px"}),
        ], style={"display":"flex","alignItems":"center"}),
        html.Div(f"● LIVE  {dt.date.today().strftime('%d %b %Y')}",
                 style={"color":T["green"],"fontSize":"10px","fontFamily":"monospace"}),
    ], style={"background":T["bg1"],"borderBottom":f"1px solid {T['border']}","padding":"0 20px",
               "height":"50px","display":"flex","alignItems":"center","justifyContent":"space-between",
               "position":"sticky","top":"0","zIndex":"100"}),

    # Main tabs
    html.Div([
        dcc.Tabs(id="tabs", value="universe", children=[
            dcc.Tab(label="Universe", value="universe",
                    style={"color":T["muted"],"backgroundColor":T["bg1"],"padding":"6px 16px"},
                    selected_style={"color":T["amber"],"backgroundColor":T["bg2"],
                                     "borderTop":f"2px solid {T['amber']}","padding":"6px 16px"}),
            dcc.Tab(label="Deep Dive", value="deepdive",
                    style={"color":T["muted"],"backgroundColor":T["bg1"],"padding":"6px 16px"},
                    selected_style={"color":T["amber"],"backgroundColor":T["bg2"],
                                     "borderTop":f"2px solid {T['amber']}","padding":"6px 16px"}),
            dcc.Tab(label="Sector", value="sector",
                    style={"color":T["muted"],"backgroundColor":T["bg1"],"padding":"6px 16px"},
                    selected_style={"color":T["amber"],"backgroundColor":T["bg2"],
                                     "borderTop":f"2px solid {T['amber']}","padding":"6px 16px"}),
            dcc.Tab(label="Compare", value="compare",
                    style={"color":T["muted"],"backgroundColor":T["bg1"],"padding":"6px 16px"},
                    selected_style={"color":T["amber"],"backgroundColor":T["bg2"],
                                     "borderTop":f"2px solid {T['amber']}","padding":"6px 16px"}),
        ]),
        html.Div(id="tab-content", style={"padding":"20px","maxWidth":"1400px","margin":"0 auto"}),
    ]),

    dcc.Store(id="selected-ticker", data=None),
    html.Div(style={"borderTop":f"1px solid {T['border']}","padding":"8px 20px",
                     "color":T["muted"],"fontSize":"8px","fontFamily":"monospace"},
             children="Equity Research Like Me · For research only · Not financial advice"),
], style={"backgroundColor":T["bg0"],"minHeight":"100vh","fontFamily":"DM Sans,system-ui,sans-serif","color":T["text"]})


@app.callback(Output("tab-content","children"), Input("tabs","value"), State("selected-ticker","data"))
def render_tab(tab, ticker):
    if tab == "universe": return render_universe()
    if tab == "deepdive": return render_deepdive(ticker)
    if tab == "sector":   return render_sector()
    if tab == "compare":  return render_compare()
    return html.Div()


def render_universe():
    cols = [{"name":c,"id":c} for c in ["ticker","name","sector","bqs","eqs","gts","roic","pe","ev_ebitda","rev_growth","rec","upside"]]
    return html.Div([
        mkcard([
            html.Div("UNIVERSE SCREENER", style={"color":T["amber"],"fontSize":"9px","fontFamily":"monospace","letterSpacing":"3px","marginBottom":"8px"}),
            html.Div("Click a row → Deep Dive", style={"color":T["muted"],"fontSize":"11px","marginBottom":"12px"}),
            dash_table.DataTable(
                id="universe-table", columns=cols,
                data=SAMPLE_COMPANIES.to_dict("records"),
                sort_action="native", filter_action="native", row_selectable="single", page_size=12,
                style_table={"overflowX":"auto"},
                style_header={"backgroundColor":T["bg3"],"color":T["text2"],"fontFamily":"monospace",
                               "fontSize":"9px","textTransform":"uppercase","letterSpacing":"1px"},
                style_cell={"backgroundColor":T["bg2"],"color":T["text"],"fontFamily":"monospace",
                             "fontSize":"11px","padding":"8px","border":f"1px solid {T['border']}22"},
                style_data_conditional=[
                    {"if":{"filter_query":"{bqs} >= 75"},"color":T["green"]},
                    {"if":{"filter_query":"{rec} = BUY"},"color":T["green"]},
                    {"if":{"filter_query":"{rec} = HOLD"},"color":T["amber"]},
                    {"if":{"filter_query":"{rec} = SELL"},"color":T["coral"]},
                ],
            ),
        ]),

        # Bubble chart: ROIC vs Growth, sized by BQS
        mkcard([
            dcc.Graph(figure=px.scatter(
                SAMPLE_COMPANIES, x="rev_growth", y="roic", size="bqs",
                color="rec", color_discrete_map=REC_COLORS,
                hover_name="name", text="name",
                labels={"rev_growth":"Revenue Growth (%)","roic":"ROIC (%)","bqs":"BQS"},
                title="Quality Universe: ROIC vs Revenue Growth (bubble size = BQS)",
            ).update_layout(**PLOT).update_traces(textposition="top center"),
            config={"displayModeBar":False}),
        ]),
    ])


def render_deepdive(ticker):
    df = SAMPLE_COMPANIES
    row = df[df["ticker"]==ticker].iloc[0] if ticker and not df[df["ticker"]==ticker].empty else df.iloc[0]
    rc = REC_COLORS.get(row["rec"], T["muted"])

    # Radar
    cats = ["BQS","EQS","MQI","GTS","Moat×10"]
    moat_num = {"Wide":80,"Narrow":55,"None":25}.get(row.get("moat","None"),40)
    vals = [row["bqs"],row["eqs"],row["mqi"],row["gts"],moat_num]
    fig_r = go.Figure(go.Scatterpolar(r=vals+[vals[0]], theta=cats+[cats[0]],
                fill="toself", fillcolor=T["amber"]+"30", line_color=T["amber"], name=row["name"]))
    fig_r.update_layout(**PLOT, polar=dict(bgcolor=T["bg3"],
        radialaxis=dict(visible=True,range=[0,100],gridcolor=T["border"]),
        angularaxis=dict(gridcolor=T["border"])), height=280)

    return html.Div([
        # Banner
        html.Div([
            html.Div([
                html.Div(f"{row['name']} ({row['ticker']})", style={"color":T["text"],"fontSize":"18px","fontWeight":"600"}),
                html.Div(f"{row['sector']} · Direct Research", style={"color":T["muted"],"fontSize":"11px","marginTop":"2px"}),
            ]),
            html.Div([
                html.Span(row["rec"], style={"background":rc,"color":"white","borderRadius":"4px","padding":"4px 12px","fontSize":"12px","fontWeight":"700","marginRight":"10px"}),
                html.Div(f"PT: ₹{row['pt']} ({row['upside']:+.1f}%)", style={"color":T["amber"],"fontSize":"14px","fontFamily":"monospace"}),
            ], style={"display":"flex","alignItems":"center"}),
        ], style={"display":"flex","justifyContent":"space-between","alignItems":"center",
                   "background":T["bg2"],"border":f"1px solid {T['border']}","borderRadius":"8px",
                   "padding":"16px","marginBottom":"12px","borderTop":f"2px solid {rc}"}),

        # Metrics
        dbc.Row([dbc.Col(metric("BQS",str(row["bqs"]),T["green"]),width=2),
                  dbc.Col(metric("EQS",str(row["eqs"]),T["teal"]),width=2),
                  dbc.Col(metric("MQI",str(row["mqi"]),T["blue"]),width=2),
                  dbc.Col(metric("GTS",str(row["gts"]),T["amber"]),width=2),
                  dbc.Col(metric("ROIC",f"{row['roic']}%",T["green"]),width=2),
                  dbc.Col(metric("FCF Conv",f"{row['fcf_conv']:.2f}x" if row['fcf_conv'] else "N/A",T["teal"]),width=2),
        ], className="mb-3"),

        dbc.Row([
            dbc.Col(mkcard([dcc.Graph(figure=fig_r, config={"displayModeBar":False})]), width=5),
            dbc.Col(mkcard([
                html.Div("Valuation vs Peers", style={"color":T["text"],"fontSize":"12px","fontWeight":"600","marginBottom":"10px"}),
                *[html.Div([
                    html.Span(label, style={"color":T["text2"],"fontSize":"11px"}),
                    html.Span(str(val), style={"color":T["amber"],"fontSize":"11px","fontFamily":"monospace","float":"right"}),
                    html.Hr(style={"borderColor":T["border"]+"33","margin":"5px 0"}),
                ]) for label, val in [
                    ("P/E (Fwd)", f"{row['pe']}x"),
                    ("EV/EBITDA", f"{row['ev_ebitda']}x" if row['ev_ebitda'] else "N/A"),
                    ("Revenue Growth", f"{row['rev_growth']}%"),
                    ("Moat", row.get("moat","N/A")),
                    ("Upside to PT", f"{row['upside']:+.1f}%"),
                ]],
            ]), width=7),
        ]),

        html.Div(f"ℹ  Select a company in the Universe tab to update this view.",
                 style={"color":T["muted"],"fontSize":"10px","marginTop":"8px"}),
    ])


def render_sector():
    sec_data = SAMPLE_COMPANIES.groupby("sector").agg(
        avg_bqs=("bqs","mean"), avg_roic=("roic","mean"),
        count=("ticker","count")).reset_index()
    fig = px.bar(sec_data, x="sector", y="avg_bqs", color="avg_roic",
                  title="Average BQS by Sector", color_continuous_scale="RdYlGn")
    fig.update_layout(**PLOT, height=300)
    return mkcard([dcc.Graph(figure=fig, config={"displayModeBar":False})])


def render_compare():
    opts = [{"label":f"{r['name']} ({r['ticker']})","value":r["ticker"]}
            for _,r in SAMPLE_COMPANIES.iterrows()]
    return html.Div([
        dbc.Row([
            dbc.Col([html.Div("Company A", style={"color":T["muted"],"fontSize":"9px","marginBottom":"4px"}),
                     dcc.Dropdown(id="cmp-a",options=opts,value=opts[0]["value"],
                                   style={"backgroundColor":T["bg3"],"color":T["text"]})], width=6),
            dbc.Col([html.Div("Company B", style={"color":T["muted"],"fontSize":"9px","marginBottom":"4px"}),
                     dcc.Dropdown(id="cmp-b",options=opts,value=opts[1]["value"],
                                   style={"backgroundColor":T["bg3"],"color":T["text"]})], width=6),
        ], className="mb-3"),
        html.Div(id="compare-output"),
    ])


@app.callback(Output("compare-output","children"),
              Input("cmp-a","value"), Input("cmp-b","value"))
def update_compare(ta, tb):
    dfa = SAMPLE_COMPANIES[SAMPLE_COMPANIES["ticker"]==ta]
    dfb = SAMPLE_COMPANIES[SAMPLE_COMPANIES["ticker"]==tb]
    if dfa.empty or dfb.empty: return html.Div("Select two companies.")
    a, b = dfa.iloc[0], dfb.iloc[0]
    cats = ["bqs","eqs","mqi","gts","roic","fcf_conv","rev_growth"]
    fig = go.Figure()
    for row, color, name in [(a,T["amber"],a["name"]),(b,T["blue"],b["name"])]:
        vals = [row.get(c,0) or 0 for c in cats]
        fig.add_trace(go.Scatterpolar(r=vals+[vals[0]], theta=cats+[cats[0]],
                       fill="toself", fillcolor=color+"25", line_color=color, name=name))
    fig.update_layout(**PLOT, polar=dict(bgcolor=T["bg3"],
        radialaxis=dict(visible=True,range=[0,100],gridcolor=T["border"]),
        angularaxis=dict(gridcolor=T["border"])), height=320, title="Quality Radar Comparison")
    return mkcard([dcc.Graph(figure=fig, config={"displayModeBar":False})])


@app.callback(Output("selected-ticker","data"), Input("universe-table","selected_rows"),
              State("universe-table","data"), prevent_initial_call=True)
def store_ticker(rows, data):
    return data[rows[0]]["ticker"] if rows else None


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--port", type=int, default=8051)
    p.add_argument("--debug", action="store_true")
    p.add_argument("--host", default="0.0.0.0")
    args = p.parse_args()
    log.info(f"Starting Equity Research Terminal on http://{args.host}:{args.port}")
    app.run(host=args.host, port=args.port, debug=args.debug)
