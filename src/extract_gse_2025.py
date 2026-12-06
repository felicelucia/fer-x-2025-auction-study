"""Extract GSE ranking tables A-D of procedure PC_FTV_2025_01 (FER X transitional, PV)
from the official PDFs into a tidy CSV. Source text: pdftotext -layout (poppler).
Each output row keeps its provenance (file, page, line)."""
import csv, hashlib, re, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "sources" / "gse_rankings"
OUT = ROOT / "data" / "raw" / "gse_pc_ftv_2025_01_tables_ABCD.csv"
TABLES = {"A": "admitted_in_quota", "B": "excluded", "C": "eligible_not_in_quota", "D": "withdrawn"}
ROW = re.compile(r"^\s+(\d+)\s+(FER\d+)\s{2,}")
FIELDS = ["table", "table_status", "position", "request_code", "company", "vat", "region", "province",
          "municipality", "intervention", "rebate_pct", "asbestos_removal", "rebuild_agri_same_area",
          "suitable_area_art20", "storage_modulation", "ppa_10y", "completed_at",
          "kw_nominal", "kw_nominal_cumulated", "kw_quota_art38",
          "src_file", "src_sha256", "src_page", "src_line"]

# Flag columns located by horizontal position in pdftotext -layout output
# (header x-offsets in Tab A: asbestos 228, rebuild 271, art.20 315, storage 365, PPA 415, date 456).
FLAG_COLS = ["asbestos_removal", "rebuild_agri_same_area", "suitable_area_art20", "storage_modulation", "ppa_10y"]
def flag_col(x):
    for lim, k in ((265, "asbestos_removal"), (312, "rebuild_agri_same_area"), (362, "suitable_area_art20"), (408, "storage_modulation")):
        if x < lim: return k
    return "ppa_10y"

def num(s):  # Italian format 1.234,567
    return float(s.replace(".", "").replace(",", "."))

def main():
    rows, problems = [], []
    for t in TABLES:
        pdf = SRC / f"Graduatoria_DM_FERXtransitorio_PC_FTV_2025_Tab{t}.pdf"
        sha = hashlib.sha256(pdf.read_bytes()).hexdigest()
        text = subprocess.run(["pdftotext", "-layout", str(pdf), "-"], capture_output=True, text=True, check=True).stdout
        for p, page in enumerate(text.split("\f"), 1):
            lines = page.splitlines()
            for ln, line in enumerate(lines, 1):
                if not ROW.match(line):
                    continue
                cells = [(m.start(), m.group()) for m in re.finditer(r"\S+(?: \S+)*", line)]
                flags = {k: "" for k in FLAG_COLS}
                rest = []
                for x, v in cells:
                    if v in ("SI", "NO"):
                        flags[flag_col(x)] = v
                    else:
                        rest.append(v)
                if len(rest) == 12:
                    # company name wrapped onto the line above and below the data row
                    above = lines[ln - 2].strip() if ln >= 2 and not ROW.match(lines[ln - 2]) else ""
                    below = lines[ln].strip() if ln < len(lines) and not ROW.match(lines[ln]) else ""
                    rest.insert(2, " ".join(x for x in (above, below) if x))
                if len(rest) != 13:
                    problems.append((t, p, ln, len(rest), line.strip()[:200])); continue
                pos, code, comp, vat, reg, prov, com, cat, reb, when, k1, k2, k3 = rest
                rows.append(dict(zip(FIELDS, [t, TABLES[t], int(pos), code, comp, vat, reg, prov, com, cat,
                    float(reb.rstrip("%").replace(",", ".")), *[flags[k] for k in FLAG_COLS], when,
                    num(k1), num(k2), num(k3), pdf.name, sha, p, ln])))
    if problems:
        for pr in problems: print("PROBLEM", pr, file=sys.stderr)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with OUT.open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=FIELDS); w.writeheader(); w.writerows(rows)
    print(f"rows={len(rows)} problems={len(problems)} -> {OUT.relative_to(ROOT)}")

if __name__ == "__main__":
    main()
