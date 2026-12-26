// Run against a seeded local Django and Next.js instance.
const assert = require("node:assert/strict");
const { chromium } = require("playwright-core");

async function verify() {
  const browser = await chromium.launch({
    channel: "msedge",
    args: [
      "--use-fake-device-for-media-stream",
      "--use-fake-ui-for-media-stream",
    ],
  });
  try {
    const page = await browser.newPage({
      viewport: { width: 390, height: 844 },
    });
    await page.goto("http://localhost:3000/");
    await page
      .locator('a[href="/product/moc-khoa-3d-the-bai"]')
      .first()
      .click();
    await page.getByRole("heading", { name: "Móc khóa tên của bạn" }).waitFor();
    await page.getByRole("button", { name: /Ướm thử Camera/ }).click();
    const modal = page.getByRole("dialog", { name: /Virtual Try-On/ });
    await modal.waitFor();
    await page.evaluate(() => {
      const devices = navigator.mediaDevices;
      const real = devices.getUserMedia.bind(devices);
      devices.getUserMedia = async () => {
        devices.getUserMedia = real;
        throw new DOMException("Denied", "NotAllowedError");
      };
    });
    await modal.getByRole("button", { name: "Bật camera" }).click();
    await modal.getByText(/Không thể khởi động Camera/).waitFor();
    if (process.env.PREVIEW)
      await modal.screenshot({ path: "tests/api/.runner/mobile.png" });
    await modal.getByRole("button", { name: "Bật camera" }).click();
    await modal.getByRole("button", { name: "Tắt camera" }).waitFor();
    await modal.getByRole("button", { name: "Tắt camera" }).click();
    const background = modal.getByLabel("Tải ảnh nền");
    await background.setInputFiles({
      name: "invalid.txt",
      mimeType: "text/plain",
      buffer: Buffer.from("invalid"),
    });
    await modal
      .getByRole("alert")
      .filter({ hasText: "tối đa 10 MB" })
      .waitFor();
    await background.setInputFiles(
      "frontend/public/keychain-the-bai-front-back.jpg",
    );
    const save = modal.getByRole("button", { name: "Chụp ảnh ướm thử" });
    await modal
      .getByRole("status")
      .filter({ hasText: /Đưa bàn tay|Đã nhận diện/ })
      .waitFor();
    await modal
      .getByRole("button", { name: "Tự chỉnh tay", exact: true })
      .click();
    await modal.locator("input[type=range]").last().fill("35");
    await modal.locator("canvas").click();
    const [download] = await Promise.all([
      page.waitForEvent("download"),
      save.click(),
    ]);
    assert.equal(download.suggestedFilename(), "craft3d-uom-thu.png");
    await modal.getByRole("button", { name: "Tự động ướm vừa" }).click();
    await modal.getByRole("button", { name: "Tăng chiều cao" }).click();
    await modal.getByRole("button", { name: "Tỷ lệ 1:1" }).click();
    await modal.getByText("Bàn tay chuẩn: Dài 19 cm").waitFor();
    await modal.getByText("Ẩn kích thước").click();
    await modal.getByText("Hiện kích thước").click();
    for (const title of [
      "Chìa khóa",
      "Cặp quai",
      "Túi xách",
      "Cặp sách",
      "Bàn tay",
    ]) {
      await modal.getByTitle(title).click();
      await modal.getByText(title + " chuẩn:", { exact: false }).waitFor();
    }
    await page.setViewportSize({ width: 1280, height: 900 });
    await modal.getByRole("button", { name: /^10 cm/ }).click();
    if (process.env.PREVIEW)
      await modal.screenshot({ path: "tests/api/.runner/desktop.png" });
    await modal.getByRole("button", { name: "Chọn kích thước 10 cm" }).click();
    await modal.waitFor({ state: "hidden" });
    await page
      .getByText(/65[.,]000/)
      .first()
      .waitFor();
    await page.goto("http://localhost:3000/product/test-slug-does-not-exist");
    await page
      .getByRole("heading", { name: "Không tìm thấy sản phẩm" })
      .waitFor();
    console.log(
      "PASS legacy product link, mock camera, invalid/valid photo, export, variant selection and missing slug",
    );
  } finally {
    await browser.close();
  }
}

verify().catch((error) => {
  console.error(error.message);
  process.exitCode = 1;
});
