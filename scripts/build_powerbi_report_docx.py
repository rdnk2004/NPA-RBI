"""
Generate a formal, plain-English Power BI Dashboard Report (.docx)
with embedded screenshots for all three dashboard pages.

Formatting requirements enforced:
- Font: Times New Roman throughout all body text, headings, tables, and headers/footers.
- Font color: Strict Black (#000000) everywhere, including headings and hyperlinks.
- No break lines: Zero horizontal rule borders (<w:pBdr>) or separator lines.
- Human-developed academic report prose with clear non-expert explanations.

Usage:
    python scripts/build_powerbi_report_docx.py
"""
from __future__ import annotations

import io
from pathlib import Path
from PIL import Image as PILImage
from docx import Document
from docx.enum.table import WD_ALIGN_VERTICAL, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.opc.constants import RELATIONSHIP_TYPE
from docx.shared import Inches, Pt, RGBColor

ROOT = Path(__file__).resolve().parents[1]
OUTPUT_DOCX = ROOT / "reports" / "NPA_EWS_PowerBI_Assignment_Report.docx"

SCREENSHOTS = {
    "page1": Path(
        r"C:\Users\New\.gemini\antigravity\brain\71ebe329-3284-4bc9-87cd-c9264ae6d587\.user_uploaded\media_1796100636061_058b778a.jpg"
    ),
    "page2": Path(
        r"C:\Users\New\.gemini\antigravity\brain\71ebe329-3284-4bc9-87cd-c9264ae6d587\.user_uploaded\media_1796100647037_9a01dffe.jpg"
    ),
    "page3": Path(
        r"C:\Users\New\.gemini\antigravity\brain\71ebe329-3284-4bc9-87cd-c9264ae6d587\.user_uploaded\media_1796100655331_70ef90d7.jpg"
    ),
}

DASHBOARD_URL = (
    "https://app.powerbi.com/view?r="
    "eyJrIjoiYjgwOTdmNDUtMGM5MS00OWFhLWFkNTctMmI5ZGVlNjdkMmQyIiwidCI6IjBjNzRkZTQ2LTJhMGUtNDg2MC1iZGE5LWYzNGUwN2I5MzFkNCJ9"
)

BLACK = RGBColor(0, 0, 0)


def _apply_font(run, *, size: int = 12, bold: bool = False, italic: bool = False, underline: bool = False) -> None:
    run.font.name = "Times New Roman"
    run.font.size = Pt(size)
    run.font.color.rgb = BLACK
    run.bold = bold
    run.italic = italic
    run.underline = underline
    rPr = run._r.get_or_add_rPr()
    rFonts = rPr.find(qn("w:rFonts"))
    if rFonts is None:
        rFonts = OxmlElement("w:rFonts")
        rPr.insert(0, rFonts)
    rFonts.set(qn("w:ascii"), "Times New Roman")
    rFonts.set(qn("w:hAnsi"), "Times New Roman")
    rFonts.set(qn("w:cs"), "Times New Roman")


def _configure_base_styles(doc: Document) -> None:
    normal = doc.styles["Normal"]
    normal.font.name = "Times New Roman"
    normal.font.size = Pt(12)
    normal.font.color.rgb = BLACK
    pf = normal.paragraph_format
    pf.line_spacing = 1.15
    pf.space_before = Pt(0)
    pf.space_after = Pt(6)


def _add_paragraph(
    doc: Document,
    text: str = "",
    *,
    size: int = 12,
    bold: bool = False,
    italic: bool = False,
    align: WD_ALIGN_PARAGRAPH = WD_ALIGN_PARAGRAPH.JUSTIFY,
    space_before: int = 0,
    space_after: int = 6,
    keep_with_next: bool = False,
):
    p = doc.add_paragraph()
    p.alignment = align
    p.paragraph_format.line_spacing = 1.15
    p.paragraph_format.space_before = Pt(space_before)
    p.paragraph_format.space_after = Pt(space_after)
    p.paragraph_format.keep_with_next = keep_with_next
    if text:
        r = p.add_run(text)
        _apply_font(r, size=size, bold=bold, italic=italic)
    return p


def _add_mixed_paragraph(
    doc: Document,
    segments: list[tuple[str, bool, bool]],
    *,
    size: int = 12,
    align: WD_ALIGN_PARAGRAPH = WD_ALIGN_PARAGRAPH.JUSTIFY,
    space_before: int = 0,
    space_after: int = 6,
):
    """Add a paragraph built from (text, bold, italic) tuples."""
    p = _add_paragraph(doc, "", align=align, space_before=space_before, space_after=space_after)
    for txt, is_bold, is_italic in segments:
        r = p.add_run(txt)
        _apply_font(r, size=size, bold=is_bold, italic=is_italic)
    return p


def _add_section_heading(doc: Document, text: str) -> None:
    _add_paragraph(
        doc,
        text,
        size=14,
        bold=True,
        align=WD_ALIGN_PARAGRAPH.LEFT,
        space_before=14,
        space_after=6,
        keep_with_next=True,
    )


def _add_sub_heading(doc: Document, text: str) -> None:
    _add_paragraph(
        doc,
        text,
        size=12,
        bold=True,
        align=WD_ALIGN_PARAGRAPH.LEFT,
        space_before=10,
        space_after=4,
        keep_with_next=True,
    )


def _add_bullet(doc: Document, lead: str, body: str) -> None:
    p = doc.add_paragraph(style="List Bullet")
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.paragraph_format.line_spacing = 1.15
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(4)
    if lead:
        r_lead = p.add_run(lead)
        _apply_font(r_lead, size=12, bold=True)
    r_body = p.add_run(body)
    _apply_font(r_body, size=12, bold=False)


def _add_hyperlink(paragraph, url: str, label: str, *, size: int = 11) -> None:
    """Insert an external clickable hyperlink styled strictly in black Times New Roman."""
    part = paragraph.part
    r_id = part.relate_to(url, RELATIONSHIP_TYPE.HYPERLINK, is_external=True)

    hyperlink = OxmlElement("w:hyperlink")
    hyperlink.set(qn("r:id"), r_id)

    new_run = OxmlElement("w:r")
    rPr = OxmlElement("w:rPr")

    rFonts = OxmlElement("w:rFonts")
    rFonts.set(qn("w:ascii"), "Times New Roman")
    rFonts.set(qn("w:hAnsi"), "Times New Roman")
    rFonts.set(qn("w:cs"), "Times New Roman")
    rPr.append(rFonts)

    color = OxmlElement("w:color")
    color.set(qn("w:val"), "000000")
    rPr.append(color)

    sz = OxmlElement("w:sz")
    sz.set(qn("w:val"), str(size * 2))
    rPr.append(sz)

    szCs = OxmlElement("w:szCs")
    szCs.set(qn("w:val"), str(size * 2))
    rPr.append(szCs)

    u = OxmlElement("w:u")
    u.set(qn("w:val"), "single")
    rPr.append(u)

    new_run.append(rPr)
    t = OxmlElement("w:t")
    t.text = label
    new_run.append(t)

    hyperlink.append(new_run)
    paragraph._p.append(hyperlink)


def _set_cell_margins(cell, top: int = 80, bottom: int = 80, left: int = 120, right: int = 120) -> None:
    tcPr = cell._tc.get_or_add_tcPr()
    tcMar = parse_xml(
        f'<w:tcMar {nsdecls("w")}>'
        f'<w:top w:w="{top}" w:type="dxa"/>'
        f'<w:bottom w:w="{bottom}" w:type="dxa"/>'
        f'<w:left w:w="{left}" w:type="dxa"/>'
        f'<w:right w:w="{right}" w:type="dxa"/>'
        f"</w:tcMar>"
    )
    tcPr.append(tcMar)


def _set_cell_shading(cell, fill_hex: str) -> None:
    tcPr = cell._tc.get_or_add_tcPr()
    shd = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{fill_hex}"/>')
    tcPr.append(shd)


def _set_table_borders(table, border_color: str = "B0B0B0") -> None:
    tblPr = table._tbl.tblPr
    borders = parse_xml(
        f'<w:tblBorders {nsdecls("w")}>'
        f'<w:top w:val="single" w:sz="6" w:space="0" w:color="{border_color}"/>'
        f'<w:bottom w:val="single" w:sz="6" w:space="0" w:color="{border_color}"/>'
        f'<w:left w:val="single" w:sz="4" w:space="0" w:color="{border_color}"/>'
        f'<w:right w:val="single" w:sz="4" w:space="0" w:color="{border_color}"/>'
        f'<w:insideH w:val="single" w:sz="4" w:space="0" w:color="{border_color}"/>'
        f'<w:insideV w:val="single" w:sz="4" w:space="0" w:color="{border_color}"/>'
        f"</w:tblBorders>"
    )
    tblPr.append(borders)


def _add_styled_table(
    doc: Document,
    headers: list[str],
    rows: list[list[str]],
    col_widths: list[float],
    *,
    font_size: int = 11,
) -> None:
    table = doc.add_table(rows=len(rows) + 1, cols=len(headers))
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    _set_table_borders(table, "808080")

    # Header row
    hdr_cells = table.rows[0].cells
    trPr = table.rows[0]._tr.get_or_add_trPr()
    trPr.append(OxmlElement("w:tblHeader"))
    for idx, text in enumerate(headers):
        cell = hdr_cells[idx]
        cell.width = Inches(col_widths[idx])
        cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
        _set_cell_margins(cell, top=90, bottom=90, left=110, right=110)
        _set_cell_shading(cell, "EDEDED")
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(0)
        p.paragraph_format.line_spacing = 1.1
        r = p.add_run(text)
        _apply_font(r, size=font_size, bold=True)

    # Data rows
    for r_idx, row_vals in enumerate(rows, start=1):
        row = table.rows[r_idx]
        trPr_r = row._tr.get_or_add_trPr()
        trPr_r.append(OxmlElement("w:cantSplit"))
        for c_idx, val in enumerate(row_vals):
            cell = row.cells[c_idx]
            cell.width = Inches(col_widths[c_idx])
            cell.vertical_alignment = WD_ALIGN_VERTICAL.TOP
            _set_cell_margins(cell, top=70, bottom=70, left=110, right=110)
            p = cell.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(0)
            p.paragraph_format.line_spacing = 1.1
            r = p.add_run(val)
            _apply_font(r, size=font_size, bold=(c_idx == 0))

    _add_paragraph(doc, "", space_before=0, space_after=4)


def _add_figure(doc: Document, img_path: Path, caption_text: str) -> None:
    if not img_path.exists():
        raise FileNotFoundError(f"Missing dashboard screenshot: {img_path}")
    buf = io.BytesIO()
    with PILImage.open(img_path) as im:
        im.convert("RGB").save(buf, format="PNG")
    buf.seek(0)
    p_img = doc.add_paragraph()
    p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_img.paragraph_format.space_before = Pt(8)
    p_img.paragraph_format.space_after = Pt(4)
    p_img.paragraph_format.keep_with_next = True
    run_img = p_img.add_run()
    run_img.add_picture(buf, width=Inches(6.5))

    _add_paragraph(
        doc,
        caption_text,
        size=10,
        bold=True,
        italic=True,
        align=WD_ALIGN_PARAGRAPH.CENTER,
        space_before=0,
        space_after=10,
    )


def _add_page_number_footer(section) -> None:
    footer = section.footer
    p = footer.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(0)

    r_lbl = p.add_run("Nikhil Krishna R D (MSCCS2521)  |  Page ")
    _apply_font(r_lbl, size=10)

    fldSimple = OxmlElement("w:fldSimple")
    fldSimple.set(qn("w:instr"), "PAGE")
    r_pg = OxmlElement("w:r")
    rPr = OxmlElement("w:rPr")
    rFonts = OxmlElement("w:rFonts")
    rFonts.set(qn("w:ascii"), "Times New Roman")
    rFonts.set(qn("w:hAnsi"), "Times New Roman")
    color = OxmlElement("w:color")
    color.set(qn("w:val"), "000000")
    sz = OxmlElement("w:sz")
    sz.set(qn("w:val"), "20")
    rPr.extend([rFonts, color, sz])
    r_pg.append(rPr)
    fldSimple.append(r_pg)
    p._p.append(fldSimple)


def build_report() -> Path:
    OUTPUT_DOCX.parent.mkdir(parents=True, exist_ok=True)
    doc = Document()
    _configure_base_styles(doc)

    # Letter page with 1.0 in margins -> 6.5 in printable width
    for sec in doc.sections:
        sec.page_width = Inches(8.5)
        sec.page_height = Inches(11.0)
        sec.top_margin = Inches(0.9)
        sec.bottom_margin = Inches(0.9)
        sec.left_margin = Inches(1.0)
        sec.right_margin = Inches(1.0)
        _add_page_number_footer(sec)

    # ------------------------------------------------------------------
    # TITLE & ASSIGNMENT IDENTIFICATION BLOCK (NO HORIZONTAL LINES)
    # ------------------------------------------------------------------
    _add_paragraph(
        doc,
        "Power BI Interactive Analytics Report",
        size=13,
        bold=True,
        align=WD_ALIGN_PARAGRAPH.CENTER,
        space_before=0,
        space_after=4,
    )
    _add_paragraph(
        doc,
        "Indian Banking Non-Performing Assets (NPA) Early Warning System",
        size=16,
        bold=True,
        align=WD_ALIGN_PARAGRAPH.CENTER,
        space_before=0,
        space_after=12,
    )

    # Clean metadata table for Name, Roll No, and Live Dashboard Link
    meta_tbl = doc.add_table(rows=4, cols=2)
    meta_tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    meta_tbl.autofit = False
    _set_table_borders(meta_tbl, "808080")
    meta_rows = [
        ("Name", "Nikhil Krishna R D"),
        ("Roll No", "MSCCS2521"),
        ("Primary Data Source", "Reserve Bank of India (RBI) DBIE / Statistical Tables Relating to Banks (FY2013 to FY2025)"),
        ("Link to Dashboard", None),
    ]
    for idx, (k, v) in enumerate(meta_rows):
        row = meta_tbl.rows[idx]
        c0, c1 = row.cells[0], row.cells[1]
        c0.width = Inches(1.7)
        c1.width = Inches(4.8)
        _set_cell_margins(c0, top=70, bottom=70, left=100, right=100)
        _set_cell_margins(c1, top=70, bottom=70, left=100, right=100)
        _set_cell_shading(c0, "F2F2F2")

        p0 = c0.paragraphs[0]
        p0.paragraph_format.space_before = Pt(0)
        p0.paragraph_format.space_after = Pt(0)
        r0 = p0.add_run(k)
        _apply_font(r0, size=11, bold=True)

        p1 = c1.paragraphs[0]
        p1.paragraph_format.space_before = Pt(0)
        p1.paragraph_format.space_after = Pt(0)
        if v is not None:
            r1 = p1.add_run(v)
            _apply_font(r1, size=11, bold=False)
        else:
            _add_hyperlink(p1, DASHBOARD_URL, DASHBOARD_URL, size=10)

    _add_paragraph(doc, "", space_before=0, space_after=6)

    # ------------------------------------------------------------------
    # SECTION 1: INTRODUCTION AND PLAIN-ENGLISH GUIDE
    # ------------------------------------------------------------------
    _add_section_heading(doc, "1. Introduction and Plain-English Guide to Banking Terms")
    _add_paragraph(
        doc,
        "Banks make money by accepting deposits from everyday savers and lending that money out to households, "
        "farmers, and businesses. Most borrowers repay their loans on time, which keeps the bank healthy. "
        "Occasionally, however, borrowers lose their income or face business trouble and stop paying back their "
        "loans. In India, when a loan stops receiving interest or principal payments for more than 90 days, it is "
        "classified as a Non-Performing Asset (NPA), commonly called a bad loan. If bad loans pile up too quickly, "
        "a bank can run short of cash, suffer losses, and even require intervention from India's banking regulator, "
        "the Reserve Bank of India (RBI).",
    )
    _add_paragraph(
        doc,
        "This report documents a three-page interactive Power BI dashboard built to help regulators, analysts, "
        "and everyday readers understand the health of Indian banks over thirteen financial years (FY2013 to FY2025). "
        "The dashboard answers three simple questions: first, which kinds of banks carried the heaviest bad-loan "
        "burden over the past decade; second, whether machine learning models can genuinely predict next year's bad "
        "loans better than simple common sense; and third, whether Indian banks hold enough safety money today to "
        "survive another major economic shock like the 2020 pandemic.",
    )
    _add_paragraph(
        doc,
        "Because banking reports often rely on technical abbreviations, Table 1 translates every term used across the "
        "Power BI charts into everyday language.",
    )

    _add_styled_table(
        doc,
        headers=["Dashboard Term", "Plain-English Meaning"],
        rows=[
            [
                "GNPA Ratio (%)",
                "Gross Non-Performing Assets Ratio. Out of every 100 rupees a bank has lent out, this is the rupee share currently overdue by more than 90 days. Lower is safer.",
            ],
            [
                "ROA (%)",
                "Return on Assets. How much profit a bank earns each year for every 100 rupees of total assets it owns. Negative ROA means the bank lost money that year.",
            ],
            [
                "PCR (%)",
                "Provision Coverage Ratio. The share of expected bad-loan losses for which the bank has already set aside cash reserves out of its profits.",
            ],
            [
                "CRAR (%)",
                "Capital to Risk-Weighted Assets Ratio (Capital Adequacy Ratio). The owners' equity cushion a bank keeps to absorb losses. The RBI sets 9% as the minimum regulatory floor.",
            ],
            [
                "PCA Proxy Breach (GNPA >= 6%)",
                "Prompt Corrective Action Watch Threshold. When a bank's GNPA reaches or crosses 6%, the RBI can place restrictions on lending and payouts until health improves.",
            ],
            [
                "Bank Groups (PSB, Private, Foreign, SFB)",
                "PSB = Government-owned Public Sector Banks (such as SBI); Private = Private Indian banks (such as HDFC or ICICI); Foreign = Overseas banks operating in India; SFB = Small Finance Banks serving smaller borrowers.",
            ],
            [
                "Naive Persistence",
                "A common-sense baseline forecast that assumes next year's bad-loan problem will look roughly the same as this year's, because bad loans change slowly.",
            ],
            [
                "ROC-AUC (0 to 1)",
                "Classification Accuracy Score measuring how well a model separates future troubled banks from safe ones. 0.50 is random coin-flip guessing; 0.90 or higher indicates strong separation.",
            ],
            [
                "TreeSHAP (pp)",
                "An explainability score showing how many percentage points (pp) each financial indicator pushes a model's predicted GNPA forecast up or down.",
            ],
            [
                "Stress Test & Bootstrap CI",
                "A 'what-if' crisis simulation testing what happens to bad loans and bank capital buffers if historical economic shocks repeat across 1,000 simulated scenarios.",
            ],
        ],
        col_widths=[1.85, 4.65],
        font_size=10,
    )

    # ------------------------------------------------------------------
    # SECTION 2: DATA SOURCES AND METHODOLOGY
    # ------------------------------------------------------------------
    _add_section_heading(doc, "2. Data Sources and Preparation")
    _add_paragraph(
        doc,
        "Every chart, KPI card, and forecast table in the Power BI dashboard is derived directly from official, "
        "publicly released banking and macroeconomic statistics published by the Reserve Bank of India (RBI) through "
        "its Database on Indian Economy (DBIE) and annual Statistical Tables Relating to Banks in India. "
        "Six primary RBI Excel workbooks form the raw foundation of the dataset:",
    )
    _add_bullet(
        doc,
        "Gross Non-Performing Assets and Advances (F4_GNPA.xlsx): ",
        "RBI table titled 'Bank Wise and Bank Group-Wise Gross Non-Performing Assets, Gross Advances and Gross NPA Ratio of Scheduled Commercial Banks (As on March 31)', reported in Rupees Crore.",
    )
    _add_bullet(
        doc,
        "Bank-Wise Financial Ratios (F5_T11.xlsx) and Group Ratios (F6_T10.xlsx): ",
        "RBI tables titled 'Select Ratios of Scheduled Commercial Banks' and 'Bank Group-Wise Select Ratios of Scheduled Commercial Banks', supplying Return on Assets (ROA), Credit-Deposit Ratio, and bank-level ratios.",
    )
    _add_bullet(
        doc,
        "Bank Capital Adequacy Ratios (F3_CRAR.xlsx): ",
        "RBI table titled 'Bank-Wise Capital Adequacy Ratios (CRAR) of Scheduled Commercial Banks (Per Cent, As on March 31)', providing each bank's solvency buffer.",
    )
    _add_bullet(
        doc,
        "Movement of Non-Performing Assets (F7_NPA_MOVEMENT.xlsx): ",
        "RBI table tracking yearly NPA additions, recoveries, write-offs, and closing provisions used to measure sector Provision Coverage Ratios (PCR).",
    )
    _add_bullet(
        doc,
        "Macroeconomic Indicators (F2_ECON.xlsx): ",
        "RBI 'Select Economic Indicators (Quarterly)' series aggregated to Indian fiscal years (April to March) to capture real GDP growth, Consumer Price Index (CPI) inflation, and the RBI Policy Repo Rate.",
    )

    _add_paragraph(
        doc,
        "To load cleanly into Power BI without data corruption, an automated Python pipeline cleans bank names "
        "across reporting years, flags data-sufficiency limits transparently, and exports six structured tables "
        "covering both individual banks (1,135 bank-year records across 117 historical banking entities from FY2013 "
        "to FY2025, including pre-consolidation banks prior to the 2017 to 2020 mergers) and restored sector-level "
        "aggregates (reconnecting State Bank of India Associates and Nationalised Banks prior to 2018 so Public "
        "Sector Bank trends remain unbroken). For the FY2024 capital stress simulation on Page 3, 65 active banks "
        "with complete GNPA, loan book, and CRAR data are evaluated individually.",
    )

    # ------------------------------------------------------------------
    # SECTION 3: DASHBOARD 1 — EXECUTIVE OVERVIEW
    # ------------------------------------------------------------------
    _add_section_heading(doc, "3. Dashboard 1: Executive NPA Overview (Page 1)")
    _add_figure(
        doc,
        SCREENSHOTS["page1"],
        "Figure 1: Power BI Dashboard Page 1 showing sector KPIs, bad-loan cycles (FY2013-FY2025), PCA breach counts, and bank-level surveillance records.",
    )
    _add_paragraph(
        doc,
        "Page 1 acts as an executive control room designed for readers who want an immediate snapshot of India's "
        "banking health. At the top left, two dropdown filters allow the viewer to slice the entire page by Bank Group "
        "(PSB, Private, Foreign, or SFB) or by PCA Risk Band. Across the remaining four summary cards at the top, "
        "the multi-year dataset records an overall average GNPA of 6.64%, an average Return on Assets of 0.81%, a total "
        "of 322 bank-year instances where bad loans crossed the 6% regulatory watch threshold, and 117 unique bank "
        "identities tracked across historical merger periods.",
    )
    _add_paragraph(
        doc,
        "Three analytical panels on this page tell a clear economic story:",
    )
    _add_bullet(
        doc,
        "Bad-Loan Boom and Recovery Cycle (Middle Left Line Chart): ",
        "Following the RBI's 2015 Asset Quality Review, hidden corporate bad loans were formally recognized on bank balance sheets. Public Sector Banks experienced the steepest climb, peaking at an average GNPA of 16.91% in FY2018 before falling steadily every year through FY2025 as recoveries, write-offs, and tighter credit underwriting took effect. Private banks stayed comparatively stable throughout the cycle.",
    )
    _add_bullet(
        doc,
        "Annual Regulatory Breach Counts (Middle Right Column Chart): ",
        "Counting how many individual banks crossed the 6% GNPA watch line each year highlights the concentration of stress. PSB breaches peaked at 27 bank observations in FY2017 (following 23 in FY2016 and 21 in FY2018) before dropping sharply in recent years, whereas Small Finance Banks (SFBs) recorded 4 breaches in FY2025 following microfinance stress.",
    )
    _add_bullet(
        doc,
        "Bad Loans Directly Erode Profit (Bottom Left Bar Chart & Surveillance Ledger): ",
        "Comparing average GNPA against average profitability across the full FY2013 to FY2025 window illustrates why bad loans matter. Public Sector Banks carried the highest average GNPA (8.94%) and suffered an average ROA of -0.01% (essentially zero or negative profit across the cycle), whereas Private Banks maintained the lowest average GNPA (4.17%) alongside healthy profitability (0.95% ROA). Foreign banks showed a higher 7.41% average GNPA driven mainly by smaller niche foreign branches, yet maintained 1.13% average ROA due to high fee income and strong buffers. Beside this chart, the scrollable Surveillance Ledger displays every individual bank's GNPA, ROA, PCR, CRAR, and risk status by year.",
    )

    # ------------------------------------------------------------------
    # SECTION 4: DASHBOARD 2 — OUT-OF-TIME VALIDATION & TREESHAP
    # ------------------------------------------------------------------
    _add_section_heading(doc, "4. Dashboard 2: Model Validation Discipline & TreeSHAP Explainability (Page 2)")
    _add_figure(
        doc,
        SCREENSHOTS["page2"],
        "Figure 2: Power BI Dashboard Page 2 comparing machine learning forecasts against Naive Persistence and identifying key financial warning signs via TreeSHAP.",
    )
    _add_paragraph(
        doc,
        "Many analytics projects make the mistake of training a computer model on random historical rows and claiming "
        "high accuracy, even when the model is quietly peeking at future conditions. Page 2 enforces strict "
        "out-of-time validation: models are trained strictly on earlier years and tested strictly on future unseen "
        "years (FY2022 to FY2024, N = 156 bank-year tests). This gives an honest answer to a practical question: "
        "does an advanced machine learning algorithm actually beat simple common sense?",
    )
    _add_bullet(
        doc,
        "Comparing Full-Information ML vs. Common Sense (Top KPI Cards & Left/Right Charts): ",
        "In ordinary years, bad loans move slowly. As a result, Naive Persistence (simply predicting that next year's status resembles this year's GNPA) achieves an out-of-time ROC-AUC score of 0.916, a Mean Absolute Error (MAE) of 1.74%, and a Root Mean Squared Error (RMSE) of 3.41%. When given a bank's current GNPA score (Regime B), the XGBoost machine learning model scores 0.907 ROC-AUC with 2.48% MAE, essentially tying the simple baseline on classification ranking while trailing on raw point-error magnitude.",
    )
    _add_bullet(
        doc,
        "Testing Early Warning Power Without Current GNPA (Regime A): ",
        "A true early warning system must also spot trouble before bad loans appear on the books. Under Regime A, current GNPA is intentionally hidden so models must rely solely on profitability, cash buffers, loan growth, and the wider economy. Without current GNPA, XGBoost achieves 0.710 ROC-AUC (compared with 0.650 for standard Logistic/OLS regression), confirming that financial ratios still contain genuine forward-looking risk signal even when reported NPAs look calm.",
    )
    _add_bullet(
        doc,
        "Eight-Year Expanding-Window Check (Top Right Line Chart): ",
        "To ensure that a single three-year test window did not bias the conclusions, the expanding-window line chart repeats the test year by year from FY2017 to FY2024. Across all eight test years, Naive Persistence and Regime B XGBoost both average 0.934 ROC-AUC, while Regime A XGBoost averages 0.814 (performing especially strongly ahead of the FY2017-FY2019 stress wave) and Logit Regime A averages 0.714.",
    )
    _add_bullet(
        doc,
        "Which Warning Signs Matter Most? (Bottom Left TreeSHAP Chart): ",
        "Using TreeSHAP explainability to open the 'black box' of the machine learning models shows consistent agreement across both individual-bank models (Tier 1) and sector-level models (Tier 2). Return on Assets (ROA) is by far the single strongest warning indicator, shifting predictions by an average of 1.125 percentage points at the individual-bank level and 1.454 percentage points at the sector level. Falling bank profits frequently arrive one year before bad loans spike. Provision Coverage Ratio (0.316 pp bank-level; 0.709 pp macro-level), two-year lagged Credit Growth (0.413 pp), and GDP Growth (0.404 pp) follow as the next most important signals.",
    )

    # ------------------------------------------------------------------
    # SECTION 5: DASHBOARD 3 — STRESS TESTING & CAPITAL DEPLETION
    # ------------------------------------------------------------------
    _add_section_heading(doc, "5. Dashboard 3: Macro Stress Testing & FY2024 Bank Solvency (Page 3)")
    _add_figure(
        doc,
        SCREENSHOTS["page3"],
        "Figure 3: Power BI Dashboard Page 3 evaluating historical crisis shocks on GNPA, bootstrap breach probabilities, confidence flags, and 65-bank CRAR survival buffers.",
    )
    _add_paragraph(
        doc,
        "Page 3 shifts focus from historical trends to forward-looking resilience, functioning like an engineering "
        "safety test on a bridge. Starting from each bank group's actual FY2024 baseline position, a fixed-effects "
        "panel model applies three historical Indian stress episodes: Mild Stress (the 2019 IL&FS/NBFC liquidity crunch), "
        "Severe Stress (the 2017 post-AQR corporate cleanup), and Tail Risk (a pandemic-scale shock calibrated to "
        "COVID-19 in FY2021, equivalent to a +3.46 percentage point sector GNPA jump).",
    )
    _add_bullet(
        doc,
        "Scenario Stress Projections Across Bank Groups (Top Left Column Chart & KPI Cards): ",
        "Under the extreme COVID-style Tail Risk scenario, Public Sector Banks carry the highest vulnerability, rising from their FY2024 baseline GNPA of 3.47% to a projected 6.93%, with a 90% bootstrap confidence upper bound reaching 8.05%. Small Finance Banks rise from 2.43% to 5.89%, Private Banks move from 1.85% to 5.31%, and Foreign Banks move from 1.19% to 4.65%.",
    )
    _add_bullet(
        doc,
        "Breach Probabilities and Honest Data-Confidence Labeling (Bottom Left Chart): ",
        "Running 1,000 bootstrap simulations around the RBI's 6.0% PCA threshold shows that PSBs carry an 80.7% probability of breaching 6% GNPA under a severe pandemic-scale shock (and 9.3% under Severe Stress), compared with 38.7% for SFBs, 12.5% for Private Banks, and 2.9% for Foreign Banks under Tail Risk. Importantly, the dashboard explicitly tags Small Finance Banks as 'LOW CONFIDENCE (n=4)' because SFBs have only existed as an RBI category since licensing began around FY2016-FY2021, yielding far fewer historical crisis cycles than PSB, Private, or Foreign aggregates (n=12 each).",
    )
    _add_bullet(
        doc,
        "Do Banks Have Enough Safety Capital to Survive? (Top Right Bar Chart & 65-Bank Table): ",
        "Crossing a 6% bad-loan watch line triggers supervisory scrutiny, but actual bank failure happens only if losses wipe out capital buffers below the RBI's 9% minimum CRAR requirement. Simulating the +3.46 percentage point Tail Risk shock individually across all 65 reporting banks in FY2024 shows average CRAR cushions dropping from 16.42% to 12.52% for PSBs, 18.20% to 14.71% for Private Banks, 23.41% to 20.14% for SFBs, and 34.63% to 31.03% for Foreign Banks. Crucially, the KPI card highlights that 0 out of 65 banks fall below the 9% statutory CRAR minimum. The bottom-right table lists every bank's exact baseline GNPA, stressed GNPA, post-shock CRAR, capital drop, and incremental provisioning requirement in Rupees Crore.",
    )

    # ------------------------------------------------------------------
    # SECTION 6: CONCLUSION
    # ------------------------------------------------------------------
    _add_section_heading(doc, "6. Conclusion")
    _add_paragraph(
        doc,
        "Together, the three interactive Power BI dashboards turn more than a decade of official RBI banking returns "
        "into an accessible risk-monitoring tool. For non-specialists and supervisors alike, three practical lessons "
        "stand out. First, India's banking system successfully cleaned up the severe FY2016-FY2019 corporate bad-loan "
        "wave, bringing PSBs down from a 16.91% peak average GNPA in FY2018 to 3.47% by FY2024. Second, strict "
        "validation shows that watching declining bank profitability (ROA) and provisioning buffers (PCR) provides "
        "clear early warning value, while also remaining honest that machine learning complements rather than replaces "
        "persistence baselines in calm years. Third, even under a simulated COVID-scale +3.46 percentage point bad-loan "
        "shock across 65 individual banks in FY2024, capital buffers remain strong enough that zero banks breach the "
        "RBI's 9% solvency floor, though Public Sector Banks would face elevated risk of crossing the 6% supervisory "
        "watch line. All findings can be explored interactively by filtering bank groups, feature regimes, and crisis "
        "scenarios through the published dashboard link provided on the first page.",
    )

    doc.save(str(OUTPUT_DOCX))
    return OUTPUT_DOCX


if __name__ == "__main__":
    out = build_report()
    print(f"Saved Word report cleanly to: {out}")
