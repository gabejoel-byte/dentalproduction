"""Pure calculation functions for the dental production tracker.

No Flask/DB imports here on purpose -- these are plain functions over
numbers/dicts so they can be unit tested in isolation and reused by the
aggregation layer.
"""

from datetime import datetime


def net_production(gross, vat_rate):
    if gross is None:
        return 0.0
    return gross / vat_rate


def israel_wage(net_prod, pay_percentage):
    return net_prod * pay_percentage


def shift_hours(shift_start, shift_end):
    """shift_start/shift_end are 'HH:MM' strings or None. Returns float hours or None."""
    if not shift_start or not shift_end:
        return None
    fmt = "%H:%M"
    start = datetime.strptime(shift_start, fmt)
    end = datetime.strptime(shift_end, fmt)
    delta = (end - start).total_seconds() / 3600.0
    if delta < 0:
        delta += 24
    return delta


def hourly_wage(wage, hours):
    if not hours:
        return None
    return wage / hours


def israel_entry_computed(gross_production, pay_percentage, shift_start, shift_end, vat_rate, wage_override=None):
    """Returns dict of all derived values for one Israel shift entry.

    wage_override lets a small number of historical/edge-case entries (a flat
    stipend day with no measurable production, e.g.) record actual wage
    received instead of a value derived from gross_production.
    """
    net = net_production(gross_production, vat_rate)
    wage = wage_override if wage_override is not None else israel_wage(net, pay_percentage)
    hours = shift_hours(shift_start, shift_end)
    hourly = hourly_wage(wage, hours)
    return {
        "net_production": net,
        "wage": wage,
        "total_hours": hours,
        "hourly_wage": hourly,
    }


USA_COST_FIELDS = [
    "house_reimbursement", "house_cost", "health_insurance",
    "gas_reimbursement", "gas_cost", "flight", "bag_fee", "lab",
    "adjustments", "check1", "check2", "check3",
]


def usa_trip_total(trip):
    """trip is a dict-like with the USA_COST_FIELDS keys."""
    return sum(trip.get(field) or 0 for field in USA_COST_FIELDS)


def usa_trip_wage(gross_production, usa_wage_percentage):
    return (gross_production or 0) * usa_wage_percentage


def usa_daily_average(total, trip_days):
    if not trip_days:
        return None
    return total / trip_days


def usa_trip_computed(trip, usa_wage_percentage):
    total = usa_trip_total(trip)
    wage = usa_trip_wage(trip.get("gross_production"), usa_wage_percentage)
    daily_avg = usa_daily_average(total, trip.get("trip_days"))
    return {
        "total": total,
        "wage": wage,
        "daily_average": daily_avg,
    }


def opportunity_cost_for_month(
    usa_total_usd,
    exchange_rate,
    israel_avg_hourly_wage,
    missed_hours_per_day,
    days_away,
    max_monthly_hours,
    actual_israel_hours,
):
    """Replicates the 'USA + Israel + Opp. Cost' sheet's rows 3-21 model.

    All monetary results in NIS unless labeled _usd. Returns None-safe results
    (0 where a rate/hours input is missing) so the UI can still render partial data.
    """
    exchange_rate = exchange_rate or 0
    israel_avg_hourly_wage = israel_avg_hourly_wage or 0
    actual_israel_hours = actual_israel_hours or 0

    usa_income_nis = (usa_total_usd or 0) * exchange_rate
    missed_hours = missed_hours_per_day * days_away
    opportunity_cost = missed_hours * israel_avg_hourly_wage
    actual_profit_after_opp_cost = usa_income_nis - opportunity_cost

    hours_equivalent = (
        actual_profit_after_opp_cost / israel_avg_hourly_wage
        if israel_avg_hourly_wage else None
    )
    hours_per_week_equivalent = (
        hours_equivalent / 4 if hours_equivalent is not None else None
    )

    difference_vs_max = max_monthly_hours - actual_israel_hours
    additional_profit_if_maxed = difference_vs_max * israel_avg_hourly_wage
    total_theoretical_profit_nis = israel_avg_hourly_wage * max_monthly_hours
    total_theoretical_profit_usd = (
        total_theoretical_profit_nis / exchange_rate if exchange_rate else None
    )
    prorated_annual_value = (
        total_theoretical_profit_usd * 12
        if total_theoretical_profit_usd is not None else None
    )

    combined_total_nis = usa_income_nis + (
        israel_avg_hourly_wage * actual_israel_hours
    )
    hourly_rate_needed = (
        combined_total_nis / max_monthly_hours if max_monthly_hours else None
    )

    return {
        "usa_income_nis": usa_income_nis,
        "missed_hours": missed_hours,
        "opportunity_cost": opportunity_cost,
        "actual_profit_after_opp_cost": actual_profit_after_opp_cost,
        "hours_equivalent": hours_equivalent,
        "hours_per_week_equivalent": hours_per_week_equivalent,
        "max_monthly_hours": max_monthly_hours,
        "actual_israel_hours": actual_israel_hours,
        "difference_vs_max": difference_vs_max,
        "additional_profit_if_maxed": additional_profit_if_maxed,
        "total_theoretical_profit_nis": total_theoretical_profit_nis,
        "total_theoretical_profit_usd": total_theoretical_profit_usd,
        "prorated_annual_value": prorated_annual_value,
        "combined_total_nis": combined_total_nis,
        "hourly_rate_needed": hourly_rate_needed,
    }
