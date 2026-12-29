"""Save readable PNG charts for the manager's report."""

from __future__ import annotations

from pathlib import Path
from datetime import datetime

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd


def create_charts(sales: pd.DataFrame, output_dir: Path, feedback: pd.DataFrame | None = None) -> list[str]:
    output_dir.mkdir(parents=True, exist_ok=True)
    top = sales.groupby("item")["sold_quantity"].sum().sort_values(ascending=False).head(5).sort_values()
    fig, ax = plt.subplots(figsize=(9, 5))
    top.plot(kind="barh", ax=ax, color="#168a91")
    ax.set(title="Five Best-Selling Canteen Items", xlabel="Units sold", ylabel="Menu item")
    ax.grid(axis="x", alpha=0.2)
    fig.tight_layout()
    item_path = output_dir / "top_five_items.png"
    fig.savefig(item_path, dpi=150)
    plt.close(fig)

    daily = sales.groupby("order_date")["revenue"].sum().sort_index()
    fig, ax = plt.subplots(figsize=(10, 5))
    dates = [datetime.strptime(day, "%Y-%m-%d").date() for day in daily.index]
    ax.plot(dates, daily.values, marker="o", linewidth=2, color="#2563a6")
    ax.set(title="Daily Canteen Revenue", xlabel="Order date", ylabel="Revenue (INR)")
    ax.tick_params(axis="x", labelrotation=45)
    ax.grid(alpha=0.25)
    fig.tight_layout()
    daily_path = output_dir / "daily_revenue.png"
    fig.savefig(daily_path, dpi=150)
    plt.close(fig)

    category = sales.groupby("category")["revenue"].sum().sort_values(ascending=False)
    fig, ax = plt.subplots(figsize=(8, 5))
    category.plot(kind="bar", ax=ax, color=["#168a91", "#e6a23c", "#7868ae"][:len(category)])
    ax.set(title="Revenue by Menu Category", xlabel="Category", ylabel="Revenue (INR)")
    ax.tick_params(axis="x", labelrotation=0)
    ax.grid(axis="y", alpha=0.2)
    fig.tight_layout()
    category_path = output_dir / "category_revenue.png"
    fig.savefig(category_path, dpi=150)
    plt.close(fig)

    chart_paths = [item_path, daily_path, category_path]
    if feedback is not None and not feedback.empty:
        fig, ax = plt.subplots(figsize=(8, 5))
        ax.scatter(feedback["wait_minutes"], feedback["rating"], alpha=0.75, color="#7868ae", edgecolor="white")
        ax.set(title="Student Rating vs Waiting Time", xlabel="Wait (minutes)", ylabel="Rating (1–5)", yticks=[1, 2, 3, 4, 5])
        ax.grid(alpha=0.2)
        fig.tight_layout()
        feedback_path = output_dir / "wait_time_vs_rating.png"
        fig.savefig(feedback_path, dpi=150)
        plt.close(fig)
        chart_paths.append(feedback_path)
    return [str(path) for path in chart_paths]
