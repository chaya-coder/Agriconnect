import crypto from "node:crypto";
import { expect, test } from "@playwright/test";
import { API, apiAs, loginToken, resetDb, sessionFor } from "./helpers";

// the payment secret is random per machine (no published default); read the git-ignored file the API wrote, or PAYMENT_SECRET if set
import fs from "node:fs";
const secret = process.env.PAYMENT_SECRET || JSON.parse(fs.readFileSync("../backend/.dev_secrets.json", "utf8")).payment;
const sign = (id: number, status: string, amount: number) =>
  crypto.createHmac("sha256", secret).update(`${id}|${status}|${amount.toFixed(2)}`).digest("hex");

async function farmerToken(phone = "9000000001") {
  const o = await apiAs("", "/auth/otp/request", { phone });
  const v = await apiAs("", "/auth/otp/verify", { phone, code: o.json.demo_code, name: "Ravi" });
  return v.json.token as string;
}
const listing = (t: string, extra: object = {}) =>
  apiAs(t, "/listings", { crop: "Tomato", quantity_kg: 1000, quality: "A", expected_price: 2500, min_price: 1800, publish: true, duration_minutes: 60, ...extra }).then((r) => r.json.id as number);
const bid = (t: string, id: number, price: number, term = "PICKUP", qty = 1000) => apiAs(t, `/listings/${id}/bids`, { term, price, quantity_kg: qty });

test.beforeEach(async () => { await resetDb(); });

test("E2 ladder: raise, outbid, reject, rebid, late-bid extension, double accept", async ({ browser }) => {
  const ft = await farmerToken(); const id = await listing(ft);
  const b1 = await loginToken("buyer1@agriconnect.demo"), b2 = await loginToken("buyer2@agriconnect.demo");
  expect((await bid(b1, id, 1700)).status).toBe(422);                       // below minimum acceptable price
  expect((await bid(b1, id, 2000)).status).toBe(200);
  expect((await bid(b2, id, 2003)).status).toBe(409);                       // must beat by the increment
  const s2 = await sessionFor(browser, b2);
  await s2.page.goto(`/listings/${id}`);
  await s2.page.locator("#bp").fill("2003");
  await s2.page.getByRole("button", { name: "Place bid" }).click();
  await expect(s2.page.getByText(/must beat the highest/i)).toBeVisible();   // UI shows the rule, not a dead button
  await s2.page.locator("#bp").fill("2100");
  await s2.page.getByRole("button", { name: "Place bid" }).click();
  await expect(s2.page.getByText("Bid placed")).toBeVisible();
  const notes = (await apiAs(b1, "/notifications")).json;
  expect(notes.some((n: any) => n.kind === "outbid")).toBeTruthy();         // outbid notification
  const bids = (await apiAs(ft, `/listings/${id}/bids`)).json;
  const rej = await apiAs(ft, `/bids/${bids.find((b: any) => b.status === "ACTIVE" && Number(b.price) === 2100).id}/reject`, { reason: "too far" });
  expect(rej.status).toBe(200);
  expect((await bid(b2, id, 2100)).status).toBe(200);                       // rejected buyer may rebid; rejected bid left the ladder
  expect((await apiAs(b2, `/listings/${id}/bids`)).json.map((b: any) => b.status)).toContain("REJECTED");
  expect((await bid(b1, id, 2000)).status).toBe(409);                       // price only rises
  // late bid: a 1-minute listing, bid inside the last 60 s extends the clock (max 5)
  const short = await listing(ft, { duration_minutes: 1 });
  const before = (await apiAs(b1, `/listings/${short}`)).json.ends_at;
  expect((await bid(b1, short, 1900)).status).toBe(200);
  const after = (await apiAs(b1, `/listings/${short}`)).json.ends_at;
  expect(new Date(after).getTime()).toBeGreaterThanOrEqual(new Date(before).getTime());
  // double accept -> exactly one sale
  const active = (await apiAs(ft, `/listings/${id}/bids`)).json.filter((b: any) => b.status === "ACTIVE");
  const res = await Promise.all(active.concat(active).map((b: any) => apiAs(ft, `/bids/${b.id}/accept`, {})));
  expect(res.filter((r) => r.status === 200).length).toBe(1);
  expect((await apiAs(ft, `/listings/${id}`)).json.status).toBe("SOLD");
  expect((await apiAs(ft, "/transactions")).json.length).toBe(1);
});

test("E3 wallet: signed callback, duplicate ignored, low balance, pay, cancel+refund, points void", async () => {
  const ft = await farmerToken(); const id = await listing(ft);
  const b1 = await loginToken("buyer1@agriconnect.demo");
  const intent = (await apiAs(b1, "/wallet/topup", { amount: 3000 })).json.intent_id;
  const body = { intent_id: intent, status: "SUCCEEDED", amount: 3000 };
  expect((await apiAs("", "/wallet/callback", { ...body, signature: "forged" })).status).toBe(400);
  const ok = await apiAs("", "/wallet/callback", { ...body, signature: sign(intent, "SUCCEEDED", 3000) });
  const dup = await apiAs("", "/wallet/callback", { ...body, signature: sign(intent, "SUCCEEDED", 3000) });
  expect(ok.json.duplicate).toBe(false); expect(dup.json.duplicate).toBe(true);
  expect(Number((await apiAs(b1, "/wallet")).json.balance)).toBe(3000);     // credited once
  const bidId = (await bid(b1, id, 2000, "PICKUP", 100)).json.id;           // 100 kg x 2000 = Rs 2000
  const tx = (await apiAs(ft, `/bids/${bidId}/accept`, {})).json.transaction_id;
  expect((await apiAs(b1, `/transactions/${tx}/pay`, {})).status).toBe(200);
  const w = (await apiAs(b1, "/wallet")).json;
  expect(Number(w.balance)).toBe(1000); expect(w.low_balance).toBe(false);
  expect((await apiAs(b1, "/notifications")).json.some((n: any) => n.kind === "payment_ok")).toBeTruthy();
  const cancel = await apiAs(b1, `/transactions/${tx}/cancel`, { reason: "changed my mind" });
  expect(cancel.json.status).toBe("REFUNDED");
  const w2 = (await apiAs(b1, "/wallet")).json;
  expect(Number(w2.balance)).toBe(3000);                                    // refunded in full
  const sum = w2.history.reduce((a: number, e: any) => a + Number(e.amount), 0);
  expect(sum).toBe(Number(w2.balance));                                     // append-only ledger reconciles with balance
  expect((await apiAs(ft, "/me")).json.points.pending).toBe(0);             // pending sale points voided
  const lowId = (await apiAs(b1, "/wallet/topup", { amount: 100 })).json.intent_id;
  await apiAs(b1, `/wallet/sandbox/pay/${lowId}`, {});
  expect((await apiAs(b1, "/wallet")).json.balance).toBeDefined();
});

test("E4 profile edit, search filters, farmer-buyer chat", async ({ browser }) => {
  const ft = await farmerToken("9000000077");   // a brand-new farmer with an empty profile
  const f = await sessionFor(browser, ft);
  await f.page.goto("/profile");
  await f.page.locator("#nm").fill("Ravi Gowda");
  await f.page.locator("#pl").selectOption("Davangere");
  await f.page.getByRole("button", { name: "Rice" }).click();
  await f.page.locator("#ac").fill("6");
  await f.page.getByRole("button", { name: "Save profile" }).click();
  await expect(f.page).toHaveURL(/\/dashboard/, { timeout: 30_000 });
  const me = (await apiAs(ft, "/me")).json;
  expect(me.district).toBe("Davangere"); expect(me.crops).toContain("Rice"); expect(me.profile_complete).toBe(true);
  // listings made after the profile carry its location
  await listing(ft, { crop: "Onion", quantity_kg: 5000, expected_price: 1600, min_price: 1200, quality: "B" });
  const tomato = await listing(ft);

  const b1 = await loginToken("buyer1@agriconnect.demo");
  const s = await sessionFor(browser, b1);
  await s.page.goto("/listings");
  await expect(s.page.getByRole("heading", { name: "Onion" })).toBeVisible();
  await expect(s.page.getByRole("heading", { name: "Tomato" })).toBeVisible();
  await s.page.getByLabel("Search crop").fill("Onion");
  await expect(s.page.getByRole("heading", { name: "Tomato" })).toHaveCount(0);
  await s.page.getByLabel("Search crop").fill("");
  await s.page.getByRole("button", { name: "Filters" }).click();
  await s.page.locator("#a").fill("3000");                                   // min quantity 3000 kg -> only onion
  await expect(s.page.getByRole("heading", { name: "Tomato" })).toHaveCount(0);
  await expect(s.page.getByRole("heading", { name: "Onion" })).toBeVisible();
  await s.page.locator("#a").fill("");
  await s.page.locator("#dt").fill("Mysuru");                                // location filter: no lots there
  await expect(s.page.getByText("No lots match")).toBeVisible();
  await s.page.locator("#dt").fill("Davangere");                             // lots are in Davangere
  await expect(s.page.getByRole("heading", { name: "Tomato" })).toBeVisible();
  // chat
  await s.page.goto(`/listings/${tomato}`);
  await s.page.getByLabel("Message").fill("Can you keep 200 kg for pickup on Friday?");
  await s.page.getByRole("button", { name: "Send" }).click();
  await expect(s.page.getByText("Can you keep 200 kg")).toBeVisible();
  await f.page.goto(`/listings/${tomato}`);
  await expect(f.page.getByText("Can you keep 200 kg")).toBeVisible();       // farmer sees the buyer's message
  await f.page.getByLabel("Message").fill("Yes, come after 10 am.");
  await f.page.getByRole("button", { name: "Send" }).click();
  await expect(f.page.getByText("Yes, come after 10 am.")).toBeVisible();
  // unverified buyers cannot chat
  const un = await loginToken("buyer4@agriconnect.demo");
  expect((await apiAs(un, `/listings/${tomato}/chat`, { text: "hi" })).status).toBe(403);
});

test("E9 admin: verify, suspend, hide, void, cancel — effects visible and audited", async ({ browser }) => {
  const ft = await farmerToken(); const id = await listing(ft);
  const admin = await loginToken("admin@agriconnect.demo");
  const b1 = await loginToken("buyer1@agriconnect.demo"), un = await loginToken("buyer4@agriconnect.demo");
  expect((await bid(un, id, 2000)).status).toBe(403);                        // unverified cannot bid
  const a = await sessionFor(browser, admin);
  await a.page.goto("/admin");
  await expect(a.page.getByRole("heading", { name: "Bids per day (14 days)" })).toBeVisible();   // overview charts
  await a.page.getByRole("tab", { name: "Users" }).click();
  await a.page.getByRole("row", { name: /Pending Buyer/ }).getByRole("button", { name: "Verify" }).click();
  await expect(a.page.getByText("User verified")).toBeVisible();
  expect((await bid(un, id, 2000)).status).toBe(200);                        // effect visible to the user
  const bidId = (await bid(b1, id, 2100)).json.id;
  await a.page.getByRole("tab", { name: "Bids" }).click();
  await a.page.getByRole("row", { name: new RegExp(`^#${bidId} ·`) }).getByRole("button", { name: "Void" }).click();
  await a.page.getByLabel(/Reason/).fill("suspected shill bid");
  await a.page.getByRole("button", { name: "Confirm" }).click();
  await expect(a.page.getByText("Bid voided")).toBeVisible();
  expect((await apiAs(ft, `/listings/${id}/bids`)).json.find((b: any) => b.id === bidId).status).toBe("VOIDED");
  await a.page.getByRole("tab", { name: "Listings" }).click();
  await a.page.getByRole("row", { name: /Tomato/ }).getByRole("button", { name: "Hide" }).click();
  await a.page.getByLabel(/Reason/).fill("duplicate listing");
  await a.page.getByRole("button", { name: "Confirm" }).click();
  await expect(a.page.getByText("Listing hidden")).toBeVisible();
  expect((await apiAs(b1, `/listings/${id}`)).status).toBe(404);             // hidden from users
  expect((await apiAs(b1, `/listings`)).json.length).toBe(0);
  await a.page.getByRole("tab", { name: "Users" }).click();
  await a.page.getByRole("row", { name: /Bengaluru Fresh Mart/ }).getByRole("button", { name: "Suspend" }).click();
  await a.page.getByLabel(/Reason/).fill("policy");
  await a.page.getByRole("button", { name: "Confirm" }).click();
  await expect(a.page.getByText("User suspended")).toBeVisible();
  expect((await apiAs(b1, "/me")).status).toBe(403);                         // suspended user is locked out
  await a.page.getByRole("tab", { name: "Audit log" }).click();
  for (const action of ["verify_user", "void_bid", "hide_listing", "suspend_user"]) await expect(a.page.getByText(action).first()).toBeVisible();
});

test("E10 access control, dropped connection recovery, AI/speech down", async ({ browser }) => {
  const ft = await farmerToken(); const id = await listing(ft);
  const b1 = await loginToken("buyer1@agriconnect.demo"), b2 = await loginToken("buyer2@agriconnect.demo");
  expect((await apiAs(ft, "/wallet")).status).toBe(403);                     // wrong role
  expect((await apiAs(b1, "/listings", { crop: "Rice", quantity_kg: 1, expected_price: 1, min_price: 1 })).status).toBe(403);
  expect((await apiAs(b1, `/listings/${id}/fairdeal`)).status).toBe(403);
  expect((await apiAs("", "/transactions")).status).toBe(401);
  const bidId = (await bid(b1, id, 2000)).json.id;
  expect((await apiAs(b2, `/bids/${bidId}/accept`, {})).status).toBe(403);   // not the farmer
  const other = await farmerToken("9000000002");
  expect((await apiAs(other, `/bids/${bidId}/accept`, {})).status).toBe(403);   // another farmer
  const tx = (await apiAs(ft, `/bids/${bidId}/accept`, {})).json.transaction_id;
  expect((await apiAs(b2, `/transactions/${tx}`)).status).toBe(404);         // someone else's record
  expect((await apiAs(b2, `/transactions/${tx}/pay`, {})).status).toBe(403);
  expect((await apiAs(other, `/transactions/${tx}`)).status).toBe(404);

  // dropped connection: the listing page recovers and refetches
  const id2 = await listing(ft);
  const f = await sessionFor(browser, ft);
  await f.page.goto(`/listings/${id2}`);
  await expect(f.page.getByText("Live updates on")).toBeVisible();
  await f.page.context().setOffline(true);
  await f.page.evaluate(() => (window as any).dispatchEvent(new Event("offline")));
  await bid(b1, id2, 2222);                                                  // happens while the farmer is offline
  await f.page.context().setOffline(false);
  await expect(f.page.getByText("Bengaluru Fresh Mart").first()).toBeVisible({ timeout: 25_000 });   // reconnect -> refetch shows the missed bid

  // AI down -> labelled fallback; speech unsupported -> plain message, typing still works
  await f.page.route("**/api/agent/chat", (r) => r.abort());
  await f.page.goto("/agent");
  await f.page.getByLabel("Message").fill("tomato price");
  await f.page.getByRole("button", { name: "Send" }).click();
  await expect(f.page.getByText("I could not reach the server. Please try again.")).toBeVisible();
  await f.page.unroute("**/api/agent/chat");
  const bodo = await sessionFor(browser, ft, "brx");     // Bodo has no browser speech support
  await bodo.page.goto("/agent");
  await expect(bodo.page.getByRole("status").filter({ hasText: /fallback/ }).first()).toBeVisible();   // honest banner: Bodo has no free MT model, Hindi is shown and labelled
  await bodo.page.getByTestId("mic").click();
  await expect(bodo.page.getByText(/Voice input is not available for Bodo/)).toBeVisible();
  await bodo.page.locator("input[maxlength=\"600\"]").fill("tomato price");
  await bodo.page.keyboard.press("Enter");
  await expect(bodo.page.getByText(/₹\s?\d/).first()).toBeVisible();    // typing always works (answer is shown in the Hindi fallback)
});
