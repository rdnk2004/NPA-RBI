"""
Generate Week 3 Research Deliverable (.docx):
"Methodology & Data Collection: Design the analytical framework,
including data sources, tools, datasets, and preprocessing techniques."

Formatting rules:
- Strictly Times New Roman across all text, headings, tables, and footers.
- Strictly Black (#000000) font color everywhere.
- Zero horizontal break lines (<w:pBdr>).
- Zero mathematical formulas or equation notation; plain academic prose.

Usage:
    python scripts/build_week3_methodology_docx.py
"""
from __future__ import annotations

from pathlib import Path
from docx import Document
from docx.enum.table import WD_ALIGN_VERTICAL, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.shared import Inches, Pt, RGBColor

ROOT = Path(__file__).resolve().parents[1]
OUTPUT_DOCX = ROOT / "reports" / "Week3_Methodology_and_Data_Collection.docx"
BLACK = RGBColor(0, 0, 0)


def _apply_font(run, *, size: int = 12, bold: bool = False, italic: bool = False) -> None:
    run.font.name = "Times New Roman"
    run.font.size = Pt(size)
    run.font.color.rgb = BLACK
    run.bold = bold
    run.italic = italic
    rPr = run._r.get_or_add_rPr()
    rFonts = rPr.find(qn("w:rFonts"))
    if rFonts is None:
        rFonts = OxmlElement("w:rFonts")
        rPr.insert(0, rFonts)
    rFonts.set(qn("w:ascii"), "Times New Roman")
    rFonts.set(qn("w:hAnsi"), "Times New Roman")
    rFonts.set(qn("w:cs"), "Times New Roman")


def _configure_styles(doc: Document) -> None:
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


def _set_cell_margins(cell, top: int = 75, bottom: int = 75, left: int = 110, right: int = 110) -> None:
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


def _set_table_borders(table, border_color: str = "808080") -> None:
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
    font_size: int = 10,
) -> None:
    table = doc.add_table(rows=len(rows) + 1, cols=len(headers))
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    _set_table_borders(table, "808080")

    hdr_cells = table.rows[0].cells
    trPr = table.rows[0]._tr.get_or_add_trPr()
    trPr.append(OxmlElement("w:tblHeader"))
    for idx, text in enumerate(headers):
        cell = hdr_cells[idx]
        cell.width = Inches(col_widths[idx])
        cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
        _set_cell_margins(cell, top=85, bottom=85, left=105, right=105)
        _set_cell_shading(cell, "EDEDED")
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(0)
        p.paragraph_format.line_spacing = 1.1
        r = p.add_run(text)
        _apply_font(r, size=font_size, bold=True)

    for r_idx, row_vals in enumerate(rows, start=1):
        row = table.rows[r_idx]
        row._tr.get_or_add_trPr().append(OxmlElement("w:cantSplit"))
        for c_idx, val in enumerate(row_vals):
            cell = row.cells[c_idx]
            cell.width = Inches(col_widths[c_idx])
            cell.vertical_alignment = WD_ALIGN_VERTICAL.TOP
            _set_cell_margins(cell, top=65, bottom=65, left=105, right=105)
            p = cell.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(0)
            p.paragraph_format.line_spacing = 1.1
            r = p.add_run(val)
            _apply_font(r, size=font_size, bold=(c_idx == 0))

    _add_paragraph(doc, "", space_before=0, space_after=4)


def _add_footer(section) -> None:
    footer = section.footer
    p = footer.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(0)

    r_lbl = p.add_run("Week 3: Methodology & Data Collection  |  Page ")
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


def build_week3_doc() -> Path:
    OUTPUT_DOCX.parent.mkdir(parents=True, exist_ok=True)
    doc = Document()
    _configure_styles(doc)

    for sec in doc.sections:
        sec.page_width = Inches(8.5)
        sec.page_height = Inches(11.0)
        sec.top_margin = Inches(0.9)
        sec.bottom_margin = Inches(0.9)
        sec.left_margin = Inches(1.0)
        sec.right_margin = Inches(1.0)
        _add_footer(sec)

    # ------------------------------------------------------------------
    # HEADER / WORK IDENTIFICATION BLOCK
    # ------------------------------------------------------------------
    _add_paragraph(
        doc,
        "Week 3 Research Deliverable: Methodology and Data Collection",
        size=15,
        bold=True,
        align=WD_ALIGN_PARAGRAPH.CENTER,
        space_before=0,
        space_after=4,
    )
    _add_paragraph(
        doc,
        "An Early Warning System for Non-Performing Assets in Indian Scheduled Commercial Banks",
        size=12,
        bold=True,
        align=WD_ALIGN_PARAGRAPH.CENTER,
        space_before=0,
        space_after=12,
    )

    _add_styled_table(
        doc,
        headers=["Project Schedule Field", "Details"],
        rows=[
            ["Week / Phase", "Week 3: Methodology and Data Collection"],
            ["Date", "12/1/2026"],
            ["Student Name", "Nikhil Krishna R D"],
            ["Roll Number", "MSCCS2521"],
            [
                "Objective",
                "Design the analytical framework, including official data sources, software tools, constructed datasets, and data preprocessing techniques.",
            ],
        ],
        col_widths=[1.8, 4.7],
        font_size=11,
    )

    # ------------------------------------------------------------------
    # SECTION 1: ANALYTICAL FRAMEWORK DESIGN
    # ------------------------------------------------------------------
    _add_section_heading(doc, "1. Analytical Framework Design")
    _add_paragraph(
        doc,
        "This research designs a reproducible supervisory technology (SupTech) framework for tracking and "
        "forecasting asset quality stress across Indian scheduled commercial banks. Because banking stress unfolds "
        "through both institution-specific balance-sheet weaknesses and economy-wide downturns, relying on a single "
        "aggregated table or a single black-box classifier creates blind spots. To address this, the analytical "
        "framework follows a five-stage workflow that separates bank-level prediction from sector-level stress "
        "simulation and benchmarks every complex model against straightforward baselines.",
    )

    _add_sub_heading(doc, "1.1 Dual-Tier Panel Design")
    _add_paragraph(
        doc,
        "The study organizes empirical evidence across two complementary levels. Tier 1 operates at the individual "
        "bank level using an annual longitudinal panel of scheduled commercial banks. This granular tier supports "
        "out-of-time early warning classification (flagging whether a bank's Gross Non-Performing Assets ratio will "
        "cross the Reserve Bank of India's 6.0% Prompt Corrective Action watch threshold in the following year) as "
        "well as continuous one-year-ahead NPA forecasting. Tier 2 operates at the aggregate bank-group level "
        "(Public Sector Banks, Private Sector Banks, Foreign Banks, and Small Finance Banks) across restored "
        "historical series, enabling historical macroeconomic stress testing where long macro cycles are required.",
    )

    _add_sub_heading(doc, "1.2 Econometric and Machine Learning Modeling Strategy")
    _add_paragraph(
        doc,
        "Rather than treating econometrics and machine learning as competing camps, the framework runs both side by "
        "side on identical predictor sets. On the econometric side, panel fixed-effects models isolate how changes in "
        "a bank's profitability, provisioning buffers, liquidity pressure, and economic growth move future bad loans "
        "while stripping out permanent structural differences between banks. Dynamic panel specifications and "
        "first-differenced instrumental-variable checks further verify whether estimated relationships hold once "
        "past asset quality inertia is taken into account.",
    )
    _add_paragraph(
        doc,
        "On the machine learning side, regularized tree ensembles (XGBoost and Random Forest) and logistic "
        "regression are evaluated under two deliberate information regimes. Under Regime B (Full Information), "
        "models observe the bank's current-year GNPA ratio together with financial ratios and macroeconomic "
        "indicators. Under Regime A (Covariates Only), current-year GNPA is intentionally withheld so the test "
        "measures whether earnings, provisioning coverage, loan growth, and macro conditions alone provide advance "
        "warning before distress appears in headline bad-loan numbers.",
    )

    _add_sub_heading(doc, "1.3 Out-of-Time Validation, Rolling Checks, and Baseline Discipline")
    _add_paragraph(
        doc,
        "Financial panel studies frequently overstate accuracy when observations from adjacent years are shuffled "
        "randomly between training and test sets. To prevent look-ahead bias, all predictive experiments follow strict "
        "temporal ordering. In the primary holdout design, models are trained strictly on records up to FY2021 and "
        "evaluated on unseen records from FY2022 through FY2024. To ensure findings do not depend on a single "
        "cutoff, a secondary expanding-window rolling check re-trains models step by step across eight consecutive "
        "test years from FY2017 to FY2024. Crucially, every machine learning model is compared directly against "
        "model-free Naive Persistence (predicting next year's outcome using current-year status) and Pooled "
        "regression benchmarks so any claimed improvement is honest and measurable.",
    )

    _add_sub_heading(doc, "1.4 Model Explainability and Macroprudential Stress Testing")
    _add_paragraph(
        doc,
        "To make model decisions transparent for supervisory review, TreeSHAP attribution scores decompose each "
        "XGBoost prediction into individual feature contributions across both bank-level and sector-level models. "
        "Finally, the framework links sector stress coefficients to three calibrated historical Indian shock "
        "scenarios, representing mild NBFC liquidity stress (IL&FS 2019), severe asset-quality cleanup (post-AQR "
        "2017), and tail macroeconomic contraction (COVID-19 FY2021). Block-bootstrap resampling across 1,000 draws "
        "produces 90% confidence intervals and PCA threshold breach probabilities, paired with an FY2024 bank-level "
        "capital adequacy check verifying whether individual banks' solvency buffers stay above the RBI's 9.0% "
        "minimum requirement.",
    )

    # ------------------------------------------------------------------
    # SECTION 2: DATA SOURCES
    # ------------------------------------------------------------------
    _add_section_heading(doc, "2. Official Data Sources")
    _add_paragraph(
        doc,
        "All historical banking returns and macroeconomic series used in this study are collected from official "
        "public releases of the Reserve Bank of India (RBI), primarily the Database on Indian Economy (DBIE) and "
        "the annual Statistical Tables Relating to Banks in India. Bank balance-sheet statements reflect audited "
        "end-of-fiscal-year positions as on March 31, while quarterly macroeconomic releases are aligned to the "
        "Indian financial year running from April to March. No proprietary or synthetic data sources are used in "
        "model estimation. Table 1 catalogs the six raw RBI workbooks acquired for the pipeline.",
    )

    _add_styled_table(
        doc,
        headers=["Source Workbook", "Official RBI Table / Series", "Granularity & Units", "Variables Extracted"],
        rows=[
            [
                "F4_GNPA.xlsx",
                "Bank-Wise and Bank Group-Wise Gross NPAs, Gross Advances and Gross NPA Ratio of Scheduled Commercial Banks",
                "Annual (As on March 31); Rupees Crore and Percent",
                "Individual bank names, bank group classifications, gross bad loans, total gross advances, and computed GNPA ratios.",
            ],
            [
                "F5_T11.xlsx",
                "Select Ratios of Scheduled Commercial Banks",
                "Annual (As on March 31); Percent",
                "Bank-level Return on Assets (ROA), Credit-Deposit (CD) ratio, Net Interest Margin, Cost of Funds, Return on Equity, and Tier 1 capital ratios.",
            ],
            [
                "F6_T10.xlsx",
                "Bank Group-Wise Select Ratios of Scheduled Commercial Banks",
                "Annual (As on March 31); Percent",
                "Aggregate sector-level profitability (ROA), liquidity (CD ratio), and operating ratios across bank groups.",
            ],
            [
                "F3_CRAR.xlsx",
                "Bank-Wise Capital Adequacy Ratios (CRAR) of Scheduled Commercial Banks",
                "Annual (As on March 31); Percent",
                "Regulatory Capital to Risk-Weighted Assets Ratio used for FY2024 solvency and loss-absorption simulations.",
            ],
            [
                "F7_NPA_MOVEMENT.xlsx",
                "Movement of Non-Performing Assets (NPAs) of Scheduled Commercial Banks",
                "Annual (As on March 31); Rupees Crore",
                "Yearly fresh slippages, write-offs, closing gross NPAs, and closing net NPAs used to derive Provision Coverage Ratios (PCR).",
            ],
            [
                "F2_ECON.xlsx",
                "Select Economic Indicators (Quarterly) and Policy Rates",
                "Quarterly aggregated to Fiscal Year; Percent",
                "Real GDP growth rate, Consumer Price Index (CPI) average inflation, Index of Industrial Production (IIP), and RBI policy repo rate.",
            ],
        ],
        col_widths=[1.3, 2.0, 1.3, 1.9],
        font_size=9,
    )

    # ------------------------------------------------------------------
    # SECTION 3: CONSTRUCTED DATASETS & SAMPLE ARCHITECTURE
    # ------------------------------------------------------------------
    _add_section_heading(doc, "3. Constructed Datasets and Variable Architecture")
    _add_paragraph(
        doc,
        "Merging the six RBI workbooks produces three analysis-ready CSV datasets stored within the project "
        "repository. Separating raw extracted panels from filtered model-ready estimation subsets ensures complete "
        "transparency around missing observations, historical bank consolidations, and sample coverage limits.",
    )

    _add_styled_table(
        doc,
        headers=["Dataset File", "Coverage & Dimensions", "Analytical Role", "Key Characteristics & Caveats"],
        rows=[
            [
                "bank_level_panel.csv (Tier 1)",
                "Raw: 1,842 rows across 135 entities (FY2004-FY2025). Model-ready: 649 observations across 87 banks (FY2013-FY2024).",
                "Out-of-time early warning classification, continuous GNPA forecasting, rolling-origin checks, and bank-level TreeSHAP.",
                "Contains 248 next-year PCA breach events (GNPA >= 6.0%). Partitioned strictly into 493 training rows (FY2013-FY2021, 226 breaches) and 156 holdout test rows (FY2022-FY2024, 22 breaches).",
            ],
            [
                "banking_panel.csv (Tier 2)",
                "Raw: 74 group-year rows (FY2004-FY2025). Model-ready: 40 observations across 4 bank groups.",
                "Sector fixed-effects calibration, macro stress scenario shocks, bootstrap intervals, and macro-level driver attribution.",
                "Includes 12 model-ready observations each for Foreign, Private, and restored PSB groups, and 4 observations for Small Finance Banks (SFBs). SFB estimates are automatically tagged LOW CONFIDENCE.",
            ],
            [
                "macro_annual.csv",
                "Annual macro time series (FY2004-FY2025).",
                "Shared macroeconomic lookup merged into both Tier 1 and Tier 2 panels by fiscal year.",
                "Aligns fiscal-year GDP growth, CPI inflation, industrial output, and policy repo rate without forward leakage.",
            ],
        ],
        col_widths=[1.4, 1.6, 1.5, 2.0],
        font_size=9,
    )

    _add_paragraph(
        doc,
        "Across predictive models, seven core explanatory features capture internal bank condition and external "
        "macroeconomic pressure: Return on Assets (earnings resilience), Provision Coverage Ratio (loss reserves), "
        "Credit-Deposit Ratio (balance-sheet funding stretch, evaluated in the bank-level tier), two-year lagged "
        "loan growth (delayed risk from rapid credit expansion), real GDP growth, RBI policy repo rate, and "
        "consumer inflation. Every model predicts one-year-ahead asset quality: either the continuous next-year "
        "GNPA percentage or a binary indicator tracking whether a bank crosses the 6.0% PCA watch threshold in the "
        "subsequent fiscal year.",
    )

    # ------------------------------------------------------------------
    # SECTION 4: SOFTWARE TOOLS AND COMPUTATIONAL STACK
    # ------------------------------------------------------------------
    _add_section_heading(doc, "4. Tools and Computational Environment")
    _add_paragraph(
        doc,
        "The entire research pipeline is implemented in Python 3.11 as a modular, test-verified software package "
        "rather than unvalidated spreadsheet macros or ad-hoc notebooks. Table 3 summarizes the open-source "
        "libraries selected for each stage of data collection, econometric estimation, machine learning, and testing.",
    )

    _add_styled_table(
        doc,
        headers=["Research Stage", "Primary Tools & Libraries", "Purpose in Pipeline"],
        rows=[
            [
                "Excel Ingestion & Data Engineering",
                "Python 3.11, openpyxl, pandas, numpy",
                "Automated parsing of multi-header RBI Excel workbooks, bank-name standardization, deduplication, ratio computation, and panel merges.",
            ],
            [
                "Panel Econometrics",
                "linearmodels, statsmodels",
                "Fixed-effects panel estimation, clustered standard errors, recovered group intercepts for out-of-sample checks, and dynamic panel robustness.",
            ],
            [
                "Machine Learning & Explainability",
                "scikit-learn, xgboost, shap",
                "Regularized XGBoost classifiers/regressors, Random Forest, Logistic/OLS baselines, and exact TreeSHAP feature attribution.",
            ],
            [
                "Stress Testing & Resampling",
                "scipy, numpy",
                "Historical shock scenario projection, 1,000-draw block bootstrapping for 90% confidence intervals, and bank CRAR depletion simulation.",
            ],
            [
                "Verification & Quality Assurance",
                "pytest, ruff, fastapi, pydantic",
                "81 automated unit and integration tests covering schema integrity, data-reliability tagging, and strict anti-leakage guarantees.",
            ],
        ],
        col_widths=[1.7, 1.9, 2.9],
        font_size=10,
    )

    # ------------------------------------------------------------------
    # SECTION 5: DATA PREPROCESSING AND QUALITY CONTROL TECHNIQUES
    # ------------------------------------------------------------------
    _add_section_heading(doc, "5. Data Preprocessing and Leakage-Control Techniques")
    _add_paragraph(
        doc,
        "Raw RBI Excel tables contain merged title banners, mid-table section headers, merger-induced discontinuities, "
        "and inconsistent bank spellings across two decades. Without disciplined cleaning, merges silently drop "
        "institutions or introduce artificial extreme values. Six systematic preprocessing safeguards were built "
        "into the ingestion module:",
    )

    _add_bullet(
        doc,
        "1. Missing Symbol Sanitization and Section Tracking: ",
        "RBI spreadsheets encode unavailable or suppressed entries using dashes, double dots, blanks, and text markers. Every numeric parser converts '-', '..', 'NA', and whitespace placeholders into true missing values while scanning row labels sequentially to classify banks cleanly into Public Sector, Private, Foreign, and Small Finance Bank cohorts without pulling summary subtotal lines into bank records.",
    )
    _add_bullet(
        doc,
        "2. Bank Entity Canonicalization and Deduplication: ",
        "Over twenty years, identical banks appear under slightly altered punctuation and suffixes (for example, 'CORPN' versus 'CORP', 'LIMITED' versus 'LTD', or 'PUBLIC COMPANY LTD'). A rule-based text normalizer converts all names to uppercase, strips periods, commas, and hyphens, standardizes corporate suffixes, and enforces uniqueness on each fiscal-year and canonical bank-name pair.",
    )
    _add_bullet(
        doc,
        "3. Historical PSB Continuity Restoration: ",
        "Prior to FY2018, RBI aggregate tables reported State Bank of India and its Associates separately from Nationalised Banks rather than as a unified Public Sector Bank total. To prevent a broken historical series in Tier 2 analysis, the preprocessing script aggregates those two pre-2018 components by fiscal year and stitches them seamlessly to post-2018 consolidated PSB totals.",
    )
    _add_bullet(
        doc,
        "4. Lag Alignment and Strict Forward Target Shifting: ",
        "To reflect real credit cycles, annual loan growth is lagged by two years within each individual bank's timeline, and outcome variables (next-year GNPA ratio and next-year PCA watch breach status) are shifted strictly one year forward within each bank entity. Shifting inside grouped entity boundaries guarantees that one bank's final observation never bleeds into the first year of the next bank in the table.",
    )
    _add_bullet(
        doc,
        "5. Merger Artifact Filtering and Ratio Bounds Enforcement: ",
        "Bank mergers and tiny initial loan books occasionally create unrealistic single-year loan growth spikes. Year-over-year and two-year-lagged credit growth values exceeding +200% or falling below -80% are converted to missing values rather than distorted model inputs. Similarly, computed Provision Coverage Ratios derived from closing gross and net NPA balances are bounded strictly between 0% and 100%.",
    )
    _add_bullet(
        doc,
        "6. Automated Schema Validation, Cutoff Pinning, and Low-Confidence Tagging: ",
        "Every time data is loaded for modeling, automated validation checks confirm required columns, reject duplicate entity-year keys, cap observed actuals at FY2025 to exclude provisional projections, verify zero temporal overlap between FY2013-FY2021 training years and FY2022-FY2024 holdout test years, and automatically attach a LOW CONFIDENCE tag to any bank group falling below the minimum sample threshold.",
    )

    # ------------------------------------------------------------------
    # SECTION 6: SUMMARY
    # ------------------------------------------------------------------
    _add_section_heading(doc, "6. Summary")
    _add_paragraph(
        doc,
        "The Week 3 methodology and data collection stage establishes a fully verifiable link between primary Reserve "
        "Bank of India banking returns and downstream econometric, machine learning, and stress-testing analyses. "
        "By combining dual-tier panel organization, standardized Python preprocessing, explicit baseline benchmarking, "
        "strict temporal separation, and transparent sample-size caveats, the framework ensures that subsequent "
        "modeling stages rest on clean, leakage-free empirical evidence.",
    )

    doc.save(str(OUTPUT_DOCX))
    return OUTPUT_DOCX


if __name__ == "__main__":
    out = build_week3_doc()
    print(f"Saved Week 3 deliverable to: {out}")
