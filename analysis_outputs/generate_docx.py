#!/usr/bin/env python3
"""Generate upload-ready DOCX files from the Final_*.md source files.
Reads only from analysis_outputs/; does not touch Data/ or scripts/.
"""
import os, re
from docx import Document
from docx.shared import Pt, RGBColor, Inches
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

OUT = os.path.dirname(os.path.abspath(__file__))

DOCS = [
    ("Final_Executive_Summary",        "Final_Executive_Summary.md"),
    ("Final_Empirical_Claims",         "Final_Empirical_Claims.md"),
    ("Final_Data_Quality_Report",      "Final_Data_Quality_Report.md"),
    ("Final_Methodology_and_Limitations", "Final_Methodology_and_Limitations.md"),
    ("Final_Figures_and_Tables_Guide", "Final_Figures_and_Tables_Guide.md"),
    ("Final_Complete_Report",          "Final_Complete_Report.md"),
]

def style_doc(doc):
    """Apply consistent base styling."""
    style = doc.styles['Normal']
    style.font.name = 'Calibri'
    style.font.size = Pt(11)
    for s_name, pt in [('Heading 1',16),('Heading 2',13),('Heading 3',11)]:
        s = doc.styles[s_name]
        s.font.size = Pt(pt)
        s.font.bold = True
        s.font.color.rgb = RGBColor(0x1F, 0x45, 0x7C)

def set_table_style(table):
    table.style = 'Table Grid'
    for row in table.rows:
        for cell in row.cells:
            for para in cell.paragraphs:
                para.paragraph_format.space_before = Pt(2)
                para.paragraph_format.space_after = Pt(2)
                for run in para.runs:
                    run.font.size = Pt(9.5)

def add_header_row_style(table):
    """Bold the first row of a table."""
    if table.rows:
        for cell in table.rows[0].cells:
            for para in cell.paragraphs:
                for run in para.runs:
                    run.bold = True

def parse_table(lines):
    """Parse a markdown table block into rows of lists."""
    rows = []
    for line in lines:
        line = line.strip()
        if not line or set(line.replace('|','').replace('-','').replace(':','').strip()) == set():
            continue
        if re.match(r'^\|?\s*[-:]+\s*\|', line):
            continue
        parts = [c.strip() for c in line.strip('|').split('|')]
        rows.append(parts)
    return rows

def md_to_doc(md_path, doc):
    style_doc(doc)
    with open(md_path, encoding='utf-8') as f:
        content = f.read()

    lines = content.split('\n')
    i = 0
    while i < len(lines):
        line = lines[i]

        # Heading
        m = re.match(r'^(#{1,4})\s+(.*)', line)
        if m:
            level = len(m.group(1))
            text = m.group(2).strip()
            h_name = {1:'Heading 1', 2:'Heading 2', 3:'Heading 3', 4:'Heading 4'}.get(level,'Heading 3')
            p = doc.add_heading(text, level=min(level, 4))
            i += 1
            continue

        # Table block
        if line.startswith('|') or (i+1 < len(lines) and lines[i+1].startswith('|')):
            if '|' in line:
                tbl_lines = []
                while i < len(lines) and ('|' in lines[i] or (lines[i].strip() and re.match(r'^\|?\s*[-:]+', lines[i]))):
                    tbl_lines.append(lines[i])
                    i += 1
                rows = parse_table(tbl_lines)
                if rows and any(r for r in rows):
                    ncols = max(len(r) for r in rows)
                    table = doc.add_table(rows=len(rows), cols=ncols)
                    table.style = 'Table Grid'
                    for ri, row_data in enumerate(rows):
                        for ci, cell_text in enumerate(row_data):
                            if ci < ncols:
                                cell = table.cell(ri, ci)
                                cell_text = re.sub(r'\*\*(.*?)\*\*', r'\1', cell_text)
                                cell_text = re.sub(r'\*(.*?)\*', r'\1', cell_text)
                                cell_text = re.sub(r'`(.*?)`', r'\1', cell_text)
                                p = cell.paragraphs[0]
                                run = p.add_run(cell_text)
                                run.font.size = Pt(9.5)
                                if ri == 0:
                                    run.bold = True
                    doc.add_paragraph()
                continue

        # Fenced code block
        if line.strip().startswith('```'):
            code_lines = []
            i += 1
            while i < len(lines) and not lines[i].strip().startswith('```'):
                code_lines.append(lines[i])
                i += 1
            i += 1
            p = doc.add_paragraph()
            p.style = 'No Spacing'
            run = p.add_run('\n'.join(code_lines))
            run.font.name = 'Courier New'
            run.font.size = Pt(9)
            run.font.color.rgb = RGBColor(0x33, 0x33, 0x33)
            doc.add_paragraph()
            continue

        # Bullet list
        if line.strip().startswith('- '):
            p = doc.add_paragraph(style='List Bullet')
            raw = line.strip()[2:]
            add_inline_md(p, raw)
            i += 1
            continue

        # Numbered list
        m = re.match(r'^\d+\.\s+(.*)', line.strip())
        if m:
            p = doc.add_paragraph(style='List Number')
            add_inline_md(p, m.group(1))
            i += 1
            continue

        # Horizontal rule
        if re.match(r'^---+\s*$', line.strip()):
            doc.add_paragraph()
            i += 1
            continue

        # Blank line
        if not line.strip():
            i += 1
            continue

        # Regular paragraph
        p = doc.add_paragraph()
        add_inline_md(p, line)
        i += 1

def add_inline_md(para, text):
    """Parse inline bold/italic/code and add runs to para."""
    pattern = re.compile(r'(\*\*\*.*?\*\*\*|\*\*.*?\*\*|\*.*?\*|`.*?`|~~.*?~~)')
    parts = pattern.split(text)
    for part in parts:
        if part.startswith('***') and part.endswith('***'):
            run = para.add_run(part[3:-3])
            run.bold = True; run.italic = True
        elif part.startswith('**') and part.endswith('**'):
            run = para.add_run(part[2:-2])
            run.bold = True
        elif part.startswith('*') and part.endswith('*') and len(part) > 2:
            run = para.add_run(part[1:-1])
            run.italic = True
        elif part.startswith('`') and part.endswith('`'):
            run = para.add_run(part[1:-1])
            run.font.name = 'Courier New'
            run.font.size = Pt(9.5)
            run.font.color.rgb = RGBColor(0x44, 0x44, 0x44)
        elif part.startswith('~~') and part.endswith('~~'):
            run = para.add_run(part[2:-2])
        else:
            if part:
                para.add_run(part)

def build_docx(name, md_name):
    md_path = os.path.join(OUT, md_name)
    docx_path = os.path.join(OUT, name + '.docx')
    doc = Document()

    # Set margins
    section = doc.sections[0]
    section.page_width  = Inches(8.5)
    section.page_height = Inches(11)
    section.left_margin   = Inches(1.1)
    section.right_margin  = Inches(1.1)
    section.top_margin    = Inches(1.0)
    section.bottom_margin = Inches(1.0)

    md_to_doc(md_path, doc)
    doc.save(docx_path)
    print(f"Wrote {docx_path}")

if __name__ == '__main__':
    for name, md_name in DOCS:
        build_docx(name, md_name)
    print("All DOCX files written.")
