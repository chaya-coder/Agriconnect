import { expect, test } from "@playwright/test";
import { apiAs, farmerViaOtp, loginToken, resetDb, sessionFor } from "./helpers";

// E1 — the statement's demonstration: register (OTP, Kannada) -> list -> wallet funding -> three buyers bid -> reject one
// -> accept best -> pay -> dispatch -> complete, with transaction and points checked. Separate browser session per user.
for (const viewport of [{ width: 1280, height: 800, name: "desktop" }, { width: 360, height: 740, name: "360px" }]) {
  test(`E1 full trade (${viewport.name})`, async ({ browser }) => {
    await resetDb();
    const phone = viewport.name === "desktop" ? "9876500001" : "9876500002";

    // 1. farmer registers free with OTP and picks Kannada
    const f = await farmerViaOtp(browser, phone, "Test Farmer");
    await f.page.setViewportSize(viewport);
    const farmerToken = await f.page.evaluate(() => localStorage.getItem("ac_token"));
    const me = await apiAs(farmerToken!, "/me");
    expect(me.json.language).toBe("kn");
    expect(me.json.role).toBe("farmer");
    await f.page.evaluate(() => localStorage.setItem("ac_lang", "en"));   // stable English selectors (language switching is covered by E7)

    // profile completion -> 50 points
    await f.page.goto("/profile");
    await f.page.locator("#nm").fill("Test Farmer");
    await f.page.locator("#pl").selectOption("Shivamogga");
    await f.page.getByRole("button", { name: "Tomato" }).click();
    await f.page.locator("#ac").fill("3");
    await f.page.getByRole("button", { name: "Save profile" }).click();
    await f.page.waitForURL(/\/dashboard/);
    await expect.poll(async () => (await apiAs(farmerToken!, "/me")).json.points.available).toBe(50);

    // 2. list tomatoes (typed)
    await f.page.goto("/listings/new");
    await f.page.locator("#q").fill("1000");
    await f.page.locator("#e").fill("2500");
    await f.page.locator("#m").fill("1800");
    await f.page.getByRole("button", { name: "Publish & start bidding" }).click();
    await f.page.waitForURL(/\/listings\/\d+$/);
    const listingId = Number(f.page.url().split("/").pop());
    await expect(f.page.getByText("Live updates on")).toBeVisible();

    // 3. a buyer shows wallet, adds sandbox funds, sees history
    const buyers = [] as { page: import("@playwright/test").Page; token: string; name: string }[];
    for (const [email, name] of [["buyer1@agriconnect.demo", "Bengaluru Fresh Mart"], ["buyer2@agriconnect.demo", "Davangere Wholesale Traders"], ["buyer3@agriconnect.demo", "Nashik AgroFoods Ltd"]]) {
      const token = await loginToken(email);
      const s = await sessionFor(browser, token);
      await s.page.setViewportSize(viewport);
      buyers.push({ page: s.page, token, name });
    }
    const w = buyers[0].page;
    await w.goto("/wallet");
    await expect(w.getByText("Available balance")).toBeVisible();
    await w.getByRole("button", { name: "Add funds" }).first().click();
    await expect(w.getByText("Sandbox payment")).toBeVisible();
    await w.getByRole("button", { name: /^Pay .*sandbox/ }).click();
    await expect(w.getByText("Payment successful")).toBeVisible();
    await expect(w.getByRole("dialog").getByText(/TOPUP-/)).toBeVisible();
    await w.getByRole("button", { name: "Done" }).click();
    await expect(w.getByText("Added funds")).toBeVisible();

    // 4. three buyers bid and raise; the farmer sees live updates without reloading
    const bid = async (i: number, price: string, term?: "DELIVER") => {
      const p = buyers[i].page;
      await p.goto(`/listings/${listingId}`);
      if (term) await p.getByRole("radio", { name: /Farmer delivers/ }).click();
      await p.locator("#bp").fill(price);
      await p.getByRole("button", { name: /^(Place bid|Raise bid)$/ }).click();
      await expect(p.getByText(/Bid placed|Bid raised/)).toBeVisible();
    };
    await bid(1, "2100");                       // Davangere, pickup
    await expect(f.page.getByText("Davangere Wholesale Traders").first()).toBeVisible();   // live push, no reload
    await bid(0, "2200");                       // Bengaluru, pickup
    await bid(2, "2400", "DELIVER");            // Nashik, farmer delivers (far away)
    await bid(1, "2300");                       // Davangere raises
    await expect(f.page.getByText("Bengaluru Fresh Mart").first()).toBeVisible();

    // 5. FairDeal: highest price is not the best net
    await expect(f.page.getByText("Price reversal found")).toBeVisible();
    await expect(f.page.getByText(/MORE than/)).toBeVisible();

    // 6. reject one, accept the FairDeal-best bid; listing closes; transaction + pending points
    await f.page.getByRole("button", { name: "Reject" }).last().click();
    await expect(f.page.getByText(/Bid rejected/)).toBeVisible();
    await f.page.getByRole("button", { name: "Accept this bid" }).first().click();
    await f.page.getByRole("button", { name: "Yes, accept" }).click();
    await f.page.waitForURL(/\/transactions\/\d+/);
    const txnId = Number(f.page.url().split("/").pop());
    await expect(f.page.getByText(/points pending/)).toBeVisible();
    const txn = (await apiAs(farmerToken!, `/transactions/${txnId}`)).json;
    expect(txn.status).toBe("PENDING_PAYMENT");
    const winner = buyers.find((b) => b.name === txn.buyer)!;
    expect(Number(txn.amount)).toBeCloseTo((Number(txn.price) * Number(txn.quantity_kg)) / 100, 2);
    expect((await apiAs(farmerToken!, `/listings/${listingId}`)).json.status).toBe("SOLD");
    const pendingPts = (await apiAs(farmerToken!, "/me")).json.points.pending;
    expect(pendingPts).toBe(Math.floor(Number(txn.amount) / 100));
    // closed: no more bids
    expect((await apiAs(buyers[2].token, `/listings/${listingId}/bids`, { term: "PICKUP", price: 9999, quantity_kg: 100 })).status).toBe(409);

    // 7. buyer pays from wallet, gets a receipt; delivery confirmed; points confirmed
    await apiAs(winner.token, "/wallet/topup", { amount: 50000 }).then(async (r) => apiAs(winner.token, `/wallet/sandbox/pay/${r.json.intent_id}`, {}));
    await winner.page.goto(`/transactions/${txnId}`);
    await winner.page.getByRole("button", { name: /Pay .* from wallet/ }).click();
    await expect(winner.page.getByText("Paid from wallet")).toBeVisible();
    await expect(winner.page.getByText(/^RCPT-[0-9]/)).toBeVisible();
    await f.page.reload();
    await f.page.getByRole("button", { name: /Mark as dispatched/ }).click();
    await expect(f.page.getByText("Marked dispatched")).toBeVisible();
    await winner.page.reload();
    await winner.page.getByRole("button", { name: "Yes — confirm delivery" }).click();
    await expect(winner.page.getByText("Delivery confirmed")).toBeVisible();
    await f.page.reload();
    await expect(f.page.getByText(/points confirmed/)).toBeVisible();
    const pts = (await apiAs(farmerToken!, "/me")).json.points;
    expect(pts.pending).toBe(0);
    expect(pts.available).toBe(50 + 10 + pendingPts + 20 + 2 + 2);   // profile + listing + sale + accurate + respond(reject) + respond(accept)
    const final = (await apiAs(farmerToken!, `/transactions/${txnId}`)).json;
    expect(final.status).toBe("COMPLETED");
  });
}
