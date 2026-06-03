#!/usr/bin/env python3
"""Generate Detailed_Complete_Analysis_Report.pdf using reportlab.
Parses the Markdown source and renders it with embedded PNG figures.
"""
import os, re
from reportlab.lib.pagesizes import LETTER
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.lib import colors
from reportlab.platypus import (SimpleDocTemplate, Paragraph, Spacer,
                                 Table, TableStyle, Image, HRFlowable,
                                 PageBreak, KeepTogether)
from reportlab.lib.enums import TA_LEFT, TA_CENTER, TA_RIGHT, TA_JUSTIFY
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

BASE = os.path.dirname(os.path.abspath(__file__))
PLOTS = os.path.join(BASE, "plots")
MD   = os.path.join(BASE, "Detailed_Complete_Analysis_Report.md")
OUT  = os.path.join(BASE, "Detailed_Complete_Analysis_Report.pdf")

# ── styles ────────────────────────────────────────────────────────────────────
ss = getSampleStyleSheet()

def mk_style(name, parent='Normal', **kw):
    s = ParagraphStyle(name, parent=ss[parent])
    for k, v in kw.items(): setattr(s, k, v)
    return s

NAVY  = colors.HexColor('#1F3864')
BLUE2 = colors.HexColor('#1F4E79')
BLUE3 = colors.HexColor('#2F5496')
GREY  = colors.HexColor('#555555')
LGREY = colors.HexColor('#F2F2F2')
CODE_BG = colors.HexColor('#F5F5F5')

sNormal   = mk_style('MyNormal',   fontSize=10.5, leading=14, spaceAfter=4)
sTitle    = mk_style('MyTitle',    fontSize=22, leading=26, textColor=NAVY,
                     alignment=TA_CENTER, spaceAfter=12, fontName='Helvetica-Bold')
sSubtitle = mk_style('MySub',      fontSize=15, leading=19, textColor=BLUE2,
                     alignment=TA_CENTER, spaceAfter=8,  fontName='Helvetica-BoldOblique')
sMeta     = mk_style('MyMeta',     fontSize=10, leading=13, alignment=TA_CENTER,
                     textColor=GREY, spaceAfter=4)
sH1       = mk_style('MyH1',       fontSize=16, leading=20, textColor=NAVY,
                     fontName='Helvetica-Bold', spaceBefore=14, spaceAfter=6)
sH2       = mk_style('MyH2',       fontSize=13, leading=17, textColor=BLUE2,
                     fontName='Helvetica-Bold', spaceBefore=10, spaceAfter=4)
sH3       = mk_style('MyH3',       fontSize=11.5, leading=15, textColor=BLUE3,
                     fontName='Helvetica-Bold', spaceBefore=7, spaceAfter=3)
sH4       = mk_style('MyH4',       fontSize=10.5, leading=14, textColor=BLUE3,
                     fontName='Helvetica-BoldOblique', spaceBefore=5, spaceAfter=2)
sBullet   = mk_style('MyBullet',   leftIndent=14, bulletIndent=0,
                     fontSize=10.5, leading=13, spaceAfter=2,
                     bulletText='•')
sNum      = mk_style('MyNum',      leftIndent=18, fontSize=10.5, leading=13, spaceAfter=2)
sNote     = mk_style('MyNote',     fontSize=9, leading=12, textColor=GREY,
                     leftIndent=14, italic=True, spaceAfter=4)
sCaption  = mk_style('MyCaption',  fontSize=9, leading=11, textColor=GREY,
                     alignment=TA_CENTER, fontName='Helvetica-Oblique', spaceAfter=10)
sCode     = mk_style('MyCode',     fontName='Courier', fontSize=8.5, leading=11,
                     leftIndent=18, backColor=CODE_BG, spaceAfter=6)
sBold     = mk_style('MyBold',     fontName='Helvetica-Bold', fontSize=10.5, leading=14, spaceAfter=4)

def escape(t):
    """Escape characters for ReportLab XML."""
    return t.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')

def md_inline(t):
    """Convert inline markdown to reportlab XML-safe markup."""
    t = escape(t)
    # bold+italic
    t = re.sub(r'\*\*\*(.+?)\*\*\*', r'<b><i>\1</i></b>', t)
    # bold
    t = re.sub(r'\*\*(.+?)\*\*',     r'<b>\1</b>', t)
    # italic
    t = re.sub(r'\*([^*\n]+?)\*',    r'<i>\1</i>', t)
    # code
    t = re.sub(r'`([^`]+?)`',
               r'<font face="Courier" size="9" color="#333333">\1</font>', t)
    return t

# ── table builder ─────────────────────────────────────────────────────────────
def build_table(tbl_lines):
    rows = []
    for line in tbl_lines:
        line = line.strip()
        if re.match(r'^\|?\s*[-:]+[-| :]*$', line): continue
        if '|' not in line: continue
        cells = [c.strip() for c in line.strip('|').split('|')]
        rows.append(cells)
    if not rows: return None
    ncols = max(len(r) for r in rows)

    data = []
    for ri, rdata in enumerate(rows):
        row = []
        for ci in range(ncols):
            raw = rdata[ci] if ci < len(rdata) else ''
            raw = escape(raw)
            raw = re.sub(r'\*\*(.+?)\*\*', r'<b>\1</b>', raw)
            raw = re.sub(r'`([^`]+?)`',
                         r'<font face="Courier" size="8">\1</font>', raw)
            style = ss['Normal'].clone('tc')
            style.fontSize = 8.5; style.leading = 11; style.wordWrap = 'CJK'
            if ri == 0:
                style.fontName = 'Helvetica-Bold'
            p = Paragraph(raw, style)
            row.append(p)
        data.append(row)

    col_w = (6.5 * inch) / ncols
    t = Table(data, colWidths=[col_w] * ncols, repeatRows=1)
    ts = TableStyle([
        ('GRID',        (0, 0), (-1, -1), 0.4, colors.grey),
        ('BACKGROUND',  (0, 0), (-1,  0), LGREY),
        ('VALIGN',      (0, 0), (-1, -1), 'TOP'),
        ('TOPPADDING',  (0, 0), (-1, -1), 3),
        ('BOTTOMPADDING',(0, 0), (-1, -1), 3),
        ('LEFTPADDING', (0, 0), (-1, -1), 4),
        ('RIGHTPADDING',(0, 0), (-1, -1), 4),
    ])
    t.setStyle(ts)
    return t

# ── figure map ────────────────────────────────────────────────────────────────
FIGURE_MAP = {
    'fig1': ('fig1_coinbase_median_p95_by_region.png',
             'Figure 1. Coinbase BTC-USD observation latency median and p95 by region '
             '(n ≈ 3.73M rows/region, 7-day run). Orange = AWS, blue = GCP. Supports C1, C3.'),
    'fig2': ('fig2_coinbase_latency_cdf.png',
             'Figure 2. Empirical CDFs of Coinbase observation latency per region (0–250 ms shown). '
             'US-region curves lie below Asia-region curves throughout. Supports C1, C5.'),
    'fig3': ('fig3_kraken_median_p95_by_region.png',
             'Figure 3. Kraken BTC/USD observation latency for 4 of 6 regions. '
             'gcp-asia-northeast1 and gcp-us-east1 absent. Supports C4.'),
    'fig4': ('fig4_aws_vs_gcp_by_locality.png',
             'Figure 4. Coinbase median observation latency for co-located AWS/GCP pairs. '
             'No blanket provider advantage is supported. Supports C6.'),
    'fig5': ('fig5_edgeRTT_vs_obslatency.png',
             'Figure 5. Edge ICMP RTT vs Coinbase observation latency (Spearman ρ ≈ −0.03). '
             'Edge RTT does not predict observation latency. Supports C7.'),
    'fig6': ('fig6_first_observer_share.png',
             'Figure 6. Matched-trade first-observer share (n = 18,566 trades, 30-min window). '
             'aws-us-east-1 first for 96.35% of trades. Supports C2.'),
    'fig7': ('fig7_tcp_tls_connect_by_region.png',
             'Figure 7. Median TCP+TLS connection-setup time by region. '
             'AWS 17–24 ms vs GCP 57–82 ms. Reconnect cost only. Supports C11.'),
    'fig8': ('fig8_coinbase_boxplot.png',
             'Figure 8. Coinbase observation-latency box plots (IQR box, p5–p95 whiskers, '
             'values above 300 ms excluded). Supports C1, C3.'),
}

def figure_for_path(path):
    for key, (fname, cap) in FIGURE_MAP.items():
        if key in path.lower() or fname in path:
            return fname, cap
    return None, None

# ── parser ────────────────────────────────────────────────────────────────────
def parse(md_path):
    with open(md_path, encoding='utf-8') as f:
        lines = f.readlines()

    story = []
    i = 0
    tbl_buf  = []
    in_tbl   = False
    code_buf = []
    in_code  = False
    num_ctr  = 0

    while i < len(lines):
        raw  = lines[i]
        line = raw.rstrip('\n')

        # code block
        if line.strip().startswith('```'):
            if in_code:
                in_code = False
                for cl in code_buf:
                    story.append(Paragraph(escape(cl), sCode))
                story.append(Spacer(1, 4))
                code_buf = []
            else:
                in_code = True; code_buf = []
            i += 1; continue
        if in_code:
            code_buf.append(line); i += 1; continue

        # table
        is_tbl = line.startswith('|') or re.match(r'^\s*\|', line)
        if is_tbl:
            tbl_buf.append(line); in_tbl = True; i += 1; continue
        if in_tbl and not is_tbl:
            t = build_table(tbl_buf)
            if t:
                story.append(KeepTogether([t, Spacer(1, 6)]))
            tbl_buf = []; in_tbl = False
            num_ctr = 0

        # blank
        if not line.strip():
            story.append(Spacer(1, 4)); i += 1; continue

        # HR
        if re.match(r'^-{3,}\s*$', line.strip()):
            story.append(HRFlowable(width='100%', thickness=0.5,
                                    color=colors.lightgrey, spaceAfter=6))
            i += 1; continue

        # headings
        m = re.match(r'^(#{1,4})\s+(.*)', line)
        if m:
            lvl = len(m.group(1))
            txt = md_inline(m.group(2).strip())
            st  = [sH1, sH2, sH3, sH4][min(lvl-1, 3)]
            story.append(Paragraph(txt, st))
            i += 1; num_ctr = 0; continue

        # page break marker
        if line.strip() == '---pagebreak---':
            story.append(PageBreak()); i += 1; continue

        # image / figure
        img_m = re.match(r'^!\[([^\]]*)\]\(([^)]+)\)', line.strip())
        if img_m:
            path = img_m.group(2)
            fname, cap = figure_for_path(path)
            if fname:
                full = os.path.join(PLOTS, fname)
                if os.path.exists(full):
                    img = Image(full, width=5.5*inch, height=3.6*inch,
                                kind='proportional')
                    story.append(Spacer(1, 8))
                    story.append(KeepTogether([img, Paragraph(cap, sCaption)]))
            i += 1; continue

        # blockquote
        bq_m = re.match(r'^>\s*(.*)', line)
        if bq_m:
            story.append(Paragraph(md_inline(bq_m.group(1)), sNote))
            i += 1; continue

        # bullet
        if re.match(r'^[-*]\s+', line.strip()):
            txt = re.sub(r'^[-*]\s+', '', line.strip())
            story.append(Paragraph('• ' + md_inline(txt), sBullet))
            i += 1; num_ctr = 0; continue

        # numbered list
        nl_m = re.match(r'^(\d+)\.\s+(.*)', line.strip())
        if nl_m:
            num_ctr += 1
            story.append(Paragraph(f'{num_ctr}. ' + md_inline(nl_m.group(2)), sNum))
            i += 1; continue
        else:
            num_ctr = 0

        # normal paragraph
        story.append(Paragraph(md_inline(line), sNormal))
        i += 1

    # flush trailing table
    if in_tbl and tbl_buf:
        t = build_table(tbl_buf)
        if t: story.append(KeepTogether([t, Spacer(1, 6)]))

    return story

# ── main ─────────────────────────────────────────────────────────────────────
def on_page(canvas, doc):
    canvas.saveState()
    canvas.setFont('Helvetica', 8)
    canvas.setFillColor(GREY)
    canvas.drawCentredString(4.25*inch, 0.5*inch,
        f'Geodistributed Market-Data Observation Latency — Page {doc.page}')
    canvas.restoreState()

def main():
    doc = SimpleDocTemplate(
        OUT,
        pagesize=LETTER,
        leftMargin=1*inch, rightMargin=1*inch,
        topMargin=1*inch, bottomMargin=0.75*inch,
        title='Empirical Analysis of Geodistributed Market-Data Observation Latency',
        author='CS252 Project',
    )

    story = []

    # title page
    story += [
        Spacer(1, 1.5*inch),
        Paragraph('Empirical Analysis of Geodistributed<br/>Market-Data Observation Latency<br/>and Interdomain Topology', sTitle),
        Spacer(1, 0.2*inch),
        Paragraph('Detailed Empirical Analysis Report', sSubtitle),
        Spacer(1, 0.3*inch),
        Paragraph('Dataset: End-of-Day Geodistributed Market Data Observation Study', sMeta),
        Paragraph('Run identifier: final-week-20260522-164156', sMeta),
        Paragraph('Collection window: 2026-05-22 23:45 UTC – 2026-05-29 23:52 UTC (~168 hours)', sMeta),
        Paragraph('Date generated: 2026-06-02', sMeta),
        Paragraph('Exchanges: Coinbase Advanced Trade (BTC-USD), Kraken (BTC/USD where available)', sMeta),
        Paragraph('Observers: 6 cloud instances — 3 AWS, 3 GCP', sMeta),
        Spacer(1, 0.4*inch),
        Paragraph(
            '<i>All numerical values are traceable to market_latency_results.json, '
            'network_probe_results.json, matched_pairs_results.json, and region_comparison.csv. '
            'Claim wording follows reverification_audit.md. Raw data and scripts were not modified.</i>',
            sNote),
        PageBreak(),
    ]

    story += parse(MD)
    doc.build(story, onFirstPage=on_page, onLaterPages=on_page)

    from reportlab.platypus import SimpleDocTemplate as SDT
    print(f'Wrote: {OUT}')
    sz = os.path.getsize(OUT)
    print(f'  Size: {sz/1024:.0f} KB')

if __name__ == '__main__':
    main()
