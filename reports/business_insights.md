# Business Insights Report

**Data:** Amazon.in sale report of an Indian apparel seller (Kaggle "E-Commerce Sales Dataset"), 31 March 2022 to 29 June 2022.
**Method:** every figure below is calculated in `analysis/notebooks/ecommerce_sales_analysis.ipynb`. Money is in Indian rupees (1 lakh = 1,00,000; 1 crore = 1,00,00,000).

## Important limits of the data

- **Returns are recorded only for merchant-fulfilled orders.** For Amazon-fulfilled orders (70.6% of gross revenue) the file stops at "Shipped". Net revenue is therefore overstated by the returns that cannot be seen.
- There is **no customer ID**, so repeat purchases, customer value and retention cannot be measured.
- There is **no cost data**, so everything is revenue, not profit.
- The period is **three months**, so seasonality cannot be separated from trend.

## Headline numbers

| Metric | Value |
|---|---|
| Gross revenue | ₹7.17 crore |
| Recorded returns | -₹13.88 lakh |
| Net revenue | ₹7.03 crore |
| Orders | 100,727 |
| Units sold | 108,480 |
| Products (styles) / SKUs | 1,369 / 7,093 |
| Average order value (mean / median) | ₹712 / ₹641 |
| Cancellation rate (order lines) | 14.5% |
| Return rate, merchant-fulfilled orders | 6.6% |

## Findings

1. **Orders are small and single-item.** The average order holds 1.08 units and the median order is ₹641.
2. **Two categories carry the business.** Set is 49.8% of net revenue and Kurta is 27.1%.
3. **Revenue is concentrated in a few styles.** The top 20% of styles (274) generate 75.8% of net revenue; the best seller, Western Dress JNE3797, earns ₹25.46 lakh alone.
4. **Sizes M, L, XL are 50.8% of units.** Sizes 4XL to 6XL are 1.4%.
5. **Five states generate 56.4% of net revenue:** Maharashtra, Karnataka, Telangana, Uttar Pradesh, Tamil Nadu. Bengaluru alone is 10.6%.
6. **14.5% of order lines are cancelled before shipping,** and the rate is higher on merchant-fulfilled lines (17.8%) than on Amazon-fulfilled lines (13.0%).
7. **6.6% of merchant-fulfilled revenue is returned,** with little difference between the large categories.
8. **Net revenue per day fell from month to month:** April ₹855,642, May ₹757,087, June ₹725,859. Order values held steady, so the fall is in the number of orders.
9. **Demand is even across the week.** The best day (Sunday) is 16% above the weakest (Thursday).

## Recommendations

These follow from the findings above. They are hypotheses to test, not proven actions.

1. **Record why orders are cancelled.** 14.5% of order lines are lost before shipping and the data gives no reason. Start with merchant-fulfilled orders, where the rate is 4.8 percentage points higher.
2. **Get the returns report for Amazon-fulfilled orders.** Until then, net revenue and return rates describe only 29.4% of the business.
3. **Protect stock of the top styles in sizes M, L, XL.** 326 styles produce 80% of revenue, so a stock-out there costs the most.
4. **Check whether the monthly decline is seasonal** by comparing with the same months of another year before reacting to it.
5. **Review the long tail.** 1,043 styles share the last 20% of revenue; some may not justify their stock.
6. **Focus delivery and advertising on the top five states,** which hold more than half of the revenue.
