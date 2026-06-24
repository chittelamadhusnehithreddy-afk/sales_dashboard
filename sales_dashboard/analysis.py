import pandas as pd
import matplotlib.pyplot as plt
import os
from datetime import datetime


# just hardcoding the paths for now, ill fix this later maybe
DATA_PATH =  "sales_data.csv"
CHARTS_DIR = "../charts"
REPORTS_DIR = "../reports"

# make the folders if they dont exist
if not os.path.exists(CHARTS_DIR):
    os.makedirs(CHARTS_DIR)

if not os.path.exists(REPORTS_DIR):
    os.makedirs(REPORTS_DIR)


# step 1 - load the csv file and clean it up
def load_and_clean(path):

    df = pd.read_csv(path)
    print("loaded the file!")
    print("rows:", len(df))
    print("columns:", len(df.columns))

    rows_before = len(df)

    # drop rows where product or region is empty, we cant do anything with those
    df = df.dropna(subset=["Product", "Region"])

    # for missing units sold, use the middle value for that product
    # i learned about median from stackoverflow lol
    for product in df["Product"].unique():
        mask = df["Product"] == product
        median_units = df.loc[mask, "Units_Sold"].median()
        df.loc[mask, "Units_Sold"] = df.loc[mask, "Units_Sold"].fillna(median_units)

    # same thing for price
    for product in df["Product"].unique():
        mask = df["Product"] == product
        median_price = df.loc[mask, "Unit_Price"].median()
        df.loc[mask, "Unit_Price"] = df.loc[mask, "Unit_Price"].fillna(median_price)

    # and cost
    for product in df["Product"].unique():
        mask = df["Product"] == product
        median_cost = df.loc[mask, "Cost_Per_Unit"].median()
        df.loc[mask, "Cost_Per_Unit"] = df.loc[mask, "Cost_Per_Unit"].fillna(median_cost)

    rows_after = len(df)
    print("dropped rows:", rows_before - rows_after)
    print("clean rows:", rows_after)

    # calculate revenue and profit
    df["Revenue"] = df["Units_Sold"] * df["Unit_Price"]
    df["Profit"] = df["Revenue"] - (df["Units_Sold"] * df["Cost_Per_Unit"])

    # convert date column to actual dates so i can group by month
    df["Date"] = pd.to_datetime(df["Date"])
    df["Month"] = df["Date"].dt.to_period("M")

    return df


# step 2 - get the main numbers
def get_summary(df):

    total_revenue = df["Revenue"].sum()
    total_profit = df["Profit"].sum()
    total_orders = len(df)
    # margin = profit divided by revenue times 100 to get percent
    profit_margin = (total_profit / total_revenue) * 100

    print("\n--- summary ---")
    print("total revenue: $" + str(round(total_revenue, 2)))
    print("total profit: $" + str(round(total_profit, 2)))
    print("profit margin:", round(profit_margin, 1), "%")
    print("total orders:", total_orders)

    # putting everything in a dict so i can pass it around
    summary = {}
    summary["total_revenue"] = total_revenue
    summary["total_profit"] = total_profit
    summary["total_orders"] = total_orders
    summary["profit_margin"] = profit_margin

    return summary


# step 3 - find the best products
def get_top_products(df):

    # group by product and add up revenue, profit, units
    product_data = df.groupby("Product")[["Revenue", "Profit", "Units_Sold"]].sum()

    # sort by revenue high to low and grab top 5
    product_data = product_data.sort_values("Revenue", ascending=False)
    top5 = product_data.head(5)

    print("\n--- top 5 products ---")
    for name, row in top5.iterrows():
        print(name, ":", "$" + str(round(row["Revenue"])))

    return top5


# step 4 - region breakdown
def get_regions(df):

    region_data = df.groupby("Region")[["Revenue", "Profit"]].sum()
    region_data = region_data.sort_values("Revenue", ascending=False)

    print("\n--- revenue by region ---")
    for region, row in region_data.iterrows():
        print(region, ":", "$" + str(round(row["Revenue"])))

    return region_data


# step 5 - monthly numbers for the trend chart
def get_monthly_trend(df):

    monthly = df.groupby("Month")[["Revenue", "Profit"]].sum()
    monthly = monthly.reset_index()
    # need to convert period to string or matplotlib gets confused
    monthly["Month"] = monthly["Month"].astype(str)

    return monthly


# step 6 - make all the charts
# TODO: maybe make this into separate functions later, this one is getting long
def make_charts(df, top5, regions, monthly):

    # colors i picked, tried to make them look nice
    colors = ["#2E86AB", "#27AE60", "#E67E22", "#E74C3C", "#8E44AD"]

    # chart 1 - bar chart for top products
    fig, ax = plt.subplots(figsize=(10, 6))

    bars = ax.bar(top5.index, top5["Revenue"], color=colors)

    # add dollar labels on top of each bar
    # got this from a youtube tutorial
    for bar in bars:
        h = bar.get_height()
        ax.text(
            bar.get_x() + bar.get_width() / 2,
            h + 500,
            "$" + str(round(h)),
            ha="center",
            fontsize=9
        )

    ax.set_title("Top 5 Products by Revenue")
    ax.set_ylabel("Revenue ($)")
    ax.set_xlabel("Product")
    plt.xticks(rotation=15)
    plt.tight_layout()
    plt.savefig(CHARTS_DIR + "/top_products.png")
    plt.close()
    print("saved top_products.png")

    # chart 2 - pie chart for regions
    fig, ax = plt.subplots(figsize=(8, 8))

    ax.pie(
        regions["Revenue"],
        labels=regions.index,
        autopct="%1.1f%%",
        colors=colors[:len(regions)],
        startangle=140
    )
    ax.set_title("Revenue by Region")
    plt.tight_layout()
    plt.savefig(CHARTS_DIR + "/region_distribution.png")
    plt.close()
    print("saved region_distribution.png")

    # chart 3 - line chart showing revenue and profit over time
    fig, ax = plt.subplots(figsize=(14, 6))

    x = range(len(monthly))
    ax.plot(x, monthly["Revenue"], marker="o", color="#2E86AB", label="Revenue")
    ax.plot(x, monthly["Profit"], marker="s", color="#27AE60", label="Profit")

    ax.set_xticks(x)
    ax.set_xticklabels(monthly["Month"], rotation=45, ha="right", fontsize=9)
    ax.set_title("Revenue vs Profit by Month")
    ax.set_ylabel("Amount ($)")
    ax.legend()
    plt.tight_layout()
    plt.savefig(CHARTS_DIR + "/monthly_trend.png")
    plt.close()
    print("saved monthly_trend.png")

    # chart 4 - grouped bar for categories
    cat_data = df.groupby("Category")[["Revenue", "Profit"]].sum()

    fig, ax = plt.subplots(figsize=(8, 6))
    width = 0.35
    x_pos = range(len(cat_data))

    # put the two bars side by side
    ax.bar([i - width/2 for i in x_pos], cat_data["Revenue"], width, label="Revenue", color="#2E86AB")
    ax.bar([i + width/2 for i in x_pos], cat_data["Profit"], width, label="Profit", color="#27AE60")

    ax.set_xticks(x_pos)
    ax.set_xticklabels(cat_data.index)
    ax.set_title("Revenue and Profit by Category")
    ax.set_ylabel("Amount ($)")
    ax.legend()
    plt.tight_layout()
    plt.savefig(CHARTS_DIR + "/category_breakdown.png")
    plt.close()
    print("saved category_breakdown.png")

    # chart 5 - horizontal bar for sales reps
    rep_data = df.groupby("Sales_Rep")["Revenue"].sum().sort_values()

    fig, ax = plt.subplots(figsize=(9, 5))
    bars = ax.barh(rep_data.index, rep_data.values, color=colors[:len(rep_data)])

    for bar in bars:
        w = bar.get_width()
        ax.text(w + 200, bar.get_y() + bar.get_height()/2, "$" + str(round(w)), va="center", fontsize=9)

    ax.set_title("Sales Rep Performance")
    ax.set_xlabel("Revenue ($)")
    plt.tight_layout()
    plt.savefig(CHARTS_DIR + "/sales_rep_performance.png")
    plt.close()
    print("saved sales_rep_performance.png")

    print("\nall charts done!")


# step 7 - write a report to a text file
def write_report(df, summary, top5, regions):

    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    report_path = REPORTS_DIR + "/sales_report.txt"

    rep_data = df.groupby("Sales_Rep")[["Revenue", "Profit"]].sum()
    rep_data = rep_data.sort_values("Revenue", ascending=False)

    # just building the report as a big string
    report = ""
    report += "=" * 50 + "\n"
    report += "SALES ANALYSIS REPORT\n"
    report += "Generated: " + now + "\n"
    report += "=" * 50 + "\n\n"

    report += "OVERALL NUMBERS\n"
    report += "-" * 30 + "\n"
    report += "Total Revenue : $" + str(round(summary["total_revenue"], 2)) + "\n"
    report += "Total Profit  : $" + str(round(summary["total_profit"], 2)) + "\n"
    report += "Profit Margin : " + str(round(summary["profit_margin"], 1)) + "%\n"
    report += "Total Orders  : " + str(summary["total_orders"]) + "\n\n"

    report += "TOP 5 PRODUCTS\n"
    report += "-" * 30 + "\n"
    count = 1
    for name, row in top5.iterrows():
        report += str(count) + ". " + name + " - $" + str(round(row["Revenue"])) + "\n"
        count += 1

    report += "\nREVENUE BY REGION\n"
    report += "-" * 30 + "\n"
    for region, row in regions.iterrows():
        pct = round((row["Revenue"] / summary["total_revenue"]) * 100, 1)
        report += region + " : $" + str(round(row["Revenue"])) + " (" + str(pct) + "%)\n"

    report += "\nSALES REP LEADERBOARD\n"
    report += "-" * 30 + "\n"
    count = 1
    for rep, row in rep_data.iterrows():
        report += str(count) + ". " + rep + " - $" + str(round(row["Revenue"])) + "\n"
        count += 1

    report += "\nCHARTS SAVED\n"
    report += "-" * 30 + "\n"
    report += "top_products.png\n"
    report += "region_distribution.png\n"
    report += "monthly_trend.png\n"
    report += "category_breakdown.png\n"
    report += "sales_rep_performance.png\n"

    report += "\n" + "=" * 50 + "\n"
    report += "end of report\n"
    report += "=" * 50 + "\n"

    # write to file
    f = open(report_path, "w")
    f.write(report)
    f.close()

    print("report saved to:", report_path)


# run everything
df = load_and_clean(DATA_PATH)
summary = get_summary(df)
top5 = get_top_products(df)
regions = get_regions(df)
monthly = get_monthly_trend(df)

make_charts(df, top5, regions, monthly)
write_report(df, summary, top5, regions)

print("\ndone! check the charts and reports folders")