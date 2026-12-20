// S13 "Users in the web" (plan 003 D9.1): An invites a new user from the Users panel and takes a new link; Dana joins
// from it in another browser; Dana invites An to her project and An accepts on Invitations; a client connects through
// the connect page; An revokes that device. Light and dark; screenshots in ../test-output/s13/; console clean.
import { expect, test, type Page } from "@playwright/test";

const email = process.env.DEVHUB_E2E_EMAIL ?? "";
const password = process.env.DEVHUB_E2E_PASSWORD ?? "";
const project = "sample-project";
const CALLBACK = "http://127.0.0.1:53999/callback"; // the client's loopback address, answered by page.route
// scripts/e2e.py runs the Resend stand-in inside its own stack and sets this to "stub"; against another server the
// mail may be off or real, so the e-mail toast is not asserted (plan 008).
const mailStub = process.env.DEVHUB_E2E_MAIL === "stub";

async function shot(page: Page, name: string) {
  await page.screenshot({ path: `../test-output/s13/${test.info().project.name}-${name}.png` });
}

function watch(page: Page, errors: string[]) {
  page.on("pageerror", (error) => errors.push(error.message));
  page.on("console", (message) => {
    // No exception: signed-out pages ask GET /api/v1/auth/session, which answers 200 (plan 003 I27).
    if (message.type() === "error") errors.push(`console: ${message.text().slice(0, 200)} at ${message.location().url} on ${page.url()}`);
  });
}

test("S13 invite, join, accept, connect and revoke", async ({ page, browser }) => {
  test.skip(!email || !password, "DEVHUB_E2E_EMAIL and DEVHUB_E2E_PASSWORD are set by scripts/e2e.py");
  const theme = test.info().project.name;
  const dana = `dana-${theme}@example.com`; // one new user per theme project
  const errors: string[] = [];
  watch(page, errors);

  await page.goto("/login");
  await page.getByLabel("Email", { exact: true }).fill(email);
  await page.getByLabel("Password", { exact: true }).fill(password);
  await page.getByRole("button", { name: "Sign in" }).click();
  await expect(page).toHaveURL(/\/p\/[^/]+\/overview/);

  let link = "";
  await test.step("Users panel: invite, then a new link", async () => {
    await page.goto(`/projects?project=${project}`);
    const form = page.getByRole("form", { name: "Invite a user" });
    await form.getByLabel("E-mail to invite").fill(dana);
    await form.getByRole("button", { name: "Invite" }).click();
    const first = (await page.getByLabel("Invitation link").textContent()) ?? "";
    expect(first).toContain("/join/dhi_");
    if (mailStub) await expect(page.getByRole("status").filter({ hasText: `Invitation e-mailed to ${dana}.` })).toBeVisible();
    await expect(page.getByRole("table", { name: "Pending invitations" })).toContainText(dana);
    await shot(page, "invite");
    await page.getByRole("button", { name: `New link for ${dana}` }).click();
    const dialog = page.getByRole("dialog", { name: "New invitation link" });
    link = (await dialog.getByLabel("Invitation link").textContent()) ?? "";
    if (mailStub) await expect(page.getByRole("status").filter({ hasText: `New link e-mailed to ${dana}.` })).toBeVisible();
    expect(link).toContain("/join/dhi_");
    expect(link).not.toBe(first);
    await shot(page, "new-link");
    await dialog.getByRole("button", { name: "Done" }).click();
  });

  await test.step("a failed e-mail: its toast can be closed without closing the New link dialog", async () => {
    // The server answers as usual; only the status is changed in the browser, so the invitation really gets a new link.
    await page.route("**/invitations/*/link", async (route) => {
      const response = await route.fetch();
      await route.fulfill({ response, json: { ...(await response.json()), mail_status: "failed" } });
    });
    await page.getByRole("button", { name: `New link for ${dana}` }).click();
    const dialog = page.getByRole("dialog", { name: "New invitation link" });
    const toast = page.getByRole("alert").filter({ hasText: "Could not send the e-mail. Send the link yourself." });
    await expect(toast).toBeVisible();
    link = (await dialog.getByLabel("Invitation link").textContent()) ?? "";
    expect(link).toContain("/join/dhi_");
    await shot(page, "new-link-mail-failed");
    await toast.getByRole("button", { name: "Close" }).click();
    await expect(toast).toBeHidden();
    await expect(dialog).toBeVisible();
    await expect(dialog.getByLabel("Invitation link")).toHaveText(link);
    await dialog.getByRole("button", { name: "Done" }).click();
    await page.unroute("**/invitations/*/link");
  });

  const other = await browser.newContext({ colorScheme: theme === "dark" ? "dark" : "light", viewport: { width: 1440, height: 900 } });
  const joiner = await other.newPage();
  watch(joiner, errors);
  await test.step("Dana joins from the link", async () => {
    await joiner.goto(new URL(link).pathname);
    await expect(joiner.getByRole("heading", { name: new RegExp(`invites you to ${project}`) })).toBeVisible();
    await shot(joiner, "join");
    await joiner.getByLabel("Display name").fill("Dana Vu");
    await joiner.getByLabel("Password", { exact: true }).fill(`e2e-${theme}-password-long`);
    await joiner.getByRole("button", { name: "Create account and join" }).click();
    await expect(joiner).toHaveURL(new RegExp(`/p/${project}/`));
  });

  await test.step("An accepts Dana's invitation", async () => {
    const headers = { "X-DevHub-Request": "1" };
    const lab = `dana-lab-${theme}`;
    expect((await joiner.request.post("/api/v1/projects", { headers, data: { name: lab, description: "" } })).status()).toBe(201);
    expect((await joiner.request.post(`/api/v1/projects/${lab}/invitations`, { headers, data: { email, role: "member" } })).status()).toBe(201);
    await page.goto("/invitations");
    const card = page.getByRole("article", { name: lab });
    await expect(card).toContainText("Dana Vu");
    await shot(page, "invitations");
    await card.getByRole("button", { name: "Accept" }).click();
    await card.getByRole("button", { name: /Open project/ }).click();
    await expect(page).toHaveURL(new RegExp(`/p/${lab}/overview`));
  });
  await other.close();

  const device = `browser-${theme}`;
  await test.step("a client connects through the connect page", async () => {
    const registered = await page.request.post("/register", {
      data: { client_name: "e2e client", redirect_uris: [CALLBACK], grant_types: ["authorization_code", "refresh_token"],
        response_types: ["code"], token_endpoint_auth_method: "none" } });
    expect(registered.status()).toBe(201);
    const query = new URLSearchParams({ response_type: "code", client_id: (await registered.json()).client_id,
      redirect_uri: CALLBACK, code_challenge: "E9Melhoa2OwvFrEMTJguCHaoeK1t8URWbuGJSstw-cM", code_challenge_method: "S256",
      state: "s13" });
    const authorize = await page.request.get(`/authorize?${query}`, { maxRedirects: 0 });
    expect(authorize.status()).toBe(302);
    await page.route(`${CALLBACK}**`, (route) => route.fulfill({ contentType: "text/plain", body: "ok" }));
    const location = authorize.headers().location ?? "";
    expect(location).toContain("/connect?request=dhq_");
    await page.goto(location);
    await expect(page.getByRole("heading", { name: "Connect e2e client" })).toBeVisible();
    await page.getByLabel("Device name").fill(device);
    await shot(page, "connect");
    await page.getByRole("button", { name: "Allow" }).click();
    await page.waitForURL(new RegExp(`^${CALLBACK}\\?code=dhk_.*state=s13`));
  });

  await test.step("My devices: revoke it", async () => {
    await page.goto("/devices");
    const table = page.getByRole("table", { name: "My devices" });
    await expect(table).toContainText(device);
    await expect(table).toContainText("e2e client");
    await shot(page, "devices");
    await page.getByRole("button", { name: `Revoke ${device}` }).click();
    await page.getByRole("dialog").getByRole("button", { name: "Revoke" }).click();
    await expect(table).not.toContainText(device);
  });

  expect(errors, "no page errors").toEqual([]);
});
