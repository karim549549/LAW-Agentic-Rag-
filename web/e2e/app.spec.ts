import { expect, type Page, test } from "@playwright/test";

const article = {
  id: "law:90", series: "law", number: 90, book: "علاقات العمل", part: "علاقات العمل الفردية", chapter: "عقد العمل الفردى",
  branch: null, text: "تحدد مدة الاختبار فى عقد العمل، ولا يجوز أن تزيد على ثلاثة أشهر.", page: 40,
};
const answer = { claims: [{ text: "Probation can last three months at most.", articles: ["law:90"] }], articles: [article] };

/** Replies to each question in turn, and records what the page sent. */
async function reply(page: Page, ...events: [string, object][]) {
  const sent: { role: string; content: string }[][] = [];
  await page.route("**/api/chat", async (route) => {
    sent.push(route.request().postDataJSON().messages);
    const [type, data] = events[Math.min(sent.length, events.length) - 1];
    await route.fulfill({ contentType: "text/event-stream", body: `event: ${type}\ndata: ${JSON.stringify(data)}\n\n` });
  });
  return sent;
}

test("ask, open the cited article, and close it with the keyboard", async ({ page }) => {
  await page.setViewportSize({ width: 800, height: 900 });
  await reply(page, ["answer", answer]);
  await page.goto("/en");
  await page.getByRole("textbox").fill("How long can probation last?");
  await page.keyboard.press("Enter");
  await expect(page.getByRole("heading", { level: 1 })).toHaveText("How long can probation last?");
  const cite = page.getByRole("button", { name: "Open article 90" });
  await cite.click();
  await expect(page.getByRole("complementary")).toContainText("ثلاثة أشهر");
  await page.keyboard.press("Escape");
  await expect(page.getByRole("complementary")).toHaveCount(0);
  await expect(cite).toBeFocused();
});

test("a follow-up reply carries the conversation", async ({ page }) => {
  const sent = await reply(page, ["question", { text: "How long have you worked there?" }], ["answer", answer]);
  await page.goto("/en/ask?q=How much notice?");
  await expect(page.getByText("How long have you worked there?")).toBeVisible();
  await page.getByRole("textbox").fill("12 years");
  await page.keyboard.press("Enter");
  await expect(page.getByText("Probation can last three months at most.")).toBeVisible();
  expect(sent[1].map((m) => m.content)).toEqual(["How much notice?", "How long have you worked there?", "12 years"]);
});

test("a reload keeps the answer and does not ask again", async ({ page }) => {
  const sent = await reply(page, ["answer", answer]);
  await page.goto("/en/ask?q=Probation?");
  await expect(page.getByText("Probation can last three months at most.")).toBeVisible();
  await page.reload();
  await expect(page.getByText("Probation can last three months at most.")).toBeVisible();
  expect(sent).toHaveLength(1);
});

test("an error can be retried", async ({ page }) => {
  await reply(page, ["error", { code: "unavailable" }], ["answer", answer]);
  await page.goto("/en/ask?q=Probation?");
  await expect(page.getByText("The service is not running")).toBeVisible();
  await page.getByRole("button", { name: "Try again" }).click();
  await expect(page.getByText("Probation can last three months at most.")).toBeVisible();
});

test("an article number opens that article", async ({ page }) => {
  await page.goto("/ar");
  await page.getByRole("textbox").fill("مادة ١٣١");
  await page.keyboard.press("Enter");
  await expect(page).toHaveURL(/\/ar\/law\/law\/131$/);
  await expect(page.getByRole("heading", { level: 1 })).toContainText("١٣١");
});

test("switching language keeps the page and flips its direction", async ({ page }) => {
  await page.goto("/ar/law/law/131");
  await expect(page.locator("html")).toHaveAttribute("dir", "rtl");
  await page.getByRole("link", { name: "English" }).click();
  await expect(page).toHaveURL(/\/en\/law\/law\/131$/);
  await expect(page.locator("html")).toHaveAttribute("dir", "ltr");
});

test("Arabic text uses the Arabic fonts", async ({ page }) => {
  await page.goto("/ar");
  const cdp = await page.context().newCDPSession(page);
  await cdp.send("DOM.enable");
  await cdp.send("CSS.enable");
  const { root } = await cdp.send("DOM.getDocument");
  for (const [selector, family] of [["h1", "Amiri"], [".tagline", "IBM Plex Sans Arabic"]]) {
    const { nodeId } = await cdp.send("DOM.querySelector", { nodeId: root.nodeId, selector });
    await expect.poll(async () => (await cdp.send("CSS.getPlatformFontsForNode", { nodeId })).fonts[0]?.familyName).toContain(family);
  }
});

test("other sites cannot use the chat route", async ({ request }) => {
  const data = JSON.stringify({ messages: [{ role: "user", content: "hi" }] });
  const text = await request.post("/api/chat", { data, headers: { "Content-Type": "text/plain" } });
  expect(text.status()).toBe(415);
  const crossSite = await request.post("/api/chat", { data, headers: { "Content-Type": "application/json", "Sec-Fetch-Site": "cross-site" } });
  expect(crossSite.status()).toBe(403);
});

for (const path of ["/ar", "/en", "/ar/law", "/en/law/law/131"]) {
  test(`${path} fits a phone`, async ({ page }) => {
    await page.setViewportSize({ width: 360, height: 740 });
    await page.goto(path);
    expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(360);
  });
}
