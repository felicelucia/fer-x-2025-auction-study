# Data dictionary — FER X 2025 solar PV auction (PC_FTV_2025_01)

All data are derived from documents published by GSE (Gestore dei Servizi Energetici) and the
Ministerial Decree of 30 December 2024 (DM). Source files are stored in `sources/` with SHA-256
checksums in `SHA256SUMS_sources.txt`. Rebuild everything with `python run_all.py`.

## Files

| File | Rows | Content |
|---|---|---|
| `data/raw/gse_pc_ftv_2025_01_tables_ABCD.csv` | 818 | Every row of GSE ranking tables A, B, C, D as published, with provenance |
| `data/processed/pc_ftv_2025_01_offers.csv` | 818 | One row per request: offer price, price corrections, reconstructed outcome |

Table counts: A 474 (admitted within the quota), B 40 (excluded), C 232 (eligible, outside the
quota), D 72 (withdrawn). The 706 eligible offers that enter the ranking are A + C.

## `data/raw/gse_pc_ftv_2025_01_tables_ABCD.csv`

| Column | Meaning |
|---|---|
| `table` | GSE table letter: A, B, C or D |
| `table_status` | `admitted_in_quota`, `excluded`, `eligible_not_in_quota`, `withdrawn` |
| `position` | Position number as printed in the GSE table |
| `request_code` | GSE request code (`FER…`), unique per request |
| `company` | Applicant as published by GSE (legal entity) |
| `vat` | VAT number as published |
| `region`, `province`, `municipality` | Plant location as published |
| `intervention` | `Nuova Costruzione` (new build) or `Potenziamento` (capacity upgrade) |
| `rebate_pct` | Offered percentage reduction on the upper strike price |
| `asbestos_removal` | `SI`/`NO`: plant replacing asbestos roofing (first priority criterion; price correction of up to +27 EUR/MWh after the ranking) |
| `rebuild_agri_same_area` | Flag as published (filled only for upgrades) |
| `suitable_area_art20` | `SI`/`NO`: plant in a suitable area under Legislative Decree 199/2021, art. 20 (priority criterion) |
| `storage_modulation` | `SI`/`NO`: storage for modulation (priority criterion) |
| `ppa_10y` | `SI`/`NO`: 10-year PPA (priority criterion) |
| `completed_at` | Date and time the application was completed (last tie-break criterion) |
| `kw_nominal` | Nominal capacity, kW |
| `kw_nominal_cumulated` | "Potenza nominale cumulata" as printed by GSE, kW. It is a per-request value (capacity aggregated under the scheme's rules on related installations), **not** a running sum down the ranking |
| `kw_quota_art38` | Capacity for which support is requested (for the 3 capacity upgrades, nominal capacity includes the existing plant) and that counts against the auction quota, kW. DM art. 3(8) (PDF p. 12) lets the producer apply for only part of the plant's capacity. In Table A, 219 of 474 admitted offers request less than their nominal capacity (7,698 MW requested vs 8,602 MW nominal); 95% is the most frequent share among partial requests. |
| `src_file`, `src_sha256`, `src_page`, `src_line` | Provenance: source PDF, its SHA-256, page (1-based) and line within that page (1-based) of the `pdftotext -layout` output (poppler 24.02) |

All values are stored as text in the CSV: keep `vat` as a string (leading zeros). `completed_at` is printed by GSE
as `d/m/yy H.MM` (local Italian time, minute precision). Empty priority flags mean "not applicable / not printed", not `NO`.

Flag columns are located by horizontal position in the PDF text layout (see `src/extract_gse_2025.py`;
tested with poppler 24.02).

**Priority flags are declared values.** The header of GSE Table A states that for the priority criteria
the table shows the values declared by the applicant (not values verified by GSE). Any analysis of these
flags must keep this in mind.

## `data/processed/pc_ftv_2025_01_offers.csv`

| Column | Meaning | Rule |
|---|---|---|
| `request_code`, `table`, `position`, `region`, `rebate_pct` | As in the raw file | |
| `macro_area_dm` | `North`, `Centre`, `South_Islands` | DM Annex 1 §2 (PDF p. 23) |
| `offer_price_eur_mwh` | PES × (1 − rebate/100), PES = 90.689 EUR/MWh | Call PC_FTV_2025_01, p. 2 |
| `regional_correction_eur_mwh` | +10 North, +4 Centre, 0 South and Islands; added to the awarded price, not used in the ranking | DM Annex 1 §2 c. 2 (PDF p. 23) |
| `asbestos_correction_eur_mwh` | Maximum correction: +27 for plants declaring asbestos replacement. The actual correction is reduced pro rata if the PV area exceeds the replaced asbestos area (not observable); added to the awarded price, not used in the ranking | DM Annex 1 §2 c. 1 (PDF p. 23); Operating Rules pp. 40, 75 |
| `mw_quota` | `kw_quota_art38` / 1000 | |
| `admitted_reconstructed` | 1 if admitted by the reconstruction in `src/ranking_2025.py`. Rows of tables B and D are not part of the eligible supply curve and are always 0: for them 0 means excluded/withdrawn, not "lost the auction" | Tests in `tests/` |

Regions: North = Emilia-Romagna, Friuli-Venezia Giulia, Liguria, Lombardia, Piemonte, Trentino-Alto Adige,
Valle d'Aosta, Veneto; Centre = Lazio, Marche, Toscana, Umbria, Abruzzo (DM Annex 1 §2).

## Known gaps and caveats

- **Strike prices.** The DM (Annex 1, Table 1) lists 80 / 95 / 65 EUR/MWh for PV. DM art. 5(5) (PDF p. 13)
  requires GSE to update them in each call by the national industrial producer price index (ISTAT), for the
  average cumulated inflation since the DM entered into force. The call PC_FTV_2025_01 (p. 2) applies this
  for February–April 2025 and sets 76.369 / 90.689 / 62.050 EUR/MWh (factor about 0.9546 on all three
  prices). The data use the call values. The ISTAT index values behind the factor are still to be checked.
- **Not modelled:** the +5 EUR/MWh correction for floating PV (not identifiable from the tables), the
  refurbishment coefficient D (no refurbishment in the data: only new builds and 3 upgrades) and the
  reduction for capital grants (DM Annex 1 §4; not observable).
- **Excluded and withdrawn requests (B, D)** are not part of the published supply curve; when and why
  they left the procedure is not documented in the tables.
- **One round only.** Offers are from a single competition, not independent replications.
- **Personal data.** The tables list applicants as published by GSE. An 11-digit VAT number does not prove
  a company (sole traders also have one). The 84 VAT numbers whose published name carries no legal form
  were checked on 7 December 2026: 71 are confirmed as companies (S.r.l., S.a.s.) by the EU VIES service;
  13 are not registered in VIES but carry numbered or group project-company names. No natural person
  was identified.
- **Near-duplicates.** 48 groups (107 rows) share applicant, municipality, capacity and rebate with different
  request codes (possibly split lots; unverified). 818 rows involve 557 VAT numbers. There is no plant identifier.
- **Quotas.** The call sets each quota as the minimum between the Directorial Decree value and 90% of the
  eligible expressions of interest (Bando p. 2); the published values are 600 / 1,000 / 8,000 MW, equal to
  the Directorial Decree values (Operating Rules Table 5), so the 90% cap did not bind.
- **Source documents** are reproduced unaltered in `sources/` as the source of record; copyright remains with
  their authors. The CC BY 4.0 licence covers only the data compiled in this repository.
