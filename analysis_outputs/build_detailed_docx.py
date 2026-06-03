#!/usr/bin/env python3
"""Build Detailed_Complete_Analysis_Report.docx with embedded figures."""
import os, re
from docx import Document
from docx.shared import Pt, RGBColor, Inches, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.style import WD_STYLE_TYPE
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

BASE = os.path.dirname(os.path.abspath(__file__))
PLOTS = os.path.join(BASE, "plots")
MD   = os.path.join(BASE, "Detailed_Complete_Analysis_Report.md")
OUT  = os.path.join(BASE, "Detailed_Complete_Analysis_Report.docx")

# ── helpers ──────────────────────────────────────────────────────────────────

def set_margins(doc, left=1.1, right=1.1, top=1.0, bottom=1.0):
    s = doc.sections[0]
    s.page_width  = Inches(8.5); s.page_height = Inches(11)
    s.left_margin   = Inches(left);  s.right_margin  = Inches(right)
    s.top_margin    = Inches(top);   s.bottom_margin = Inches(bottom)

def configure_styles(doc):
    n = doc.styles['Normal']
    n.font.name = 'Calibri'; n.font.size = Pt(11)

    for name, sz, color in [
        ('Heading 1', 18, 0x1F3864),
        ('Heading 2', 14, 0x1F4E79),
        ('Heading 3', 12, 0x2F5496),
        ('Heading 4', 11, 0x2F5496),
    ]:
        s = doc.styles[name]
        s.font.size  = Pt(sz)
        s.font.bold  = True
        s.font.color.rgb = RGBColor(*bytes.fromhex(f'{color:06x}'))
        s.paragraph_format.space_before = Pt(10 if sz >= 14 else 6)
        s.paragraph_format.space_after  = Pt(4)

def add_run_inline(para, text):
    """Parse **bold**, *italic*, `code` and append runs to para."""
    pat = re.compile(r'(\*\*\*.*?\*\*\*|\*\*.*?\*\*|\*[^*\n]+?\*|`[^`]+?`)')
    for seg in pat.split(text):
        if not seg: continue
        if seg.startswith('***') and seg.endswith('***'):
            r = para.add_run(seg[3:-3]); r.bold = r.italic = True
        elif seg.startswith('**') and seg.endswith('**'):
            r = para.add_run(seg[2:-2]); r.bold = True
        elif seg.startswith('*') and seg.endswith('*') and len(seg) > 2:
            r = para.add_run(seg[1:-1]); r.italic = True
        elif seg.startswith('`') and seg.endswith('`'):
            r = para.add_run(seg[1:-1])
            r.font.name = 'Courier New'; r.font.size = Pt(9.5)
            r.font.color.rgb = RGBColor(0x33, 0x33, 0x33)
        else:
            para.add_run(seg)

def add_para(doc, text, style='Normal', align=None):
    p = doc.add_paragraph(style=style)
    add_run_inline(p, text)
    if align: p.alignment = align
    p.paragraph_format.space_after = Pt(4)
    return p

def add_table_from_md(doc, tbl_lines):
    rows = []
    for line in tbl_lines:
        line = line.strip()
        if re.match(r'^\|?\s*[-:]+[-| :]*$', line): continue
        if '|' not in line: continue
        cells = [c.strip() for c in line.strip('|').split('|')]
        rows.append(cells)
    if not rows: return
    ncols = max(len(r) for r in rows)
    tbl = doc.add_table(rows=len(rows), cols=ncols)
    tbl.style = 'Table Grid'
    for ri, rdata in enumerate(rows):
        for ci in range(ncols):
            cell = tbl.cell(ri, ci)
            txt = rdata[ci] if ci < len(rdata) else ''
            txt = re.sub(r'\*\*(.*?)\*\*', r'\1', txt)
            txt = re.sub(r'\*(.*?)\*', r'\1', txt)
            txt = re.sub(r'`(.*?)`', r'\1', txt)
            p = cell.paragraphs[0]
            run = p.add_run(txt)
            run.font.size = Pt(9)
            if ri == 0:
                run.bold = True
                p.paragraph_format.space_before = Pt(2)
    doc.add_paragraph()

def add_figure(doc, img_name, caption_text):
    path = os.path.join(PLOTS, img_name)
    if not os.path.exists(path):
        doc.add_paragraph(f'[Figure not found: {img_name}]')
        return
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run()
    run.add_picture(path, width=Inches(5.5))
    cap = doc.add_paragraph(caption_text)
    cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    for run in cap.runs:
        run.font.size = Pt(9); run.italic = True
    cap.paragraph_format.space_after = Pt(10)

# ── title page ────────────────────────────────────────────────────────────────

def add_title_page(doc):
    doc.add_paragraph()
    doc.add_paragraph()
    t = doc.add_paragraph()
    t.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = t.add_run('Empirical Analysis of Geodistributed Market-Data\nObservation Latency and Interdomain Topology')
    r.font.size = Pt(22); r.bold = True; r.font.color.rgb = RGBColor(0x1F, 0x38, 0x64)

    doc.add_paragraph()
    s = doc.add_paragraph()
    s.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r2 = s.add_run('Detailed Empirical Analysis Report')
    r2.font.size = Pt(16); r2.italic = True; r2.font.color.rgb = RGBColor(0x1F, 0x4E, 0x79)

    doc.add_paragraph()
    for line in [
        'Dataset: End-of-Day Geodistributed Market Data Observation Study',
        'Run identifier: final-week-20260522-164156',
        'Collection window: 2026-05-22 23:45 UTC – 2026-05-29 23:52 UTC (~168 hours)',
        'Date generated: 2026-06-02',
        'Exchanges: Coinbase Advanced Trade (BTC-USD), Kraken (BTC/USD where available)',
        'Observers: 6 cloud instances — 3 AWS, 3 GCP',
    ]:
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r = p.add_run(line); r.font.size = Pt(11)

    doc.add_paragraph()
    note = doc.add_paragraph()
    note.alignment = WD_ALIGN_PARAGRAPH.CENTER
    rn = note.add_run(
        'All numerical values are traceable to market_latency_results.json,\n'
        'network_probe_results.json, matched_pairs_results.json, and region_comparison.csv.\n'
        'Claim wording follows reverification_audit.md. Raw data and scripts were not modified.'
    )
    rn.font.size = Pt(9); rn.italic = True; rn.font.color.rgb = RGBColor(0x44, 0x44, 0x44)
    doc.add_page_break()

# ── main parse loop ───────────────────────────────────────────────────────────

# Map figure alt-text substrings → (filename, caption)
FIGURE_MAP = {
    'fig1_coinbase_median_p95': (
        'fig1_coinbase_median_p95_by_region.png',
        'Figure 1. Coinbase BTC-USD observation latency (median and p95) by region over 7 days '
        '(n ≈ 3.73 M rows/region). Orange = AWS, blue = GCP. Supports C1, C3.'
    ),
    'fig2_coinbase_latency_cdf': (
        'fig2_coinbase_latency_cdf.png',
        'Figure 2. Empirical CDFs of Coinbase observation latency per region (0–250 ms shown). '
        'US-region curves lie below Asia-region curves throughout. Supports C1, C5.'
    ),
    'fig3_kraken_median_p95': (
        'fig3_kraken_median_p95_by_region.png',
        'Figure 3. Kraken BTC/USD observation latency for 4 of 6 regions. '
        'gcp-asia-northeast1 and gcp-us-east1 absent. Supports C4.'
    ),
    'fig4_aws_vs_gcp': (
        'fig4_aws_vs_gcp_by_locality.png',
        'Figure 4. Coinbase median observation latency for co-located AWS/GCP pairs. '
        'No blanket provider advantage supported. Supports C6.'
    ),
    'fig5_edgeRTT': (
        'fig5_edgeRTT_vs_obslatency.png',
        'Figure 5. Edge ICMP RTT vs Coinbase observation latency (Spearman ρ ≈ −0.03). '
        'RTT does not predict latency. Supports C7.'
    ),
    'fig6_first_observer': (
        'fig6_first_observer_share.png',
        'Figure 6. Matched-trade first-observer share (n = 18,566 trades, 30-min window). '
        'aws-us-east-1 first for 96.35% of trades. Supports C2.'
    ),
    'fig7_tcp_tls': (
        'fig7_tcp_tls_connect_by_region.png',
        'Figure 7. Median TCP+TLS connection-setup time by region. '
        'AWS 17–24 ms vs GCP 57–82 ms. Reconnect cost only. Supports C11.'
    ),
    'fig8_coinbase_boxplot': (
        'fig8_coinbase_boxplot.png',
        'Figure 8. Coinbase observation-latency box plots (IQR box, p5–p95 whiskers, '
        'values above 300 ms excluded). Supports C1, C3.'
    ),
}

def find_figure(alt_text, path_hint=''):
    # prefer matching on the path (filename), fall back to alt text
    combined = (path_hint + ' ' + alt_text).lower()
    for key, (fname, cap) in FIGURE_MAP.items():
        if key in combined or key in fname.lower():
            return fname, cap
    return None, None

def parse_and_build(doc, md_path):
    with open(md_path, encoding='utf-8') as f:
        lines = f.readlines()

    i = 0
    tbl_buf = []
    in_tbl  = False
    code_buf = []
    in_code  = False

    while i < len(lines):
        raw  = lines[i]
        line = raw.rstrip('\n')

        # ── code block ──
        if line.strip().startswith('```'):
            if in_code:
                in_code = False
                p = doc.add_paragraph()
                p.style = 'No Spacing'
                r = p.add_run('\n'.join(code_buf))
                r.font.name = 'Courier New'; r.font.size = Pt(9)
                r.font.color.rgb = RGBColor(0x33, 0x33, 0x33)
                code_buf = []; doc.add_paragraph(); i += 1; continue
            else:
                in_code = True; code_buf = []; i += 1; continue
        if in_code:
            code_buf.append(line); i += 1; continue

        # ── table ──
        is_tbl_line = line.startswith('|') or re.match(r'^\s*\|', line)
        if is_tbl_line:
            tbl_buf.append(line); in_tbl = True; i += 1; continue
        if in_tbl and not is_tbl_line:
            add_table_from_md(doc, tbl_buf)
            tbl_buf = []; in_tbl = False

        # ── blank ──
        if not line.strip(): i += 1; continue

        # ── HR ──
        if re.match(r'^-{3,}\s*$', line.strip()):
            doc.add_paragraph(); i += 1; continue

        # ── page break marker (title page only, skip) ──
        if '[PAGE_BREAK]' in line:
            doc.add_page_break(); i += 1; continue

        # ── headings ──
        m = re.match(r'^(#{1,4})\s+(.*)', line)
        if m:
            lvl = len(m.group(1))
            txt = m.group(2).strip()
            h = doc.add_heading(level=min(lvl, 4))
            add_run_inline(h, txt)
            i += 1; continue

        # ── image / figure ──
        img_m = re.match(r'^!\[([^\]]*)\]\(([^)]+)\)', line.strip())
        if img_m:
            alt   = img_m.group(1)
            path  = img_m.group(2)
            fname, cap = find_figure(alt, path)
            if fname:
                add_figure(doc, fname, cap)
            i += 1; continue

        # ── bullet ──
        if re.match(r'^[-*]\s+', line.strip()):
            txt = re.sub(r'^[-*]\s+', '', line.strip())
            p = doc.add_paragraph(style='List Bullet')
            add_run_inline(p, txt)
            i += 1; continue

        # ── numbered list ──
        nl_m = re.match(r'^\d+\.\s+(.*)', line.strip())
        if nl_m:
            p = doc.add_paragraph(style='List Number')
            add_run_inline(p, nl_m.group(1))
            i += 1; continue

        # ── blockquote (> ...) ──
        bq_m = re.match(r'^>\s*(.*)', line)
        if bq_m:
            p = doc.add_paragraph()
            p.paragraph_format.left_indent  = Inches(0.4)
            p.paragraph_format.space_before = Pt(4)
            r = p.add_run(bq_m.group(1))
            r.italic = True; r.font.color.rgb = RGBColor(0x55, 0x55, 0x55)
            i += 1; continue

        # ── normal paragraph ──
        p = doc.add_paragraph()
        add_run_inline(p, line)
        i += 1

    # flush trailing table
    if in_tbl and tbl_buf:
        add_table_from_md(doc, tbl_buf)

# ── main ─────────────────────────────────────────────────────────────────────

def main():
    doc = Document()
    set_margins(doc)
    configure_styles(doc)
    add_title_page(doc)
    parse_and_build(doc, MD)
    doc.save(OUT)

    # Stats
    paras  = [p for p in doc.paragraphs if p.text.strip()]
    tables = doc.tables
    imgs   = sum(1 for p in doc.paragraphs
                 for r in p.runs
                 if r._element.findall('.//{http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing}inline') or
                    r._element.findall('.//{http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing}anchor'))
    print(f'Wrote: {OUT}')
    print(f'  Paragraphs (non-empty): {len(paras)}')
    print(f'  Tables: {len(tables)}')
    print(f'  Runs with embedded pictures: (use img count below)')

    # Count actual pic elements
    body_xml = doc.element.body.xml
    pic_count = body_xml.count('<wp:inline')
    print(f'  Embedded figures: {pic_count}')

if __name__ == '__main__':
    main()
