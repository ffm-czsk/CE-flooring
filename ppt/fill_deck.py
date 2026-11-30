"""Fill the DA Flooring PowerPoint summary from one week's data (see extract_week.py).

  python ppt/fill_deck.py TEMPLATE.pptx w48.json DA_Flooring_W48_Summary.pptx

TEMPLATE.pptx is the approved deck (4 slides: overview with matrix, two slides of
store tables, legend). It contains client data, so it is NOT kept in this public repo:
ask the user for the latest deck. The script keeps the deck's layout and styling and
replaces: week in titles and footer, the matrix, the store tables, logos (top right).
Slide-1 KPI and signal texts are left as they are; update them by hand or ask Claude.
"""
import copy, json, re, sys, unicodedata
from pptx import Presentation
from pptx.util import Inches
from pptx.dml.color import RGBColor
from pptx.oxml.ns import qn

# state -> (matrix icon, table label, fill, text colour); same tones as the web page
ST = {"ok": ("✓", "✓ Available", "123C34", "5CE1B2"), "bad": ("✕", "✕ Not on display", "4A252B", "FF8E93"),
      "warn": ("!", "! Stock only", "453A20", "F9C76D"), "unk": ("–", "– Not reported", "283246", "9BAAC0")}
LOGOS = ("assets/samsung.png", "assets/cheil.png")


def key(s):
    s = unicodedata.normalize("NFD", s).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]", "", s.replace("datart", "").replace("table", ""))


def num(v):
    if v is None:
        return "—"
    v = round(v, 1)
    return (f"{v:,.0f}" if v == int(v) else f"{v:,.1f}").replace(",", " ").replace(".", ",")


def runs(sh):
    return [r for p in sh.text_frame.paragraphs for r in p.runs]


def set_cell(cell, text, ref_run, color=None, fill=None, bold=None):
    p = cell.text_frame.paragraphs[0]
    if not p.runs:
        r = copy.deepcopy(ref_run)
        end = p._p.find(qn("a:endParaRPr"))
        (end.addprevious(r) if end is not None else p._p.append(r))
    rs = p.runs
    rs[0].text = text
    for extra in rs[1:]:
        extra._r.getparent().remove(extra._r)
    for para in cell.text_frame.paragraphs[1:]:
        para._p.getparent().remove(para._p)
    if color:
        rs[0].font.color.rgb = RGBColor.from_string(color)
    if bold is not None:
        rs[0].font.bold = bold
    if fill:
        cell.fill.solid()
        cell.fill.fore_color.rgb = RGBColor.from_string(fill)


def clear_cell(cell):
    for p in cell.text_frame.paragraphs:
        for r in p.runs:
            r._r.getparent().remove(r._r)


def main(template, data_file, out):
    D = json.load(open(data_file, encoding="utf-8"))
    wk, skus = D["week"], D["skus"]
    stores = {key(s["store"]): s for s in D["stores"]}
    prs = Presentation(template)
    ref_run = None
    for sl in prs.slides:
        for sh in sl.shapes:
            if sh.has_table and ref_run is None and sh.table.cell(1, 0).text_frame.paragraphs[0].runs:
                ref_run = copy.deepcopy(sh.table.cell(1, 0).text_frame.paragraphs[0].runs[0]._r)

    for sl in prs.slides:
        for sh in sl.shapes:
            if sh.has_text_frame:  # the week number standing alone in a title
                for r in runs(sh):
                    if re.fullmatch(r"\s*W\d{2}\s*", r.text):
                        r.text = re.sub(r"W\d{2}", wk, r.text)
            if not sh.has_table:
                continue
            tb = sh.table
            head = [tb.cell(0, j).text.strip() for j in range(len(tb.columns))]
            if head and head[0].lower() == "store":  # overview matrix
                for j, sku in enumerate(skus, 1):
                    cut = 10 if sku.startswith("DV") else 8
                    set_cell(tb.cell(0, j), sku[:cut], ref_run)
                    r = tb.cell(0, j).text_frame.paragraphs[0].runs[0]._r
                    br = r.makeelement(qn("a:br"), {})
                    rpr = r.find(qn("a:rPr"))
                    if rpr is not None:
                        br.append(copy.deepcopy(rpr))
                    r2 = copy.deepcopy(r)
                    r2.find(qn("a:t")).text = sku[cut:]
                    r.addnext(br)
                    br.addnext(r2)
                for i in range(1, len(tb.rows)):
                    s = stores.get(key(tb.cell(i, 0).text))
                    for j in range(1, len(skus) + 1):
                        state = s["cells"][j - 1]["state"] if s else "unk"
                        icon, _, fill, col = ST[state]
                        set_cell(tb.cell(i, j), icon, ref_run, col, fill)
            else:  # one table per store, named "Table <store>"
                s = stores.get(key(sh.name))
                if not s:
                    continue
                set_cell(tb.cell(0, 0), "SKU", ref_run)
                for i, c in enumerate(s["cells"], 1):
                    if i >= len(tb.rows):
                        break
                    _, label, fill, col = ST[c["state"]]
                    set_cell(tb.cell(i, 0), c["sku"], ref_run)
                    set_cell(tb.cell(i, 1), label, ref_run, col, fill)
                    set_cell(tb.cell(i, 2), num(c["inc"]) if c["state"] in ("ok", "warn") else "—", ref_run)
                    if c["note"]:
                        set_cell(tb.cell(i, 3), c["note"], ref_run, "F9C76D", bold=False)
                    else:
                        clear_cell(tb.cell(i, 3))

    for layout in prs.slide_layouts:  # footer such as "DA Flooring · DATART · W46"
        for sh in layout.shapes:
            if sh.has_text_frame:
                for r in runs(sh):
                    if "·" in r.text:
                        r.text = re.sub(r"\bW\d{2}\b", wk, r.text)

    # logos, top right, as on the web page (white versions for the dark slides)
    h, right, gap = 0.22, prs.slide_width / 914400 - 0.40, 0.30
    for sl in prs.slides:
        if any(sh.name.startswith("Logo ") for sh in sl.shapes):
            continue
        pic_c = sl.shapes.add_picture(LOGOS[1], 0, Inches(0.28), height=Inches(h))
        pic_c.left = Inches(right) - pic_c.width
        pic_c.name = "Logo Cheil"
        pic_s = sl.shapes.add_picture(LOGOS[0], 0, Inches(0.28), height=Inches(h))
        pic_s.left = pic_c.left - Inches(gap) - pic_s.width
        pic_s.name = "Logo Samsung"
    prs.save(out)
    print("Saved", out, "- check slide 1 KPI and signal texts by hand.")


if __name__ == "__main__":
    main(*sys.argv[1:4])
