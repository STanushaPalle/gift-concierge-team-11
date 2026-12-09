# Backend filtering rules (from the Data and Model Spec, latest edit)

Combine all enabled conditions with AND. A product must pass every enabled condition.

| Condition | Product field | Keep when |
|---|---|---|
| Availability | `availability` | Value equals `in_stock`; always enabled. |
| Giftability | `is_giftable` | Value is TRUE; always enabled. |
| Minimum budget | `price` | `price >= budget_min`, when provided. |
| Maximum budget | `price` | `price <= budget_max`, when provided. |
| Delivery location | `delivery_zip_code` | Value equals the supplied destination ZIP. |
| Arrival deadline | `estimated_delivery_days` | Days <= `desired_arrival_date` - current_date. |
| Gift exclusions | `product_name` | Name contains none of the exclusion keywords; case-insensitive. |
| Category exclusions | `product_category` | Category is not in the selected exclusion list; exact match. |

## Processing logic
- Enable optional conditions only when provided.
- Trim exclusion keywords and ignore empty strings.
- Use literal substring matching, not regular expressions or semantic matching. Example: "AirPods" excludes names containing AirPods, airpods or AIRPODS.
- Remaining days are calendar days. Use the current date in America/Los_Angeles for the demo.
- Deadline checks require a known delivery destination. The frontend may visibly prefill 94704 for the demo.

## Output
`is_giftable` is TRUE or FALSE because some items are groceries.

## Notes from loading the sample data
- Raw availability values are `In stock`, `in stock`, `Out of stock`, `Buy in-store`. The loader stores them as `in_stock`, `out_of_stock`, `buy_in_store`, `unknown`.
- 35 products have no `estimated_delivery_days`; decide with Data whether a deadline check excludes them.
- Only ZIP 94704 has delivery data.
