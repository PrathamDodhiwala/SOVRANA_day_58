# SOVRANA | Day 58/60

[![Watch the demo](media/poster.jpg)](media/demo.mp4)

▶ **[Watch the demo video](media/demo.mp4)**
![Screenshot 1](media/screenshot-1.png)
![Screenshot 2](media/screenshot-2.png)
![Screenshot 3](media/screenshot-3.png)
![Screenshot 4](media/screenshot-4.png)
![Screenshot 5](media/screenshot-5.png)
![Screenshot 6](media/screenshot-6.png)

**Sovereign Debt, Fiscal Sustainability & Macro-Financial Risk Intelligence**

This is an entirely synthetic, educational research system. No actual country, treasury, bond, currency, credit rating, market data, forecast or investment recommendation is represented.

## Start here
- `model/SOVRANA_Financial_Model.xlsx`: 46 worksheets. Dashboard C6 selects economy (1–16), C7 selects scenario (1–43). Default: Caldran / Base. Formula-driven annual forecast, linked live schedules and yield curve. Blue source/snapshot sheets are not refreshed by the dropdown; regenerate them using Python. Controls are integer indices, not external-data connections.
- `data/`: input assumptions, 240 history records, 320 base forecast rows, 384 bonds, 13,760 stress annual rows, 688 scenario summaries, 30,000 simulation draws, fan curves, optimisation candidates and expected results.
- `validation/`: complete executed numerical cases and a stratified Excel sample with recalculated tolerances.
- `docs/`: methodology, BRD, dictionary, implementation handoff, insights and LinkedIn caption.
- `code/`: reproducible model, workbook spec generator, and JavaScript Excel builder. JSON specs are generated intermediate files (retained for reproducibility).

## Reproduction
Python 3.11+; install `pip install -r code/requirements.txt` and run from package root:
```sh
python code/model.py
python code/workbook_specs.py
node code/build_workbooks.mjs "$(pwd)"
```
Excel generation uses the @oai/artifact-tool runtime (not a generic npm dependency); the delivered XLSX files are usable independently of it. Python runs deterministically with documented seeds. Open Excel and enable normal automatic calculation. For live formulas, only change integer Dashboard selectors or source inputs within documented bounds; rerun Python for full validation and snapshots.

## Numerical conventions
LCU bn is one billion of each fictional local currency X01–X16; **never sum across economies**. RCU is a fictional reserve currency; exchange rates are LCU per RCU. All percent-valued input/output columns are decimals (0.025 = 2.5%). Fiscal balances are positive surplus; deficits positive borrowing need. Rates effective annual. End-year GDP and nominal balances, except explicit real GDP and opening columns. 2026 is the synthetic valuation date, 2027–2046 annual forecast.

## Delivered validation
99,598 numerical Python cases executed, all passing against stated tolerances; 2,419 stratified cases in companion validation workbook, all passing. Read-only workbook checks matched 1,640 live base forecast values with CSV, counted 4,491 Excel formulas across 46 sheets, and found no cached spreadsheet errors. These are internal mathematical and consistency checks, not independent external model certification.
