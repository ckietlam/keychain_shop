// Run against the isolated Batch 01 lab. Creates two accounts and two COD orders.
const assert = require("node:assert/strict");
const { randomBytes } = require("node:crypto");
const path = require("node:path");
const { chromium } = require("playwright-core");

const web = "http://localhost:3000";
const api = "http://localhost:3001";
const mailpit = "http://127.0.0.1:8025";
const slug = "moc-khoa-ten-cua-ban";

async function register(context, email, password) {
  const response = await context.request.post(web + "/api/register", {
    data: {
      lastname: "Nguyen", name: "Batch Mot", email, phone: "0901123456",
      address: "123 Nguyen Trai", password, confirmPassword: password,
    },
  });
  assert.equal(response.status(), 200, "Next.js registration");
  return (await response.json()).userId;
}

async function login(page, email, password) {
  await page.goto(web + "/login");
  await page.locator("#email").fill(email);
  await page.locator("#password").fill(password);
  await page.getByRole("button", { name: "Đăng nhập", exact: true }).click();
  await page.waitForURL((url) => url.pathname === "/");
  const response = await page.request.get(web + "/api/auth/session");
  const session = await response.json();
  assert.ok(session.user?.id && session.user.email === email, "Credentials session");
}

async function getOrders(context) {
  const response = await context.request.get(web + "/api/my-orders");
  assert.equal(response.status(), 200);
  return (await response.json()).orders;
}

async function mailForOrder(code, expectedTotal) {
  const query = new URLSearchParams({ query: "subject:" + code });
  const until = Date.now() + 25000;
  while (Date.now() < until) {
    const response = await fetch(mailpit + "/api/v1/search?" + query);
    assert.equal(response.status, 200);
    const list = await response.json();
    const matching = (list.messages ?? []).filter((message) => message.Subject.includes(code));
    assert.ok(matching.length <= 1, "duplicate confirmation in Mailpit");
    if (matching.length === 1) {
      const result = await fetch(mailpit + "/api/v1/message/" + matching[0].ID);
      assert.equal(result.status, 200);
      const message = await result.json();
      assert.ok(message.HTML.includes(expectedTotal), "mail total");
      const link = message.HTML.match(/href="([^"]+\/order-lookup\?code=[^"]+)"/);
      assert.ok(link, "email lookup URL");
      return { url: new URL(link[1]), message };
    }
    await new Promise((resolve) => setTimeout(resolve, 600));
  }
  throw new Error("Confirmation did not arrive in Mailpit");
}

async function verify() {
  assert.equal(process.env.BATCH01_LAB, "1", "Use only the isolated Batch 01 lab");
  const tag = randomBytes(5).toString("hex");
  const emailA = "batch-a-" + tag + "@example.invalid";
  const emailB = "batch-b-" + tag + "@example.invalid";
  const password = "Demo!a2" + randomBytes(12).toString("hex");
  const getProduct = async () => {
    const response = await fetch(api + "/api/slugs/" + slug);
    assert.equal(response.status, 200);
    return response.json();
  };
  const product = await getProduct();
  assert.ok(product.tryOn);
  const variant = product.variants.find((entry) => entry.sizeLabel === "6 cm");
  assert.ok(variant && variant.stock >= 2);
  const browser = await chromium.launch({
    channel: "msedge", args: ["--use-fake-device-for-media-stream"],
  });
  const context = async () => {
    const ctx = await browser.newContext();
    await ctx.route("**/*", (route) => {
      const host = new URL(route.request().url()).hostname;
      return ["localhost", "127.0.0.1"].includes(host) ? route.continue() : route.abort();
    });
    return ctx;
  };
  try {
    const a = await context();
    const b = await context();
    const guest = await context();
    const idA = await register(a, emailA, password);
    const idB = await register(b, emailB, password);
    const page = await a.newPage();
    await login(page, emailA, password);
    await page.goto(web + "/product/" + slug);
    await page.getByRole("button", { name: /Ướm thử Camera/ }).click();
    const modal = page.getByRole("dialog", { name: /Virtual Try-On/ });
    await modal.getByLabel("Tải ảnh nền").setInputFiles(
      path.join(__dirname, "../../frontend/public/keychain-the-bai-front-back.jpg"),
    );
    await modal.getByRole("status").filter({ hasText: /Đưa bàn tay|Đã nhận diện/ }).waitFor();
    await modal.getByRole("button", { name: /^6 cm/ }).click();
    await modal.getByRole("button", { name: "Chọn kích thước 6 cm" }).click();
    await modal.waitFor({ state: "hidden" });
    await page.getByRole("button", { name: "Thêm vào giỏ hàng" }).click();
    await page.goto(web + "/cart");
    await page.getByRole("button", { name: "Tiến hành đặt hàng" }).click();
    await page.waitForURL("**/checkout");
    await page.getByPlaceholder(/VD: Số 123/).fill("123 Nguyen Trai");
    const create = page.waitForResponse((response) =>
      response.url() === web + "/api/orders" && response.request().method() === "POST",
    );
    await page.getByRole("button", { name: "Xác nhận đặt hàng (COD)" }).click();
    const placed = await create;
    assert.equal(placed.status(), 201, "checkout through the same-origin proxy");
    const posted = placed.request().postDataJSON();
    const key = placed.request().headers()["idempotency-key"];
    assert.ok(key);
    assert.equal(posted.items[0].variantId, variant.id);
    const order = await placed.json();
    assert.equal(order.subtotal, variant.price);
    assert.equal(order.total, variant.price + 30000);
    assert.equal(order.paymentStatus, "PENDING");
    await page.waitForURL("**/order-confirmation/" + order.orderCode);
    await page.getByText(order.orderCode, { exact: true }).first().waitFor();
    const replay = await a.request.post(web + "/api/orders", {
      data: posted, headers: { "Idempotency-Key": key },
    });
    assert.equal(replay.status(), 201);
    assert.equal(replay.headers()["x-idempotent-replay"], "true");
    assert.deepEqual(await replay.json(), order);
    const mismatch = await a.request.post(web + "/api/orders", {
      data: { ...posted, orderNotice: "Payload khác" }, headers: { "Idempotency-Key": key },
    });
    assert.equal(mismatch.status(), 422);
    const now = await getProduct();
    assert.equal(now.variants.find((entry) => entry.id === variant.id).stock, variant.stock - 1);

    await page.goto(web + "/orders");
    await page.reload();
    await page.getByText("#" + order.orderCode, { exact: true }).waitFor();
    assert.ok((await getOrders(a)).some((item) => item.id === order.id));
    const pageB = await b.newPage();
    await login(pageB, emailB, password);
    await pageB.goto(web + "/orders");
    await pageB.getByRole("heading", { name: "Bạn chưa có đơn hàng nào" }).waitFor();
    assert.ok((await getOrders(b)).every((item) => item.id !== order.id));
    assert.equal((await b.request.post(web + "/api/orders", {
      data: posted, headers: { "Idempotency-Key": key },
    })).status(), 422, "key cannot replay across actors");

    const money = new Intl.NumberFormat("de-DE").format(order.total) + " VND";
    const { url, message } = await mailForOrder(order.orderCode, money);
    assert.ok(message.To.some((recipient) => recipient.Address === emailA));
    assert.equal(url.origin, web);
    assert.equal(url.pathname, "/order-lookup");
    assert.deepEqual([...url.searchParams], [["code", order.orderCode]]);
    const clean = await guest.newPage();
    await clean.goto(url.href);
    const codeField = clean.getByPlaceholder("VD: MK-261114-1234");
    const contactField = clean.getByPlaceholder("Số điện thoại hoặc Email đặt hàng");
    assert.equal(await codeField.inputValue(), order.orderCode);
    assert.equal(await contactField.inputValue(), "");
    for (const [contact, status] of [["wrong@example.invalid", 404], [emailA, 200]]) {
      await contactField.fill(contact);
      const lookup = clean.waitForResponse((response) =>
        response.url() === api + "/api/orders/lookup" && response.request().method() === "POST",
      );
      await clean.getByRole("button", { name: "Tra cứu đơn hàng", exact: true }).click();
      assert.equal((await lookup).status(), status);
      if (status === 404) {
        await clean.getByText("Order not found", { exact: true }).waitFor();
      } else {
        await clean.getByText(order.orderCode, { exact: true }).first().waitFor();
      }
    }
    assert.equal((await guest.request.get(web + "/api/my-orders")).status(), 401);
    const guestOrder = await guest.request.post(web + "/api/orders", {
      data: {
        ...posted, email: "batch-guest-" + tag + "@example.invalid", userId: idB,
        items: posted.items.map((item) => ({ ...item, price: 1 })),
      },
      headers: { "X-Idempotency-Key": "batch-guest-" + tag },
    });
    assert.equal(guestOrder.status(), 201);
    const guestData = await guestOrder.json();
    assert.equal(guestData.subtotal, variant.price);
    assert.ok((await getOrders(b)).every((item) => item.id !== guestData.id));
    assert.equal((await getProduct()).variants.find((entry) => entry.id === variant.id).stock, variant.stock - 2);
    console.log("PASS COD through Next, replay 201/422, A/B history, guest COD at DB price, and Mailpit lookup 404/200");
    console.log(JSON.stringify({
      ownerId: idA, orderCode: order.orderCode, guestCode: guestData.orderCode,
      variantId: variant.id, stockBefore: variant.stock, subtotal: order.subtotal, total: order.total,
    }));
  } finally {
    await browser.close();
  }
}

verify().catch((error) => {
  console.error(error.message);
  process.exitCode = 1;
});
