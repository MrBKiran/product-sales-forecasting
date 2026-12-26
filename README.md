# Product Sales Forecasting

**Live page:** https://mrbkiran.github.io/product-sales-forecasting/

## What it does

A shop wants to know how many units of a product it will sell next week and how many to order. This project reads past invoices, forecasts each of the next seven days for ten regularly sold products, and turns the weekly total into an order quantity using the stock figures you type in. It also shows a range based on past forecast errors, and what was really sold.

## Architecture

```mermaid
flowchart TD
    zip[("Online Retail invoices")] --> ledger["ledger.py<br/>drop returns and non-products"]
    ledger --> panel["panel.py<br/>units per product per day,<br/>pick ten products"]
    panel --> features["features.py<br/>lags and 28-day statistics<br/>up to the forecast date"]
    features --> model["model.py<br/>last week, four-week average,<br/>boosted trees"]
    model --> run["run.py<br/>rolling weekly backtest"]
    run --> report[("reports/metrics.json")]
    run --> app["Streamlit app"]
    stock["stock.py<br/>order quantity"] --> app
    run --> export["export.py<br/>forecasts and daily units"]
    export --> json[("docs/data.json")]
    json --> page["Web page<br/>order sums in the browser"]
    stock --> page
```

| File | What it does |
|---|---|
| `src/sales/ledger.py` | Loads invoices, drops cancellations, postage and bad lines, and counts what it dropped |
| `src/sales/panel.py` | Builds the day-by-product table, finds closed days and complete weeks, picks the products |
| `src/sales/features.py` | Builds the model inputs using only days up to the forecast date |
| `src/sales/model.py` | Two simple rules and one model shared by all products |
| `src/sales/run.py` | Picks a method on four weeks and tests it on the next four |
| `src/sales/stock.py` | `max(0, demand + safety stock - on hand - arriving)`, rounded up |
| `src/sales/sample.py` | An invented shop for the tests and the demo |
| `src/sales/export.py` | Writes the ten products' forecasts and daily units for the web page |
| `app/streamlit_app.py` | Pick a product and week, see the forecast, work out an order |
| `docs/` | The web page: the forecasts, a chart and the order formula in JavaScript |

The ten products are chosen from the training period only. A test replaces all later sales and checks that nothing in a forecast changes.

## Setup (Windows PowerShell, Python 3.11)

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m pytest -q
$env:PYTHONPATH = "src"
.\.venv\Scripts\python.exe -m sales.run
.\.venv\Scripts\python.exe -m streamlit run app/streamlit_app.py
```

Tests run offline on invented examples and need no account.

The app fits the model when it first opens, which takes a little while.

## Web page

`docs/` is a static page. It shows the saved forecasts and works out the order in the browser, so the stock figures you type never leave it.

```
python -m http.server -d docs
```

Then open http://localhost:8000. To refresh the page's data, run `python -m sales.export` with `PYTHONPATH=src` after the steps above. `tests/test_site.py` checks the page against the Python code and needs Node.

## Data

Download [Online Retail](https://archive.ics.uci.edu/static/public/352/online+retail.zip) (UCI 352, Daqing Chen, CC BY 4.0) to `data/raw/online_retail.zip`. The invoices are not committed. `docs/data.json` is derived from them: daily units for the ten products plus this project's forecasts.

## Results

Ten products, four test weeks starting 7 to 28 November 2011. Error is the total miss divided by total units sold.

| method | validation error | test error | average miss per product-week | average bias |
|---|---|---|---|---|
| same as last week | 75% | 52% | 497 units | -29 |
| **four-week average, by weekday** | **55%** | **41%** | **399 units** | **-128** |
| boosted trees | 57% | 57% | 553 units | -295 |

The simple four-week average won on validation and again on test, so it is the method the app uses. The boosted trees fell short in the November rush, probably because a single year of data gives them no earlier Christmas to learn from.

The range was built to hold 80% of weeks and held 73% on test.

Full run record: `reports/metrics.json`.

## Limitations

An error of 41% is large: many buyers here are wholesalers. In the eight weeks tested, the largest single order line made up a third of a product's weekly sales on average, and 90% at most. Sales can understate demand when a product was out of stock. The dataset has no stock levels, so all stock inputs are your assumptions. The handbook's optional Rossmann store experiment is not included, because it needs a Kaggle account.
