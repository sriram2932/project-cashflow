# Project Cashflow

I have sat in progress meetings where the only cashflow figure anyone had was a single line on a spreadsheet from tender stage, months out of date. The QS knew the BOQ, the planner knew the dates, and nobody had put the two together. This tool does that join: give it a priced BOQ with a start and a finish date for each item, and it works out the monthly value, the cumulative S-curve, and the net cash after retention. Then, when the certified values start coming in, it compares them with the forecast and tells you how far ahead or behind the programme the work really is.

Give each BOQ item a shape as well as dates. Most construction work follows an S-curve: slow to start, fast in the middle, slow to finish. Preliminaries run flat, so they are linear. A lift package with a big deposit is front loaded. Landscaping at the end is back loaded. The tool spreads each item day by day following its shape, then adds the days into calendar months. The numbers below come from the sample BOQ in this repo, so you can check every figure by running the tool yourself.

## What it does

- **Forecasts monthly cashflow**: a BOQ CSV plus programme dates gives gross value, cumulative value and cumulative percent per month, with a text S-curve bar.
- **Handles five spread shapes**: linear, front, back, bell and s-curve. The s-curve is the default, and each shape is a cumulative curve, so an item's daily shares always add up to its amount.
- **Accounts for retention**: 5% held back each month by default (change it with `--retention`), released in full in the final month, so total net cash equals the contract sum.
- **Compares forecast with actuals**: feed in monthly certified values and get the variance per month, the cumulative variance, and how far ahead or behind the programme the work is, in months.
- **Exports the forecast**: text, Markdown or JSON reports, plus a CSV of the monthly figures for your own spreadsheet.

## The results

These are the real numbers from the sample data in this repo: a made up 4-storey residential block with 48 units, contract sum SGD 12,400,000, programme 12 October 2026 to 30 June 2027, 19 BOQ items.

### The headline

The peak month is April 2027 at SGD 2,505,614.83, just over a fifth of the contract sum in one month. The halfway point lands in March 2027, when the cumulative value reaches 61.57%. The average month is SGD 1,377,777.78, but the average hides the shape: October 2026 is only SGD 508,511.40 while April 2027 is nearly five times that. That is the point of the S-curve. A flat monthly average would leave the project short of cash in the spring.

### The shape of the curve

The first three months are quiet, 4.10%, 11.81% and 18.84% cumulative. Piling and pile caps are the only real work on site, and preliminaries tick along in the background. January and February pick up as the frame starts, 29.49% then 43.80%. March and April are the steep part: the frame, the slabs, the brickwork and the MEP rough-in all overlap, and the curve climbs from 43.80% to 81.77% in two months. May slows to 95.00% as the finishes wind down, and June is the tail at SGD 620,109.59, mostly landscaping, external works and the last of the painting.

### Retention

At 5%, the retention held back peaks at SGD 588,994.52 before it is released. The net cash column shows what the contractor actually receives: SGD 483,085.83 in October 2026, rising to SGD 2,380,334.09 in April 2027, and SGD 1,209,104.11 in June 2027, which includes the full retention release on top of June's own value.

### Forecast against actuals

The sample actuals cover October 2026 to February 2027. Every month certifies a little less than planned: October is SGD 46,211.40 short, November SGD 70,882.10, December SGD 71,026.82, January SGD 104,723.87 and February SGD 132,421.54. The cumulative variance by February is SGD 425,265.73 behind, which is 7.83% of the forecast cumulative. The tool reads that as about 0.24 months behind the forecast curve, roughly a week. The gap grows each month in dollars but stays small in programme terms, because the forecast months ahead are so much bigger. That is the number that matters in a progress meeting: a week behind, not a quarter of a million short.

## Sample data

- `data/sample_boq.csv` holds the 19 sample BOQ items for the made up 4-storey block. Amounts add up to SGD 12,400,000, the same contract sum as the variation-order-tracker sample.
- `data/sample_actuals.csv` holds certified values for October 2026 to February 2027, running a little behind the forecast.
- `examples/cashflow_report.md` is the Markdown forecast report for that BOQ.
- `examples/comparison.md` is the forecast compared with the sample actuals.
- `examples/forecast.csv` and `examples/forecast.json` are the same forecast as CSV and JSON.
- `scripts/make_sample_data.py` is the script that built the sample CSVs. It is only used to build the sample data, it is not part of the tool.
- The project, the items, the dates and the figures are all made up, to show the tool working. Nothing here is a real project or a real contract sum.

## How to run it

```bash
pip install -r requirements-dev.txt
python -m project_cashflow forecast data/sample_boq.csv
python -m project_cashflow compare data/sample_boq.csv data/sample_actuals.csv
python -m project_cashflow summary data/sample_boq.csv
```

Write the reports to files instead:

```bash
python -m project_cashflow forecast data/sample_boq.csv --format markdown --output examples/cashflow_report.md --csv examples/forecast.csv
python -m project_cashflow forecast data/sample_boq.csv --format json --output examples/forecast.json
python -m project_cashflow compare data/sample_boq.csv data/sample_actuals.csv --format markdown --output examples/comparison.md
python -m project_cashflow forecast data/sample_boq.csv --retention 0
```

## The BOQ file

A CSV with these columns: `id`, `description`, `trade`, `amount`, `start`, `finish`, `shape`. The shape column is optional and defaults to s-curve. Amounts may carry commas, a `$` sign or an `SGD` prefix. Dates are `YYYY-MM-DD`.

```csv
id,description,trade,amount,start,finish,shape
BQ-02,"Bored piling, 200 piles",Substructure,930000.00,2026-10-12,2026-11-20,s-curve
BQ-01,Preliminaries,Preliminaries,570000.00,2026-10-12,2027-06-30,linear
BQ-17,"Lifts, 2 units",MEP,790000.00,2026-12-14,2027-06-11,front
```

The actuals file is simpler: `month` in `YYYY-MM` and `value`.

```csv
month,value
2026-10,462300.00
2026-11,884700.00
```

## How the spread works

Each shape is a cumulative curve from 0 to 1 across the item's duration. A day's share is how much the curve rises over that day. Linear rises evenly. Front rises fast at first, so it is `1 - (1 - t)^2`. Back rises late, so it is `t^2`. Bell follows `(1 - cos(pi * t)) / 2`, a hump in the middle. The s-curve is the smoothstep `3t^2 - 2t^3`: slow, fast, slow. Because every share comes from the same curve, the daily amounts always add up to the item amount. The last day takes any rounding drift, so the total is exact to the cent.

Months with no work still appear in the forecast with zero gross, so the curve is continuous from the first start date to the last finish date. An item that runs a single day puts its whole amount in that day's month.

## How the comparison works

The variance for a month is the actual certified value minus the forecast gross for that month. The cumulative variance is the same on the running totals. The months ahead or behind figure comes from the cumulative curves: the tool finds where the forecast cumulative reaches the actual cumulative value, interpolating between months, and compares that point with the last month that has actuals. A negative number means behind. In the sample, the actual cumulative of SGD 5,005,600 sits 0.24 months before the end of February 2027 on the forecast curve, so the work is about a week behind.

## Scope and limits

- The forecast is only as good as the dates. If the programme dates are wrong, the S-curve is wrong, however neatly it is drawn. Check the steep part against the programme before you trust it.
- The shapes are planning assumptions, not measured productivity. A real item may run faster or slower than its shape, and the tool cannot know that until the actuals come in.
- Retention is one flat rate for the whole job, released in full in the final month. Real contracts release half at practical completion and half after the defects period, and some hold retention against individual trades. This tool does not model that.
- The comparison needs actuals inside the forecast months. A month outside the programme is rejected, because there is nothing to compare it with.
- There is no GST in the figures. Add it in your own spreadsheet if the contract needs it.
- The register is plain CSV files. There is no multi-user locking, so keep them in version control and commit after each change.

## Running the tests

```bash
python -m pytest
```

85 tests, covering the spread shapes, the monthly forecast, retention, the actuals comparison, the reports and the CLI end to end.
