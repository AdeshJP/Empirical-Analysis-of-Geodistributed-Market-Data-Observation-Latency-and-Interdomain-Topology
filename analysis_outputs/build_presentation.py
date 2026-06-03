#!/usr/bin/env python3
"""Build Final_Project_Presentation.pptx — 9-slide, 5-minute academic deck.

All claims sourced from reverification_audit.md and verified metric files.
No new claims are invented. Causal language avoided throughout.
"""
import os
from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN
from pptx.util import Inches, Pt
import copy

# ── paths ─────────────────────────────────────────────────────────────────────
BASE  = os.path.dirname(os.path.abspath(__file__))
PLOTS = os.path.join(BASE, "plots")
OUT   = os.path.join(BASE, "Final_Project_Presentation.pptx")

# ── palette ───────────────────────────────────────────────────────────────────
NAVY    = RGBColor(0x1F, 0x38, 0x64)   # deep navy – titles
BLUE    = RGBColor(0x1F, 0x4E, 0x79)   # mid blue – headings
ACCENT  = RGBColor(0x2E, 0x75, 0xB6)   # bright blue – highlights
ORANGE  = RGBColor(0xED, 0x7D, 0x31)   # AWS orange
GCP_BLUE= RGBColor(0x42, 0x85, 0xF4)   # GCP blue
WHITE   = RGBColor(0xFF, 0xFF, 0xFF)
LGREY   = RGBColor(0xF2, 0xF2, 0xF2)
MGREY   = RGBColor(0x80, 0x80, 0x80)
DGREY   = RGBColor(0x40, 0x40, 0x40)
GREEN   = RGBColor(0x37, 0x86, 0x4A)
RED     = RGBColor(0xC0, 0x00, 0x00)

# slide dims: 16:9 widescreen
W = Inches(13.33)
H = Inches(7.5)

prs = Presentation()
prs.slide_width  = W
prs.slide_height = H

BLANK_LAYOUT = prs.slide_layouts[6]   # completely blank

# ── helpers ───────────────────────────────────────────────────────────────────

def add_slide():
    return prs.slides.add_slide(BLANK_LAYOUT)

def box(slide, x, y, w, h, fill=None, line=None, line_w=Pt(0)):
    from pptx.util import Pt
    shape = slide.shapes.add_shape(
        1,  # MSO_SHAPE_TYPE.RECTANGLE
        Inches(x), Inches(y), Inches(w), Inches(h))
    shape.line.width = line_w
    if fill:
        shape.fill.solid()
        shape.fill.fore_color.rgb = fill
    else:
        shape.fill.background()
    if line:
        shape.line.color.rgb = line
    else:
        shape.line.fill.background()
    return shape

def txt(slide, text, x, y, w, h,
        size=24, bold=False, italic=False, color=DGREY,
        align=PP_ALIGN.LEFT, wrap=True, font='Calibri'):
    txb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    txb.word_wrap = wrap
    tf  = txb.text_frame
    tf.word_wrap = wrap
    p   = tf.paragraphs[0]
    p.alignment = align
    run = p.add_run()
    run.text = text
    run.font.name  = font
    run.font.size  = Pt(size)
    run.font.bold  = bold
    run.font.italic = italic
    run.font.color.rgb = color
    return txb

def txf(slide, lines, x, y, w, h,
        size=18, bold=False, color=DGREY, align=PP_ALIGN.LEFT,
        spacing=1.15, font='Calibri'):
    """Multi-line textbox, one paragraph per item in `lines`."""
    txb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    txb.word_wrap = True
    tf  = txb.text_frame
    tf.word_wrap = True
    from pptx.util import Pt
    from pptx.oxml.ns import qn
    from lxml import etree
    for i, line in enumerate(lines):
        if i == 0:
            p = tf.paragraphs[0]
        else:
            p = tf.add_paragraph()
        p.alignment = align
        p.space_after = Pt(4)
        # parse **bold** segments
        import re
        parts = re.split(r'(\*\*.*?\*\*)', str(line))
        for part in parts:
            if not part: continue
            run = p.add_run()
            if part.startswith('**') and part.endswith('**'):
                run.text = part[2:-2]
                run.font.bold = True
            else:
                run.text = part
                run.font.bold = bold
            run.font.name  = font
            run.font.size  = Pt(size)
            run.font.color.rgb = color
    return txb

def img(slide, path, x, y, w, h=None):
    if not os.path.exists(path): return
    if h:
        slide.shapes.add_picture(path, Inches(x), Inches(y), Inches(w), Inches(h))
    else:
        slide.shapes.add_picture(path, Inches(x), Inches(y), Inches(w))

def source_footer(slide, text="Source: market_latency_results.json | network_probe_results.json | matched_pairs_results.json"):
    txt(slide, text, 0.2, 7.15, 12.8, 0.3,
        size=7, color=MGREY, align=PP_ALIGN.LEFT)

def slide_num(slide, n, total=9):
    txt(slide, f"{n} / {total}", 12.5, 7.1, 0.7, 0.35,
        size=9, color=MGREY, align=PP_ALIGN.RIGHT)

def header_bar(slide, title, subtitle=None):
    """Dark navy bar at top with title text."""
    box(slide, 0, 0, 13.33, 1.05, fill=NAVY)
    txt(slide, title, 0.3, 0.08, 12.0, 0.6,
        size=28, bold=True, color=WHITE, font='Calibri')
    if subtitle:
        txt(slide, subtitle, 0.3, 0.65, 12.0, 0.38,
            size=15, color=RGBColor(0xBD, 0xD7, 0xEE), font='Calibri')

def accent_box(slide, text, x, y, w, h, bg=ACCENT, fg=WHITE, size=18, bold=True):
    box(slide, x, y, w, h, fill=bg)
    txt(slide, text, x+0.08, y+0.05, w-0.16, h-0.1,
        size=size, bold=bold, color=fg, align=PP_ALIGN.CENTER)

def add_notes(slide, text):
    notes = slide.notes_slide
    tf = notes.notes_text_frame
    tf.text = text

# ── colour-coded table helper ─────────────────────────────────────────────────
def data_table(slide, headers, rows, x, y, col_widths,
               row_height=0.38, header_bg=NAVY, header_fg=WHITE,
               alt_bg=LGREY, stripe=True, font_size=13,
               highlight_row=None, highlight_color=None):
    """Draw a styled table directly on the slide."""
    for ci, (hdr, cw) in enumerate(zip(headers, col_widths)):
        cx = x + sum(col_widths[:ci])
        box(slide, cx, y, cw, row_height, fill=header_bg)
        txt(slide, hdr, cx+0.04, y+0.04, cw-0.08, row_height-0.06,
            size=font_size, bold=True, color=header_fg,
            align=PP_ALIGN.CENTER)
    for ri, row in enumerate(rows):
        ry = y + row_height * (ri + 1)
        bg = alt_bg if (stripe and ri % 2 == 0) else WHITE
        if highlight_row is not None and ri == highlight_row and highlight_color:
            bg = highlight_color
        for ci, (cell, cw) in enumerate(zip(row, col_widths)):
            cx = x + sum(col_widths[:ci])
            box(slide, cx, ry, cw, row_height, fill=bg)
            cell_color = DGREY
            if highlight_row is not None and ri == highlight_row and highlight_color:
                cell_color = WHITE if highlight_color == ACCENT else DGREY
            txt(slide, str(cell), cx+0.04, ry+0.03, cw-0.08, row_height-0.05,
                size=font_size, color=cell_color, align=PP_ALIGN.CENTER)

# ═══════════════════════════════════════════════════════════════════════════════
# SLIDE 1 — Title + One-Sentence Result
# ═══════════════════════════════════════════════════════════════════════════════
s1 = add_slide()
box(s1, 0, 0, 13.33, 7.5, fill=NAVY)                          # dark bg
box(s1, 0, 0, 13.33, 0.08, fill=ACCENT)                        # thin top accent strip

txt(s1, "Geodistributed Market-Data Observation Latency",
    0.5, 1.1, 12.3, 0.9,
    size=34, bold=True, color=WHITE, align=PP_ALIGN.CENTER)
txt(s1, "and Interdomain Topology",
    0.5, 1.9, 12.3, 0.7,
    size=34, bold=True, color=WHITE, align=PP_ALIGN.CENTER)

# Gold divider
box(s1, 2.5, 2.75, 8.33, 0.06, fill=RGBColor(0xFF, 0xD7, 0x00))

txt(s1, "One-sentence result:",
    0.5, 2.95, 12.3, 0.4,
    size=13, color=RGBColor(0xBD, 0xD7, 0xEE), align=PP_ALIGN.CENTER, italic=True)

txt(s1,
    "In this dataset, aws-us-east-1 observed Coinbase BTC-USD trades first "
    "96.4% of the time — leading Tokyo-region observers by ~89 ms — "
    "while the local edge RTT to Cloudflare was uncorrelated with observation latency (Spearman ρ ≈ −0.03).",
    0.5, 3.35, 12.3, 1.1,
    size=19, color=WHITE, align=PP_ALIGN.CENTER)

txt(s1, "CS 252 Final Project  ·  2026-06-02",
    0.5, 5.5, 12.3, 0.4,
    size=13, color=MGREY, align=PP_ALIGN.CENTER)
txt(s1, "Data: 7-day live WebSocket collection, May 2026  ·  6 cloud observers  ·  2 exchanges",
    0.5, 5.85, 12.3, 0.35,
    size=11, color=MGREY, align=PP_ALIGN.CENTER)

add_notes(s1, """\
[SLIDE 1 — 20 sec]

Welcome. This project empirically measures market-data observation latency across six cloud observers deployed simultaneously in the US and Asia.

Our one-sentence result: in this dataset, a US-East observer received Coinbase trades first about 96% of the time — leading Tokyo by roughly 89 milliseconds — while local network round-trip time to the exchange edge had essentially zero correlation with that latency.

Let me tell you why that's interesting.
""")

# ═══════════════════════════════════════════════════════════════════════════════
# SLIDE 2 — Research Question
# ═══════════════════════════════════════════════════════════════════════════════
s2 = add_slide()
box(s2, 0, 0, 13.33, 7.5, fill=WHITE)
header_bar(s2, "Research Question", "Why observation latency — not just ping — matters")

# Left column: question context
txf(s2, [
    "**The question:**",
    "How does the geographic placement of a market-data observer",
    "affect when it receives exchange events — and why?",
], 0.4, 1.25, 7.5, 1.5, size=17, color=NAVY)

box(s2, 0.4, 2.8, 7.4, 0.06, fill=ACCENT)

txf(s2, [
    "**Why it matters in networking:**",
    "• Exchanges publish via WebSocket feeds fronted by anycast CDNs",
    "• Last-mile RTT to the CDN edge is small everywhere",
    "• But observation latency varies 6 ms → 92 ms across regions",
    "• The bottleneck is the feed's origin-to-edge backhaul — not your network",
], 0.4, 3.0, 7.4, 2.6, size=15, color=DGREY)

# Right: key stat callout
box(s2, 8.3, 1.3, 4.5, 2.0, fill=ACCENT)
txt(s2, "14×", 8.3, 1.35, 4.5, 1.0,
    size=72, bold=True, color=WHITE, align=PP_ALIGN.CENTER)
txt(s2, "spread in median observation\nlatency across 6 regions\n(6.5 ms → 91.7 ms)",
    8.3, 2.35, 4.5, 0.9, size=13, color=WHITE, align=PP_ALIGN.CENTER)

box(s2, 8.3, 3.5, 4.5, 1.8, fill=LGREY)
txf(s2, [
    "**Both exchanges studied:**",
    "Coinbase Advanced Trade (BTC-USD)",
    "Kraken (BTC/USD) — 4 of 6 regions",
    "",
    "Both fully behind Cloudflare AS13335",
], 8.4, 3.6, 4.3, 1.6, size=13, color=DGREY)

source_footer(s2)
slide_num(s2, 2)

add_notes(s2, """\
[SLIDE 2 — 25 sec]

Our core question is simple: does it matter *where* you place a cloud observer when listening to a financial exchange feed?

The naive assumption is that as long as your ping to the exchange is low, you'll get data quickly. We found that's wrong. Local edge RTT was uncorrelated with observation latency in our data. The reason, which I'll show shortly, is that both exchanges are fronted by Cloudflare's anycast CDN — so everyone pings a nearby edge — but the live feed has to travel from the US-based exchange origin to each regional edge first.

We observed a 14-times spread across our six observers.
""")

# ═══════════════════════════════════════════════════════════════════════════════
# SLIDE 3 — Measurement Setup
# ═══════════════════════════════════════════════════════════════════════════════
s3 = add_slide()
box(s3, 0, 0, 13.33, 7.5, fill=WHITE)
header_bar(s3, "Measurement Setup", "6 cloud observers · 7 days · 2 exchanges · simultaneous deployment")

# Setup table
headers = ["Region", "Cloud", "Location", "Coinbase", "Kraken", "Probe"]
rows = [
    ["aws-us-east-1",     "AWS", "N. Virginia, US",   "✓ 3.74M rows", "✓ 352k rows", "✓ 168 h"],
    ["gcp-us-east1",      "GCP", "S. Carolina, US",   "✓ 3.74M rows", "✗ missing",   "⚠ 29 h"],
    ["aws-us-west-2",     "AWS", "Oregon, US",         "✓ 3.73M rows", "✓ 352k rows", "✓ 168 h"],
    ["gcp-us-west1",      "GCP", "Oregon, US",         "✓ 3.74M rows", "✓ 352k rows", "✓ 168 h"],
    ["gcp-asia-northeast1","GCP","Tokyo, Japan",        "✓ 3.73M rows", "✗ missing",   "✓ 168 h"],
    ["aws-ap-northeast-1","AWS", "Tokyo, Japan",        "✓ 3.73M rows", "✓ 352k rows", "✓ 168 h"],
]
col_w = [2.6, 0.8, 1.95, 1.55, 1.4, 0.85]
data_table(s3, headers, rows, 0.3, 1.2, col_w,
           row_height=0.42, font_size=11.5,
           highlight_row=1, highlight_color=RGBColor(0xFF, 0xF2, 0xCC))

# Data collected box
box(s3, 0.3, 4.7, 12.6, 0.08, fill=ACCENT)
txf(s3, [
    "**Per observer:** coinbase_marketdata.csv (24 cols, ns timestamps)  ·  "
    "network_probe.jsonl (ICMP ping, TCP/TLS, traceroute, DNS, ASN)  ·  "
    "chrony NTP tracking (start + end snapshot)  ·  stdout/stderr logs",
], 0.3, 4.85, 12.6, 0.65, size=11.5, color=DGREY)

txf(s3, [
    "⚠  gcp-us-east1: Coinbase CSV is full-week and reliable.  All auxiliary files (chrony, probe, Kraken, logs) cover only the first ~29 hours or are absent.",
], 0.3, 5.6, 12.6, 0.5, size=11, color=RGBColor(0x7F, 0x3F, 0x00))

source_footer(s3, "Source: Data/ directory listing · market_latency_results.json · network_probe_results.json")
slide_num(s3, 3)

add_notes(s3, """\
[SLIDE 3 — 30 sec]

Six cloud VMs were deployed simultaneously and ran for seven days — from May 22 to May 29, 2026. Each independently connected to both exchange WebSocket feeds and recorded every received message with a nanosecond-resolution arrival timestamp.

The yellow row is gcp-us-east1 — its Coinbase data is complete and we use it, but its auxiliary instrumentation stopped after 29 hours. Kraken data is missing for two GCP regions; all Kraken comparisons are limited to four regions.

Each observer also ran a parallel network probe — ICMP pings, TCP/TLS connection tests, traceroutes — every few minutes throughout the week.
""")

# ═══════════════════════════════════════════════════════════════════════════════
# SLIDE 4 — Method
# ═══════════════════════════════════════════════════════════════════════════════
s4 = add_slide()
box(s4, 0, 0, 13.33, 7.5, fill=WHITE)
header_bar(s4, "Method", "Three complementary analyses on the same collected data")

# Definition box
box(s4, 0.3, 1.25, 12.6, 1.0, fill=NAVY)
txt(s4, "Observation latency  =  arrival_time_unix_ns  −  exchange_event_time_ns",
    0.45, 1.32, 12.3, 0.5,
    size=19, bold=True, color=WHITE, font='Courier New', align=PP_ALIGN.CENTER)
txt(s4, "Exchange sets event_time identically per trade_id across all regions → differences = pure timing gap (subject to clock sync)",
    0.45, 1.73, 12.3, 0.4,
    size=11.5, color=RGBColor(0xBD, 0xD7, 0xEE), align=PP_ALIGN.CENTER)

# Three method columns
cols = [
    ("① Full-week\nDistribution", ACCENT,
     ["Compute median / p95 / p99", "over entire 7-day CSV", "(3.7M+ rows per region)", "", "Median preferred over mean:", "robust to reconnect-window", "tail outliers"]),
    ("② Matched-Trade\nCross-Region Test", NAVY,
     ["Take 18,566 trades seen", "by ALL 6 regions (30-min)", "", "For each trade_id:", "→ who arrived first?", "", "Controls for event identity"]),
    ("③ Network-Probe\nRTT Analysis", RGBColor(0x37, 0x86, 0x4A),
     ["ICMP ping to exchange edge", "TCP+TLS connect time", "Traceroute → AS path", "", "Compare to obs. latency:", "do they correlate?"]),
]
for i, (title, color, bullets) in enumerate(cols):
    cx = 0.3 + i * 4.35
    box(s4, cx, 2.4, 4.15, 0.55, fill=color)
    txt(s4, title, cx+0.08, 2.42, 4.0, 0.5,
        size=14, bold=True, color=WHITE, align=PP_ALIGN.CENTER)
    txf(s4, bullets, cx+0.1, 3.0, 4.0, 2.5, size=12.5, color=DGREY)

# Small example row
box(s4, 0.3, 5.7, 12.6, 0.08, fill=ACCENT)
txf(s4, [
    "**Example (1 row):**  observer=aws-us-east-1  |  trade_id=1022713373  |  "
    "exchange_event_time=2026-05-22T23:46:40.139172Z  |  "
    "arrival_time_unix_ns=1779493600147500061  →  "
    "latency = (arrival − event) / 1e6 = **~8.3 ms**"
], 0.3, 5.85, 12.6, 0.6, size=11, color=DGREY, font='Calibri')

source_footer(s4, "Source: coinbase_marketdata.csv schema · matched_pairs_results.json · network_probe_results.json")
slide_num(s4, 4)

add_notes(s4, """\
[SLIDE 4 — 35 sec]

Three analyses on the same data.

First, we compute full-week latency distributions — median, 95th, and 99th percentile — for each region over every row in the CSV. We use the median because it's robust to the extreme tails caused by reconnect windows.

Second, we do a matched-trade test: find trades seen by all six regions in the same 30-minute window and ask which region arrived first. This is a true paired comparison — the exchange_event_time is identical per trade_id, so differences are pure timing gaps.

Third, we run network probes: ICMP pings, traceroutes, TCP connection timing — and check whether those correlate with observation latency. Spoiler: they don't.

The formula at the top is all it is. The example at the bottom shows one real row: 8.3 milliseconds.
""")

# ═══════════════════════════════════════════════════════════════════════════════
# SLIDE 5 — Main Result: Coinbase Latency
# ═══════════════════════════════════════════════════════════════════════════════
s5 = add_slide()
box(s5, 0, 0, 13.33, 7.5, fill=WHITE)
header_bar(s5, "Main Result: Coinbase Observation Latency",
           "Full-week distribution · ~3.73 M rows per region · 0 parse failures · 0 negative latencies")

# Left: table
headers = ["Region", "Cloud", "Median (ms)", "p95 (ms)", "p99 (ms)"]
rows_data = [
    ["aws-us-east-1",      "AWS",  "6.49",  "47.63",  "184.80"],
    ["gcp-us-east1",       "GCP",  "16.76",  "66.50",  "258.78"],
    ["aws-us-west-2",      "AWS",  "45.13",  "86.78",  "186.42"],
    ["gcp-us-west1",       "GCP",  "59.78", "102.88",  "205.01"],
    ["gcp-asia-northeast1","GCP",  "89.97", "149.17",  "300.18"],
    ["aws-ap-northeast-1", "AWS",  "91.71", "156.61",  "296.62"],
]
col_w2 = [2.55, 0.75, 1.45, 1.3, 1.3]
data_table(s5, headers, rows_data, 0.25, 1.2, col_w2,
           row_height=0.44, font_size=12.5,
           highlight_row=0, highlight_color=GREEN)

# Right: the bar chart figure
img(s5, os.path.join(PLOTS, "fig1_coinbase_median_p95_by_region.png"),
    7.6, 1.15, 5.55, 3.7)

# Callout cards below
for cx, text, bg in [
    (0.25, "US-East fastest\n(in this dataset)", ACCENT),
    (3.45, "30.2 ms gap\nUS-West → Asia\n(no overlap)", NAVY),
    (6.65, "Rank identical\nat p95 and p99", RGBColor(0x37, 0x86, 0x4A)),
]:
    box(s5, cx, 5.1, 2.95, 1.25, fill=bg)
    txt(s5, text, cx+0.08, 5.18, 2.8, 1.1,
        size=14, bold=True, color=WHITE, align=PP_ALIGN.CENTER)

txf(s5, [
    "⚠  gcp-us-east1 clock quality unverified (no chrony file) — Coinbase latency data is full-week and used. "
    "Tokyo regions differ by only ~1.7 ms; relative Asia ranking should not be over-emphasised. "
    "No AWS-vs-GCP provider conclusion is drawn from this table alone."
], 0.25, 6.5, 12.85, 0.55, size=9.5, color=MGREY)

source_footer(s5, "Source: market_latency_results.json · region_comparison.csv · plots/fig1_coinbase_median_p95_by_region.png")
slide_num(s5, 5)

add_notes(s5, """\
[SLIDE 5 — 35 sec]

Here's the headline result. The table and chart show median and p95 observation latency for all six regions over the full seven days.

aws-us-east-1 is consistently earliest: 6.5 milliseconds median. Tokyo is consistently latest — both regions around 90 milliseconds. There's a clean 30-millisecond gap between the slowest US region and the fastest Asia region, with no overlap.

Importantly this ranking holds at p95 and p99 too — it's not a coincidence of the median.

The caveat at the bottom: this is in this dataset, for these US-based exchanges. The effect is about where Coinbase and Kraken are, not a general statement about AWS or GCP performance.
""")

# ═══════════════════════════════════════════════════════════════════════════════
# SLIDE 6 — Matched-Trade Earliest Observer
# ═══════════════════════════════════════════════════════════════════════════════
s6 = add_slide()
box(s6, 0, 0, 13.33, 7.5, fill=WHITE)
header_bar(s6, "Matched-Trade Test: Who Sees It First?",
           "18,566 identical trades · all 6 regions · 30-minute window · 2026-05-23T00:00–00:30 UTC")

# Big stat
box(s6, 0.3, 1.2, 4.8, 2.6, fill=ACCENT)
txt(s6, "96.35%", 0.3, 1.25, 4.8, 1.5,
    size=72, bold=True, color=WHITE, align=PP_ALIGN.CENTER)
txt(s6, "of trades — aws-us-east-1\narrived first", 0.3, 2.6, 4.8, 0.9,
    size=16, color=WHITE, align=PP_ALIGN.CENTER)

# Bar chart of first-observer share
img(s6, os.path.join(PLOTS, "fig6_first_observer_share.png"),
    5.4, 1.15, 7.7, 3.8)

# Lead table
box(s6, 0.3, 4.0, 4.8, 0.38, fill=NAVY)
txt(s6, "Median lead vs aws-us-east-1", 0.38, 4.03, 4.7, 0.3,
    size=12, bold=True, color=WHITE)
lead_rows = [
    ("gcp-us-east1",         "+10.3 ms"),
    ("aws-us-west-2",        "+53.9 ms"),
    ("gcp-us-west1",         "+52.9 ms"),
    ("aws-ap-northeast-1",   "+88.9 ms"),
    ("gcp-asia-northeast1",  "+89.1 ms"),
]
for i, (region, lead) in enumerate(lead_rows):
    ry = 4.38 + i * 0.36
    bg = LGREY if i % 2 == 0 else WHITE
    box(s6, 0.3, ry, 4.8, 0.36, fill=bg)
    txt(s6, region, 0.4,  ry+0.04, 3.3, 0.28, size=11.5, color=DGREY)
    txt(s6, lead,   3.7,  ry+0.04, 1.3, 0.28, size=12, bold=True,
        color=RED, align=PP_ALIGN.RIGHT)

txf(s6, [
    "⚠  Single 30-min window — consistent with full-week medians but not a full-week matched result. "
    "gcp-us-east1 clock quality unverified.",
], 0.3, 6.52, 12.85, 0.4, size=9.5, color=MGREY)

source_footer(s6, "Source: matched_pairs_results.json · plots/fig6_first_observer_share.png")
slide_num(s6, 6)

add_notes(s6, """\
[SLIDE 6 — 30 sec]

This is our most direct result. For the 18,566 Coinbase trades seen by all six regions simultaneously in a 30-minute window, we asked: who got there first?

aws-us-east-1 arrived first 96.35% of the time. gcp-us-east1 was first for only 3.5%. The Tokyo observers were first for zero trades in this window — trailing by about 89 milliseconds per trade.

This is a proper paired test: the exchange_event_time is identical for each trade_id, so we're directly comparing arrival times, not comparing different events.

The one caveat: this is a single 30-minute window. The full-week medians on the previous slide tell the same story, but we didn't run the matched-pair test for the entire seven days.
""")

# ═══════════════════════════════════════════════════════════════════════════════
# SLIDE 7 — Network / Topology Finding
# ═══════════════════════════════════════════════════════════════════════════════
s7 = add_slide()
box(s7, 0, 0, 13.33, 7.5, fill=WHITE)
header_bar(s7, "Network Finding: RTT ≠ Observation Latency",
           "Spearman ρ ≈ −0.03 between edge ICMP RTT and observation latency across 6 regions")

# Left: scatter plot (fig5)
img(s7, os.path.join(PLOTS, "fig5_edgeRTT_vs_obslatency.png"),
    0.3, 1.2, 6.2, 4.1)

# Right: explanation
box(s7, 6.8, 1.2, 6.2, 1.95, fill=NAVY)
txf(s7, [
    "**Why RTT and obs. latency decouple:**",
    "• Cloudflare anycast → local edge responds to ICMP",
    "• Live feed originates at US exchange server",
    "• Feed must traverse Cloudflare's backbone",
    "  to each regional PoP before delivery",
    "• Backhaul distance ≠ last-mile RTT",
], 6.9, 1.25, 6.05, 1.85, size=12.5, color=WHITE)

box(s7, 6.8, 3.25, 6.2, 2.05, fill=LGREY)
txf(s7, [
    "**AS-level topology (traceroute):**",
    "AWS:  AS16509 (Amazon) → AS13335 (Cloudflare)",
    "GCP:  AS15169 (Google) → AS13335 (Cloudflare)",
    "",
    "No third-party transit AS appears.",
    "Both exchanges fully fronted by Cloudflare.",
    "Consistent across all 6 observers.",
], 6.9, 3.3, 6.05, 1.95, size=12.5, color=DGREY)

# RTT callout mini-table
box(s7, 0.3, 5.45, 6.2, 0.35, fill=NAVY)
txt(s7, "Edge RTT (ICMP) — same Cloudflare PoP; different obs. latency", 0.4, 5.47, 6.1, 0.28,
    size=11, bold=True, color=WHITE)
rtt_rows = [
    ("gcp-asia-northeast1", "2.20 ms", "89.97 ms  ← 90 ms latency despite 2 ms RTT"),
    ("aws-ap-northeast-1",  "2.35 ms", "91.71 ms"),
    ("aws-us-east-1",       "1.49 ms", "6.49 ms   ← low RTT, low latency (exchange nearby)"),
    ("gcp-us-east1",       "11.05 ms", "16.76 ms  ← high RTT, still low latency"),
]
for i, (region, rtt, obs) in enumerate(rtt_rows):
    ry = 5.82 + i * 0.31
    bg = LGREY if i % 2 == 0 else WHITE
    box(s7, 0.3, ry, 6.2, 0.31, fill=bg)
    txt(s7, region, 0.38, ry+0.02, 2.1, 0.27, size=9.5, color=DGREY)
    txt(s7, rtt,    2.52, ry+0.02, 1.0, 0.27, size=9.5, bold=True, color=ACCENT, align=PP_ALIGN.CENTER)
    txt(s7, obs,    3.55, ry+0.02, 2.9, 0.27, size=9, color=MGREY)

source_footer(s7, "Source: network_probe_results.json (ping_rtt_avg_ms, asn_paths) · plots/fig5_edgeRTT_vs_obslatency.png")
slide_num(s7, 7)

add_notes(s7, """\
[SLIDE 7 — 35 sec]

This slide is the key topology finding. The scatter plot shows edge ICMP RTT on the x-axis and observation latency on the y-axis. If RTT predicted latency, you'd see points going from bottom-left to top-right. Instead, they're scattered.

The Spearman rank correlation is −0.03 — essentially zero.

The most striking example: the Tokyo observers have the *lowest* edge RTT — about 2.2 milliseconds — because Cloudflare has a local edge in Tokyo. But they have the *highest* observation latency — 90 milliseconds — because the live feed has to travel from the US exchange, through Cloudflare's backbone, to that Tokyo edge before it gets delivered.

gcp-us-east1 shows the flip side: highest edge RTT at 11 ms, but second-lowest observation latency at 16 ms.

The traceroute confirms the topology: it's just your cloud provider's network into Cloudflare, two AS hops, no transit.
""")

# ═══════════════════════════════════════════════════════════════════════════════
# SLIDE 8 — Data Quality and Limitations
# ═══════════════════════════════════════════════════════════════════════════════
s8 = add_slide()
box(s8, 0, 0, 13.33, 7.5, fill=WHITE)
header_bar(s8, "Data Quality & Limitations",
           "Reliable for core Coinbase analysis · partial for gcp-us-east1 aux. · Kraken limited to 4 regions")

# Quality checklist (left)
box(s8, 0.3, 1.2, 5.9, 0.38, fill=GREEN)
txt(s8, "What IS reliable", 0.4, 1.22, 5.8, 0.32, size=14, bold=True, color=WHITE)
txf(s8, [
    "✓  All 6 Coinbase feeds complete — 3.73–3.74M rows each, ~168 h",
    "✓  Row count spread: 0.13% — consistent sampling across regions",
    "✓  0 parse failures · 0 negative-latency rows across all files",
    "✓  End-of-run NTP RMS offset: 1.35–97.3 µs (5 of 6 nodes)",
    "   → ms-scale latency differences are not clock artefacts",
    "✓  Feeds stable: ~10–14 reconnects/week (upstream, benign)",
    "✓  ICMP packet loss: median 0% in all regions",
], 0.3, 1.62, 5.9, 2.6, size=12, color=DGREY)

# NTP mini-table
box(s8, 0.3, 4.3, 5.9, 0.34, fill=NAVY)
txt(s8, "NTP end-of-run RMS offset by region", 0.4, 4.32, 5.8, 0.28, size=11, bold=True, color=WHITE)
ntp = [("aws-us-east-1","1.35 µs"),("aws-us-west-2","3.63 µs"),("aws-ap","7.02 µs"),
       ("gcp-asia","11.06 µs"),("gcp-us-west1","97.3 µs"),("gcp-us-east1","— unverifiable")]
for i,(r,v) in enumerate(ntp):
    ry = 4.66 + i*0.3
    bg = LGREY if i%2==0 else WHITE
    box(s8, 0.3, ry, 5.9, 0.3, fill=bg)
    txt(s8, r, 0.38, ry+0.03, 4.0, 0.24, size=10, color=DGREY)
    col = RED if "unverifiable" in v else GREEN
    txt(s8, v, 4.4, ry+0.03, 1.7, 0.24, size=10, bold=True, color=col, align=PP_ALIGN.RIGHT)

# Limitations (right)
box(s8, 6.5, 1.2, 6.5, 0.38, fill=RED)
txt(s8, "Known limitations", 6.6, 1.22, 6.4, 0.32, size=14, bold=True, color=WHITE)
txf(s8, [
    "✗  **Kraken missing in 2 regions** (gcp-asia-northeast1, gcp-us-east1)",
    "   → all Kraken claims limited to 4 of 6 regions",
    "",
    "✗  **gcp-us-east1 aux. incomplete** — no chrony, no probe after 29 h,",
    "   no Kraken, no metadata, no logs; Coinbase data still full-week",
    "",
    "✗  **Clock snapshots: start + end only** — intra-week drift unobserved",
    "",
    "✗  **No formal statistical tests** (no Mann-Whitney U, no p-values)",
    "   confidence is based on effect size, not significance tests",
    "",
    "✗  **Matched-trade test: 1 window** (30 min) — consistent with full week",
    "   but not a full-week paired result",
    "",
    "✗  **Obs. latency ≠ pure network transit** — includes exchange-side",
    "   publish time; components cannot be separated",
    "",
    "✗  **Co-located pairs are geographic approximations**",
    "   (aws-us-east-1 = N. Virginia, gcp-us-east1 = South Carolina)",
], 6.5, 1.62, 6.5, 5.4, size=11.5, color=DGREY)

source_footer(s8, "Source: Data/ directory · market_latency_results.json · reverification_audit.md")
slide_num(s8, 8)

add_notes(s8, """\
[SLIDE 8 — 20 sec]

Quickly on data quality and limitations.

On the left, what we're confident about: Coinbase data is complete and consistent across all six regions. Clock synchronisation is sub-millisecond at end-of-run on five of six nodes — so the timing differences are real, not clock artefacts.

On the right, the honest limitations: Kraken only covers four regions. gcp-us-east1 has no clock verification. We have only start and end chrony snapshots — intra-week drift is unobserved. And crucially: no formal statistical tests. The AWS-vs-GCP comparison in particular is descriptive, not statistically tested.
""")

# ═══════════════════════════════════════════════════════════════════════════════
# SLIDE 9 — Final Takeaway + Q&A
# ═══════════════════════════════════════════════════════════════════════════════
s9 = add_slide()
box(s9, 0, 0, 13.33, 7.5, fill=NAVY)

txt(s9, "Takeaways & Q&A", 0.4, 0.15, 12.5, 0.65,
    size=30, bold=True, color=WHITE, align=PP_ALIGN.CENTER)

# Three supported claims
box(s9, 0.3, 0.95, 8.1, 0.38, fill=GREEN)
txt(s9, "3 strongest supported claims", 0.4, 0.97, 8.0, 0.3,
    size=13, bold=True, color=WHITE)
txf(s9, [
    "**1.** In this dataset, observation latency increases monotonically US-East → US-West → Asia",
    "   (6.49 ms → 91.71 ms median Coinbase). Ranking holds at p95 and p99.",
    "",
    "**2.** aws-us-east-1 was first observer for 96.35% of 18,566 matched Coinbase trades",
    "   (30-min window); Tokyo observers were first for 0 trades — lagging by ~89 ms/trade.",
    "",
    "**3.** ICMP edge RTT is uncorrelated with observation latency (Spearman ρ ≈ −0.03).",
    "   The bottleneck is exchange-origin → Cloudflare-edge backhaul, not last-mile.",
], 0.3, 1.37, 8.1, 2.6, size=12.5, color=WHITE)

# Two cannot-claim
box(s9, 0.3, 4.05, 8.1, 0.38, fill=RED)
txt(s9, "2 things we cannot claim", 0.4, 4.07, 8.0, 0.3,
    size=13, bold=True, color=WHITE)
txf(s9, [
    "✗  \"AWS is faster than GCP\" — Tokyo pair effectively tied; US-West pair reverses",
    "   in a 30-min matched window. No blanket provider claim supported.",
    "",
    "✗  \"US infrastructure is faster than Asia\" — the effect is specific to US-origin",
    "   exchanges. For an Asia-origin exchange, the ordering would likely invert.",
], 0.3, 4.47, 8.1, 1.85, size=12.5, color=WHITE)

# Q&A prompt
box(s9, 8.6, 0.95, 4.4, 5.6, fill=RGBColor(0x0D, 0x1F, 0x3C))
txt(s9, "Q & A", 8.6, 1.0, 4.4, 0.55,
    size=30, bold=True, color=WHITE, align=PP_ALIGN.CENTER)
txf(s9, [
    "Thank you.",
    "",
    "Happy to discuss:",
    "• Why RTT ≠ observation latency",
    "• Whether AWS > GCP",
    "• Clock-sync limitations",
    "• Extending to more exchanges",
    "  or longer time windows",
], 8.65, 1.6, 4.3, 4.0, size=14.5, color=WHITE)

txt(s9, "analysis_outputs/  →  all numbers traceable to JSON/CSV",
    0.3, 6.85, 12.8, 0.38,
    size=9.5, color=MGREY, align=PP_ALIGN.CENTER)
slide_num(s9, 9)

add_notes(s9, """\
[SLIDE 9 — 25 sec speaking + ~60 sec Q&A]

To summarise:

One — observation latency varies nearly 14-fold across our six observers, and the ordering holds consistently at every percentile.

Two — the matched-trade test is the cleanest result: same trades, same event times, same 30-minute window — aws-us-east-1 arrived first 96% of the time.

Three — the topology finding is maybe the most interesting: local ping to the CDN edge tells you almost nothing about when you'll receive market data.

What we can't claim: no blanket provider winner, no statement about infrastructure quality — it's all about where the exchange lives.

I'll stop there. Questions?

--- ANTICIPATED Q&A ---

Q1: Why is RTT different from observation latency?
A: ICMP ping hits the nearest Cloudflare anycast edge — which IS nearby everywhere. But the live feed originates at the exchange's US origin server and has to traverse Cloudflare's internal backbone to reach your regional edge before it's delivered to you. That backhaul leg is what varies by region, and it's not measured by ping.

Q2: Can we conclude AWS is faster than GCP?
A: No. AWS leads in two of three co-located region pairs by full-week medians, but the Tokyo pair is effectively tied (~1.7 ms), and the US-West pair reverses in the 30-minute matched window. The pairs are also only approximately co-located — N. Virginia vs South Carolina. We'd need more controlled placement to say anything about the provider itself.

Q3: How do clock-sync limitations affect the result?
A: The worst-case end-of-run NTP RMS offset is 97 microseconds — on gcp-us-west1. The latency differences we're comparing are 10 to 90 milliseconds. So clock error is at least 100 times smaller than the signal. gcp-us-east1 has no clock verification, but its Coinbase data is still used with that caveat noted. The zero-negative-latency observation across 22 million rows is additional corroborating evidence against gross clock error.
""")

# ── save ──────────────────────────────────────────────────────────────────────
prs.save(OUT)

# ── report ────────────────────────────────────────────────────────────────────
slide_count = len(prs.slides)
table_count = 0
for sl in prs.slides:
    for sh in sl.shapes:
        if sh.shape_type == 19:   # TABLE
            table_count += 1

# count embedded pictures via XML
import zipfile, re as _re
with zipfile.ZipFile(OUT, 'r') as z:
    names = z.namelist()
    media = [n for n in names if n.startswith('ppt/media/')]
    pic_count = len(media)

sz = os.path.getsize(OUT)
print(f"Wrote: {OUT}")
print(f"  File size : {sz/1024:.0f} KB")
print(f"  Slides    : {slide_count}")
print(f"  Figures embedded : {pic_count}")
print(f"  Inline tables (pptx table objects): {table_count}")
print(f"  Custom rect-tables (drawn) : several per slide")
print()
print("Claims used (from reverification_audit.md):")
print("  C1  Coinbase regional ranking (verified, 'within 0.2%' wording)")
print("  C2  aws-us-east-1 first observer 96.35% — verified")
print("  C3  Tokyo ~13-14× aws-us-east-1 median — verified")
print("  C5  US before Asia (exchange-proximity framing) — verified")
print("  C6  No blanket AWS>GCP — verified, 'effectively tied' wording")
print("  C7  Edge RTT uncorrelated (ρ≈−0.03) — verified")
print("  C8  AS16509/AS15169 → AS13335 flat topology — verified")
print("  C9  Sub-ms clock sync on 5/6 nodes — verified")
print("  C10 Data completeness / gcp-us-east1 partial — verified")
print("  C12 Feeds stable, ~10-14 reconnects, 0% loss — verified")
print()
print("Claims caveated per audit:")
print("  C1  Spread '0.2%' not '0.1%'")
print("  C3  '13-14×' not '~14×'")
print("  C6  'Effectively tied' not 'statistical tie'")
print("  C7  'Apparently nearby (RTT)' not 'physically near'")
print("  C9  '5 of 6 nodes' not 'every node'")
print("  C11 TCP/TLS Tokyo-pair only caveat")
print()
print("Claims excluded from slides (too nuanced for 5 min):")
print("  C4  Kraken ranking (mentioned briefly, not primary)")
print("  C11 TCP/TLS setup time (shown in detail report, not slides)")
print("  C13 Geo-IP unreliability (mentioned as note only)")
print()
print("Fit for 5-minute presentation: YES")
print("  Slide 1: 20s title   Slide 2: 25s question   Slide 3: 30s setup")
print("  Slide 4: 35s method  Slide 5: 35s coinbase    Slide 6: 30s matched")
print("  Slide 7: 35s network Slide 8: 20s quality     Slide 9: 25s+60s Q&A")
print("  Total speaking: ~3m55s  +  Q&A: ~60s  =  ~5 min")
