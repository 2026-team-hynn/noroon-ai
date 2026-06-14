region_costs = (
    HousingAggregator.get_region_monthly_costs(
        filtered_rows
    )
)

print(
    f"region_count={len(region_costs)}"
)

for region_name, cost in list(
    region_costs.items()
)[:10]:
    print(
        region_name,
        cost,
    )