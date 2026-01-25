import pandas as pd
import argparse
from datetime import date
from pathlib import Path

RAW_DATA_PATH = "data/raw"
CATEGORY_RULES_PATH = "data/category_rules.csv"
RULES = pd.read_csv(CATEGORY_RULES_PATH)
OUTPUT_PATH = "data/processed"

# Credit card statements are published on the 6th of each month.
# Download transactions data from 7th of last month to 6th of current month.


def monthly_summary(df):
    credit = df['Credit'].sum()
    debit = df['Debit'].sum()
    return credit, debit, credit-debit


def aggregate_data(df):
    # aggregate by category: sum credit and debit
    agg_df = df.groupby('Category').agg(
        {'Credit': 'sum', 'Debit': 'sum'})
    agg_df["Spent"] = agg_df['Debit'] - agg_df['Credit']
    return agg_df.sort_values(by='Spent', ascending=False)


def categorize_expenses(df):
    # returns category, whether rule matched
    for pattern, category in zip(RULES["pattern"], RULES["Category"]):
        mask = df['Description'].str.contains(
            pattern, case=False, regex=False, na=False)
        df.loc[mask, 'Category'] = category
        df.loc[mask, "matched_rule"] = True


def load_csv(month_start, account):
    path = Path(f"{RAW_DATA_PATH}/{month_start}/{account}.csv")
    print(f"Loading {month_start} expenses for {account} account from {path}")

    df = pd.read_csv(path, header=None)

    if account == 'credit':
        df = df.drop(df.columns[4], axis=1)  # drop card_number column

    df['Account'] = account

    schema = {
        'Date': str,
        'Description': str,
        'Debit': float,
        'Credit': float,
        'Account': str
    }
    df.columns = list(schema)
    df = df.astype(schema)

    return df


def load_monthly_data(date):
    accounts = ["credit", "chequing", "savings"]

    dfs = []
    for account in accounts:
        dfs.append(load_csv(date, account))

    return pd.concat(dfs)


def init_args():
    parser = argparse.ArgumentParser(
        usage="--agg-only Only aggregate an already processed month's transactions\n --dt Start of month for which to process. By default, processes last month's transactions")

    parser.add_argument('--agg-only', action='store_true',
                        help='Only aggregate an already processed month\'s transactions')
    parser.add_argument('--dt', type=str,
                        help='Start of month for which to process yyyy-mm-dd. By default, processes last month\'s transactions')

    return parser.parse_args()


def process(args):
    month_start = args.dt if args.dt is not None else date.today().replace(day=1)

    if not args.agg_only:
        # Load all transactions for this month
        all_df = load_monthly_data(month_start)

        # Categorize all expenses
        all_df["Category"] = "RESTAURANTS"
        all_df["matched_rule"] = False
        categorize_expenses(all_df)

        uncategorized_transactions = all_df[~all_df["matched_rule"]]
        if len(uncategorized_transactions) != 0:
            print(
                "The following transactions did not match any rules and were categorized as 'Restaurants'. \n \
                If they should be in a different category, edit the data/category_rules.csv"
            )
            print(uncategorized_transactions)

        # Save processed, unaggregated df to CSV
        output_path = f"{OUTPUT_PATH}/{month_start}-data.csv"
        print(f"Saving categorized data to {output_path}")
        all_df.to_csv(output_path)

    # Load processed data from CSV to df
    path = Path(f"data/processed/{month_start}-data.csv")
    print(f"Loading {month_start} categorized expenses from {path}")

    df = pd.read_csv(path)

    # Save aggregated df to CSV
    aggregated_data = aggregate_data(df)
    output_path = f"{OUTPUT_PATH}/{month_start}-aggregated.csv"
    print(f"Saving aggregated data to {output_path}")
    aggregated_data.to_csv(output_path)

    # Print the monthly summary
    print('\n\n')
    credit, debit, savings = monthly_summary(aggregated_data)
    print(
        f"Total income: {credit}CAD \n Total spending: {debit}CAD \n Total savings: {savings}CAD"
    )


args = init_args()
process(args)
