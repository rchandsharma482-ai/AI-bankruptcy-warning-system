# AI Bankruptcy Early Warning System — Complete Starter

This project is a Pandas-free educational prototype. It reads CSV/XLSX financial data, calculates financial indicators, produces transparent warning flags, screens unusual historical years with Isolation Forest, and shows suggested follow-up actions.

## Recommended setup
- Windows 10/11
- Python 3.12 (recommended for broad package compatibility)
- VS Code (optional; Notepad and Command Prompt can also be used)
- Internet for installing packages

The project deliberately does NOT use Pandas.

## Folder contents
- `app.py` — Streamlit application and dashboard
- `financial_analysis.py` — financial ratio calculations
- `risk_engine.py` — transparent warning rules and score
- `recommendations.py` — follow-up action suggestions
- `requirements.txt` — required libraries
- `sample_data/sample_company_financials.csv` — sample data
- `sample_data/sample_company_financials.xlsx` — same sample in Excel format
- `run_app.bat` — Windows launcher
- `check_setup.py` — checks Python and required package imports

## Step-by-step installation (Windows)
1. Extract the ZIP to a normal folder, e.g. Desktop.
2. Open the extracted `AI_Bankruptcy_Early_Warning_System_Full` folder.
3. Click the File Explorer address bar, type `cmd`, and press Enter. Command Prompt opens in the project folder.
4. Check Python:
   `py --version`
5. Create a virtual environment:
   `py -3.12 -m venv .venv`
   If Python 3.12 is not installed but `python --version` works, use:
   `python -m venv .venv`
6. Activate it:
   `.venv\\Scripts\\activate`
7. Upgrade pip:
   `python -m pip install --upgrade pip`
8. Install project packages:
   `python -m pip install -r requirements.txt`
9. Check package setup:
   `python check_setup.py`
10. Run the application:
    `python -m streamlit run app.py`
11. The app opens in your browser, usually at `http://localhost:8501`.

You can also double-click `run_app.bat` after packages have been installed.

## If package installation fails
- Make sure the terminal shows `(.venv)` before installing.
- Run `python --version` and `python -m pip --version`.
- If using Python 3.14 and a package has no compatible wheel, install Python 3.12 and recreate `.venv` using `py -3.12 -m venv .venv`.
- Do not install Pandas; it is not required by this project.
- Copy the full error message when asking for help.

## Input data format
Use one annual record per year and one currency consistently. Values must be numeric; avoid currency symbols. Required columns:

`Year, Revenue, EBIT, Net_Income, Total_Assets, Current_Assets, Current_Liabilities, Total_Liabilities, Total_Equity, Retained_Earnings, Operating_Cash_Flow, Interest_Expense`

At least 3 annual records are required. At least 5 years are needed for the optional Isolation Forest unusual-year screen.

## What the app calculates
- Working capital
- Current ratio
- Liabilities-to-assets ratio
- Net profit margin
- Return on assets (ROA)
- Interest coverage
- Operating cash flow / liabilities
- Year-over-year revenue growth

## How the warning score works
The score begins at zero and adds illustrative points when selected warning conditions occur. It is capped at 100. Higher points mean more warning indicators. Categories are Low (0–19), Moderate (20–39), and High (40–100). These thresholds are only for demonstrating the prototype; they are not universal bankruptcy cutoffs and have not been calibrated against an industry dataset.

## Machine learning
Isolation Forest is used only to flag unusual years compared with the company's own historical financial patterns. It does not predict bankruptcy, prove fraud, or estimate a bankruptcy probability.

## Important limitations
This is not a validated bankruptcy prediction model and is not trained on a verified dataset of bankrupt/non-bankrupt companies. Bankruptcy depends on legal, operational, market, financing and other factors beyond the ratios included here. Treat every alert as a prompt for further investigation by a qualified CA/financial professional.
