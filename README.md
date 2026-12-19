# Stock Revive

[![Database Tests](https://github.com/Rahul5021/stock-revive/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/Rahul5021/stock-revive/actions/workflows/ci.yml)

A footwear inventory and sales analytics prototype built with Python, Pandas, Streamlit and SQLite.

Stock Revive combines size-level inventory monitoring, rule-based stock alerts, sales analytics and transactional database management to support footwear retail decisions.

## Business Problem

In footwear retail, popular sizes can sell out while other sizes of the same style remain unsold. New arrivals receive attention, leaving older stock overlooked and money tied up.

This project explores how size-level stock visibility and sales analysis can support stock-review and clearance decisions.

The problem was inspired by my experience helping with my family's footwear business in Nepal.

## Technology Stack

| Technology | Purpose |
|---|---|
| Python | Application logic and data processing |
| Pandas | Data manipulation and business analytics |
| SQLite | Persistent inventory and sales storage |
| SQL | Data retrieval and transactional updates |
| Streamlit | Interactive dashboard and user interface |
| unittest | Automated database testing |
| GitHub Actions | Continuous integration |
| Git and GitHub | Version control and development workflow |

## Current Features

- Adjustable style-level stock-review rules.
- Size-level inactivity alerts.
- Customer-size stock search.
- Stock map showing remaining quantities by style and size.
- Discount calculator with gross profit and below-cost warnings.
- Downloadable stock-review CSV.
- SQLite storage with a one-time synthetic data import.
- Sale recording that updates inventory and sales within a single database transaction.
- Validation that prevents selling more stock than available.
- Sales analytics with date filtering, daily revenue and gross-profit trends, transaction history and CSV export.
- Suggested review actions based on stock age, inactivity and the number of sizes remaining.
- Automated database testing and continuous integration.

## Application Screenshots

### 1. Inventory Overview

<img src="screenshots/overview.png" alt="Stock Revive inventory overview showing stock metrics and flagged items" width="850">

The overview provides a snapshot of footwear inventory, highlighting styles and pairs requiring attention alongside their associated purchase costs.

Adjustable rules help shop owners identify stock for manual review based on age, inactivity and remaining sizes.

### 2. Size-Level Stock Alerts

<img src="screenshots/size-alerts.png" alt="Size-level inventory alerts with suggested review actions" width="850">

Footwear inventory requires analysis beyond the product level. Individual sizes can remain unsold even when other sizes of the same style continue selling.

Stock Revive flags inactive style-size combinations and suggests review actions. This helps uncover inventory issues that broader style-level monitoring may miss.

### 3. Sales Analytics

<img src="screenshots/sales-analytics.png" alt="Sales analytics dashboard showing revenue and gross profit trends" width="850">

The sales dashboard summarises:

- Pairs sold.
- Sales revenue.
- Cost of goods sold.
- Gross profit.

Date filters and visualisations make it easier to explore transaction patterns and understand sales performance.

### 4. Record a Sale

<img src="screenshots/record-sale.png" alt="Sale recording form with stock availability and selling price" width="850">

Users can record transactions directly in the application.

Each valid sale updates the SQLite sales records and available inventory in a single database transaction, helping maintain data consistency.

**Note:** All screenshots use synthetic demonstration data. The alerts support stock-review decisions; they are not validated predictions of future demand or confirmed dead stock.

## Data

The demo uses reproducible synthetic data for 50 footwear styles, each with sizes 5–10, with arrivals and sales within a one-year window.

Simulated patterns include:

- New stock selling well.
- Older stock with fragmented sizes.
- Older stock selling steadily.
- Recent slow-selling stock.

Simulation labels are excluded from alert calculations. They describe how data was generated, not verified dead-stock labels.

## Alert Evaluation

Size-level inactivity thresholds of 30, 60 and 90 days were compared.

| Simulation scenario | 30 days | 60 days | 90 days |
|---|---:|---:|---:|
| Old-fragmented sizes | 25 | 25 | 25 |
| Old-steady sizes | 27 | 14 | 9 |
| Recent-slow sizes | 60 | 10 | 0 |

The results demonstrate a trade-off between early stock review and alert volume.

Simulation scenarios are not verified dead-stock labels, so these results do not establish predictive accuracy or an optimal threshold.

### Suggested Review Actions

The prototype distinguishes three suggested actions:

1. Check display and customer interest.
2. Review sales pace and price.
3. Clearance review.

At the default settings, clearance review requires:

- Stock aged at least 120 days.
- No more than two sizes remaining.
- At least 60 days without a sale for the flagged size.

These are starting rules for human review, not automatic discount decisions or validated recommendations.

## Database Design

The application uses SQLite to maintain persistent inventory and sales records.

| Table | Purpose |
|---|---|
| inventory | Stores style-size combinations, stock quantities, arrival dates and prices |
| sales | Stores individual sales transactions, quantities, prices and costs |
| metadata | Tracks database initialisation and the current inventory snapshot date |

Sales recording and inventory reduction occur within a single database transaction.

If sales insertion fails after inventory has been reduced, the transaction is rolled back to preserve database consistency.

Monetary amounts are stored as integer pence to avoid floating-point precision errors in financial calculations.

## Run Locally

### 1. Clone the repository

```bash
git clone https://github.com/Rahul5021/stock-revive.git
cd stock-revive
```

### 2. Install dependencies

```bash
python -m pip install -r requirements.txt
```

### 3. Generate demonstration data

```bash
python generate_data.py
```

### 4. Initialise the database

```bash
python database.py
```

### 5. Launch the application

```bash
python -m streamlit run app.py
```

The database imports CSV data only once. Regenerating the CSVs does not reset an existing database.

## Design Decisions

- Analyse individual sizes because style-level sales can hide inactive sizes.
- Use transparent, adjustable rules for the first prototype.
- Store monetary amounts as integer pence in SQLite.
- Record a sale and reduce stock within one database transaction.
- Use parameterised SQL for transaction inputs.
- Explicitly close SQLite connections after each operation.
- Validate imported sale dates against stock arrival and the snapshot date.
- Roll back the entire import if validation fails.
- Use isolated temporary databases for automated testing.
- Automate regression testing through GitHub Actions.

## Validation Performed

### Manual Application Validation

- Confirmed sidebar filters, size selection and tabs update.
- Checked CSV export totals against the dashboard.
- Checked discount calculations and the zero-sales scenario.
- Recorded two one-pair sales; total stock fell from 2,825 to 2,823.
- Confirmed an attempt to sell beyond available stock was rejected.
- Confirmed recorded sales and reduced stock persist after restarting the application.
- Confirmed all three suggested actions appear in the review CSV.

The tested snapshot contained:

| Suggested action | Flagged combinations |
|---|---:|
| Display and customer-interest review | 60 |
| Sales-pace and price review | 37 |
| Clearance review | 15 |
| Total | 112 |

### Automated Database Testing

The project includes 14 automated database tests implemented using Python's built-in unittest framework.

| Test | Behaviour verified |
|---|---|
| Successful sale | Inventory and sales records update correctly |
| Overselling | Sales exceeding available stock are rejected |
| Exact stock sale | All remaining stock can be sold |
| Out-of-stock sale | Additional sales are rejected |
| Invalid quantities | Invalid quantity types and values are rejected |
| Unknown SKU | Nonexistent products cannot be sold |
| Backdated sale | Sales before the current snapshot are rejected |
| Future sale | Future-dated transactions are rejected |
| Invalid date format | Malformed dates are rejected |
| Negative price | Negative sale prices are rejected |
| Import validation | Invalid historical sales do not leave partial imports |
| Transaction rollback | Inventory is restored when sales insertion fails |
| Repeated initialisation | Existing records are not duplicated |
| Monetary precision | Currency values convert accurately to integer pence |

All 14 tests passed locally during development.

Tests use isolated temporary SQLite databases and do not modify the demonstration database.

## Run Tests

Execute the database test suite:

```bash
python -m unittest test_database -v
```

Alternatively, discover and execute all available tests:

```bash
python -m unittest discover -v
```

## Continuous Integration

GitHub Actions automatically executes the database test suite on pushes and pull requests.

The workflow tests compatibility across:

- Python 3.11
- Python 3.12
- Python 3.13

Workflow configuration:

`.github/workflows/ci.yml`

The initial automated workflow completed successfully.

Continuous integration helps detect regressions when changes are introduced to the repository.

[View GitHub Actions workflow history](https://github.com/Rahul5021/stock-revive/actions)

## Limitations

- Synthetic data; no real-world sales improvement has been measured.
- Alerts identify stock for review, not confirmed dead stock.
- Discount scenarios assume sales quantities; they do not predict demand.
- No incoming-stock, returns or stock-adjustment workflow yet.
- Current data assumes one delivery per style.
- VAT, payment fees and overheads are not modelled.
- Backdated sales before the current snapshot are not supported.
- Designed as a local, single-shop prototype.
- Review actions entered in exported CSVs are not imported into the application.
- Automated tests currently focus on database behaviour rather than complete application coverage.
- Alert thresholds and suggested review actions require further validation using real-world data.

## Future Development

- Simplify dashboard code and improve modularity.
- Extend automated testing to analytics and review-action boundaries.
- Prepare a concise portfolio case study covering the business problem, SQL design, analysis and limitations.
- Add incoming-stock functionality with appropriate batch and cost handling.
- Introduce returns and stock-adjustment workflows.
- Validate stock-review rules using real shop data when available.

## Skills Demonstrated

- Python programming.
- Pandas data manipulation.
- SQL and relational database design.
- Exploratory data analysis.
- Retail inventory and sales analytics.
- Business rule development and evaluation.
- Interactive dashboard development.
- Transactional data management.
- Automated testing and regression detection.
- Continuous integration and version control.
- Technical documentation.

## Author

**Rahul Agrawal**

MSc student developing practical projects in data analytics, data science and artificial intelligence.

[GitHub Profile](https://github.com/Rahul5021)
