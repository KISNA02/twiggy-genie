# Two-minute competition walkthrough

1. **Open the app.** Say “Twiggy Genie lets me order through this dashboard or an MCP-compatible assistant. Today I’m showing simulated checkout.” Point out the mode badge and state whether the server is using rules or a configured model.
2. **Create a clean profile.** Choose Try a demo. Open Profile, select vegetarian and peanut exclusion, set a ₹300 budget and save. Use a fictional address.
3. **Ask for dinner.** Enter “Order something spicy under ₹300 that arrives in 30 minutes, no peanuts.” Expand the tool trace. Point out price, restaurant, spice and ETA. Explain that menu tags cannot rule out cross-contact.
4. **Test a limit.** Say “Make it two.” If the total exceeds the cap, show the refusal and unchanged cart. Request “Preview order” again. Check the total, then confirm once.
5. **Track the order.** Open My orders and show the simulated timeline. Cancel immediately if it is still PLACED or ACCEPTED. Explain why preparation blocks cancellation.
6. **Show interoperability.** In MCP Inspector connect with a separate test token, list the eight tools and call view_cart. The new identity has an empty cart.
7. **Show evidence.** Open `evals/report.md`. Explain the 34 of 40 result honestly, including the missing Pune biryani and the separate high-value validation test.

## Optional second-confirmation demonstration

Use a fresh Bengaluru vegetarian account without a budget. Search for Mysore Masala Dosa at Chaat Hub 1 and verify the ₹343 price of D0001. Add six units. The total is ₹2,058. Preview, confirm once and show that no order has been placed. Confirm a second time and show the actual simulated order ID.

## Three-line project description

Twiggy Genie combines a React food-ordering dashboard with a FastAPI backend and eight authenticated MCP tools.
It checks diet, allergens, price and delivery constraints, then requires explicit confirmation before simulated checkout.
The local rule-based evaluation passed 34 of 40 supplied requests. Live provider testing and public deployment remain pending.
