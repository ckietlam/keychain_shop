// Run from test02_lab.py. Only synthetic credentials, loopback servers and local email.
const assert = require("node:assert/strict");
const { execFileSync } = require("node:child_process");
const { chromium } = require("playwright-core");
const { NEXTAUTH_URL: web, INTERNAL_API_BASE_URL: api, TEST02_PASSWORD: password } = process.env;
const buyer = "buyer@example.invalid";

async function login(page, email, role) {
  if (page.url() !== web + "/login") await page.goto(web + "/login");
  await page.waitForFunction(()=>document.querySelector("#email")?.closest("form")?.length > 0);
  await page.locator("#email").fill(email);
  await page.locator("#password").fill(password);
  await page.getByRole("button", { name: "Đăng nhập", exact: true }).click();
  await page.waitForURL(web + "/", {waitUntil:"domcontentloaded"});
  const session = await (await page.request.get(web + "/api/auth/session")).json();
  assert.equal(session.user.role, role);
  console.log("PASS: login", role);
}

async function checkout(page, qr) {
  await page.goto(web + "/product/moc-khoa-ten-cua-ban");
  await page.getByRole("button", {name: /^6 cm/}).first().click();
  await page.getByRole("button", {name: "Thêm vào giỏ hàng"}).first().click();
  await page.goto(web + "/cart");
  await page.getByRole("button", {name: "Tiến hành đặt hàng"}).click();
  await page.waitForURL(web + "/checkout");
  await page.getByText(/kiểm tra mục Thư rác/).waitFor();
  await page.getByPlaceholder(/VD: Số 123/).fill("123 Nguyen Trai");
  if (qr) await page.locator('button[aria-pressed]').filter({hasText:/VietQR/}).click();
  const posted = page.waitForResponse(r => r.url() === web + "/api/orders" && r.request().method() === "POST");
  const gateway = qr && page.waitForRequest("https://pay-sandbox.sepay.vn/v1/checkout/init");
  await page.locator("main form button[type=submit]").click();
  const response = await posted;
  assert.equal(response.status(), 201);
  const order = await response.json();
  assert.equal(order.total, 75000);
  assert.equal(order.paymentStatus, "PENDING");
  if (qr) {
    const form = new URLSearchParams((await gateway).postData());
    assert.equal(form.get("order_invoice_number"), order.orderCode);
    assert.equal(form.get("order_amount"), String(order.total));
    assert.ok(form.get("signature"));
    execFileSync(process.env.TEST02_PYTHON, ["-m","django","processoutbox","--once"], {cwd:"backend"});
    const notify = () => page.request.post(api + "/api/payments/sepay/ipn", {
      headers: {"X-Secret-Key": process.env.SEPAY_IPN_SECRET},
      data: {notification_type:"ORDER_PAID", order:{order_invoice_number:order.orderCode,
        order_status:"CAPTURED", order_amount:order.total}, transaction:{id:"test02", transaction_amount:order.total}},
    });
    assert.equal((await notify()).status(), 200);
    assert.equal((await notify()).status(), 200);
    const target = new URL(form.get("success_url"));
    assert.equal(target.origin, web);
    await page.goto(target.href);
    await page.getByRole("heading", {name:"Thanh toán thành công!"}).waitFor();
  } else {
    await page.waitForURL(web + "/order-confirmation/" + order.orderCode);
  }
  await page.getByText("Chưa thấy email cập nhật đơn hàng?").waitFor();
  console.log("PASS:", qr ? "SePay form and simulated IPN replay" : "COD", order.total);
  return order;
}

async function run() {
  assert.equal(process.env.DJANGO_SETTINGS_MODULE, "lab_settings");
  assert.ok(password && process.env.SEPAY_MERCHANT_ID === "TEST02");
  for (const url of [web, api]) assert.match(url, /^http:\/\/127\.0\.0\.1:\d+$/);
  const browser = await chromium.launch({channel:"msedge"});
  async function tab() {
    const page = await browser.newPage({serviceWorkers:"block"});
    page.setDefaultTimeout(60000);
    await page.route("**/*", route => {
      const url = new URL(route.request().url());
      if ([web,api].includes(url.origin)) return route.continue();
      if (url.hostname === "pay-sandbox.sepay.vn") return route.fulfill({status:200, body:"Test gateway"});
      return route.abort();
    });
    page.on("pageerror", err => console.error("Browser error:", err.name,err.message.slice(0,130)));
    page.on("response", r => {
      if (r.url().includes("/api/auth/callback/")) console.log("Login response",r.status());
      if (r.status() >= 500) console.error("HTTP", r.status(),new URL(r.url()).pathname);
    });
    return page;
  }
  try {
    const page = await tab();
    const providers = await page.request.get(web + "/api/auth/providers");
    if (!providers.ok()) {
      console.error((await providers.text()).match(/"message":"([^"]{1,220})/)?.[1]);
      throw Error("NextAuth providers unavailable");
    }
    await page.goto(web + "/checkout");
    await page.waitForURL(url => url.pathname === "/login");
    await page.goto(web + "/register");
    const fields = page.locator("form:has(#lastname) input");
    const data = ["Nguyen", "Minh An", buyer, "0912345678", "123 Nguyen Trai", password, password];
    for (const [i,value] of data.entries()) await fields.nth(i).fill(value);
    const registration = page.waitForResponse(web + "/api/register");
    await page.locator("form:has(#lastname) button[type=submit]").click();
    assert.equal((await registration).status(), 200);
    await page.waitForURL(web + "/login");
    console.log("PASS: guest checkout guard and registration");
    await login(page, buyer, "user");
    assert.equal((await page.request.get(web + "/api/admin/users")).status(),403);
    const cod = await checkout(page, false);
    const qr = await checkout(page, true);
    await page.goto(web + "/orders");
    for (const order of [cod,qr]) await page.getByText("#" + order.orderCode,{exact:true}).waitFor();
    await page.getByText("Chưa thấy email cập nhật đơn hàng?").waitFor();
    const admin = await tab();
    await login(admin,"admin@example.invalid","admin");
    for (const [path, text] of [["/admin/users",buyer],["/admin/orders",cod.orderCode]]) {
      await admin.goto(web + path);
      await admin.getByText(text,{exact:false}).first().waitFor();
    }
    await admin.goto(web + "/admin/orders/" + cod.id);
    await admin.getByRole("button",{name:"Xác nhận đơn hàng",exact:true}).click();
    await admin.getByRole("button",{name:/Bắt đầu in 3D/}).waitFor();
    const orders = (await (await page.request.get(web + "/api/my-orders")).json()).orders;
    assert.equal(orders.find(o=>o.id===cod.id).status,"CONFIRMED");
    assert.equal(orders.find(o=>o.id===qr.id).paymentStatus,"PAID");
    console.log("PASS: user history, admin users, orders, status change");
  } finally {
    await browser.close();
  }
}
run().catch(e=>{ console.error(e.stack); process.exitCode=1; });
