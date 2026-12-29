"""Business metrics and evidence-based manager recommendations."""

from __future__ import annotations

import numpy as np
import pandas as pd


def _records(frame: pd.DataFrame) -> list[dict]:
    return frame.to_dict(orient="records")


def analyze(sales: pd.DataFrame, feedback: pd.DataFrame) -> dict:
    if sales.empty:
        raise ValueError("No valid sales rows are available for analysis")
    by_item = sales.groupby("item", as_index=False).agg(units_sold=("sold_quantity", "sum"), revenue=("revenue", "sum"), unsold_quantity=("unsold_quantity", "sum"))
    by_item = by_item.sort_values(["units_sold", "item"], ascending=[False, True])
    by_category = sales.groupby("category", as_index=False).agg(units_sold=("sold_quantity", "sum"), revenue=("revenue", "sum"), unsold_quantity=("unsold_quantity", "sum")).sort_values("revenue", ascending=False)
    by_date = sales.groupby("order_date", as_index=False).agg(units_sold=("sold_quantity", "sum"), revenue=("revenue", "sum"), unsold_quantity=("unsold_quantity", "sum")).sort_values("order_date")
    by_slot = sales.groupby("time_slot", as_index=False).agg(units_sold=("sold_quantity", "sum"), revenue=("revenue", "sum")).sort_values("units_sold", ascending=False)
    item_by_slot = sales.groupby(["item", "time_slot"], as_index=False).agg(units_sold=("sold_quantity", "sum"))
    daily = by_date.sort_values(["units_sold", "order_date"], ascending=[False, True]).iloc[0]
    most_unsold_day = by_date.sort_values(["unsold_quantity", "order_date"], ascending=[False, True]).iloc[0]
    feedback_by_item = feedback.groupby("item", as_index=False).agg(average_rating=("rating", "mean"), average_wait_minutes=("wait_minutes", "mean"), feedback_count=("feedback_id", "count")) if not feedback.empty else pd.DataFrame(columns=["item", "average_rating", "average_wait_minutes", "feedback_count"])
    rating_wait_corr = float(feedback[["rating", "wait_minutes"]].corr().iloc[0, 1]) if len(feedback) > 1 and feedback["rating"].nunique() > 1 and feedback["wait_minutes"].nunique() > 1 else None
    top_item = by_item.iloc[0]
    top_item_slot = item_by_slot[item_by_slot["item"] == top_item["item"]].sort_values(["units_sold", "time_slot"], ascending=[False, True]).iloc[0]
    positive_items = by_item[by_item["units_sold"] > 0]
    slow_item = positive_items.sort_values(["units_sold", "item"]).iloc[0]
    slot = by_slot.iloc[0]
    total_revenue = float(sales["revenue"].sum())
    total_units = int(sales["sold_quantity"].sum())
    total_unsold = int(sales["unsold_quantity"].sum())
    waits = feedback["wait_minutes"].to_numpy(dtype=float) if not feedback.empty else np.array([], dtype=float)
    ratings = feedback["rating"].to_numpy(dtype=float) if not feedback.empty else np.array([], dtype=float)
    observations = [
        f"{top_item['item']} sold the most: {int(top_item['units_sold'])} units across accepted transactions.",
        f"{slot['time_slot']} had the highest demand with {int(slot['units_sold'])} units sold.",
        f"{daily['order_date']} had the highest daily sales ({int(daily['units_sold'])} units); {most_unsold_day['order_date']} had the most unsold units ({int(most_unsold_day['unsold_quantity'])}).",
    ]
    recommendations = [
        f"Prepare more {top_item['item']} during {top_item_slot['time_slot']}; it led overall item demand with {int(top_item['units_sold'])} units, including {int(top_item_slot['units_sold'])} in that slot.",
        f"Review the preparation level for {slow_item['item']}; it had the lowest positive sales ({int(slow_item['units_sold'])} units) and {int(slow_item['unsold_quantity'])} unsold units.",
    ]
    return {
        "definitions": {"revenue": "sold_quantity * unit_price per accepted row", "units_sold": "sum of sold_quantity", "unsold_quantity": "prepared_quantity - sold_quantity per comparable accepted row"},
        "summary": {
            "total_revenue_inr": round(total_revenue, 2), "total_units_sold": total_units,
            "accepted_transactions": int(len(sales)), "total_unsold_quantity": total_unsold,
            "best_selling_item": str(top_item["item"]), "best_selling_item_units": int(top_item["units_sold"]),
            "slow_moving_item": str(slow_item["item"]), "slow_moving_item_units": int(slow_item["units_sold"]),
            "highest_demand_time_slot": str(slot["time_slot"]), "highest_demand_slot_units": int(slot["units_sold"]),
            "highest_sales_day": str(daily["order_date"]), "highest_sales_day_units": int(daily["units_sold"]),
            "most_unsold_day": str(most_unsold_day["order_date"]), "most_unsold_day_quantity": int(most_unsold_day["unsold_quantity"]),
            "average_rating": round(float(np.mean(ratings)), 2) if ratings.size else None,
            "average_wait_minutes": round(float(np.mean(waits)), 2) if waits.size else None,
            "median_wait_minutes": round(float(np.median(waits)), 2) if waits.size else None,
            "rating_wait_correlation": round(rating_wait_corr, 3) if rating_wait_corr is not None else None,
            "rating_wait_correlation_note": "Pearson correlation is descriptive only; this small synthetic sample cannot establish causation.",
        },
        "by_item": _records(by_item), "by_category": _records(by_category), "by_date": _records(by_date),
        "by_time_slot": _records(by_slot), "item_by_time_slot": _records(item_by_slot),
        "top_five_items": _records(by_item.head(5)), "bottom_five_items": _records(by_item.sort_values(["units_sold", "item"]).head(5)),
        "feedback_by_item": _records(feedback_by_item),
        "observations": observations, "recommendations": recommendations,
    }
