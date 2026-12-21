const {chromium} = require('playwright-core');
async function main() {
  const browser = await chromium.launch({channel:'msedge',headless:true});
  try {
    const page = await browser.newPage();
    for (const route of ['/', '/shop', '/register', '/login', '/admin/orders']) {
      const response = await page.goto('http://localhost:3000'+route,{waitUntil:'domcontentloaded'});
      const visibleText = await page.locator('body').innerText();
      console.log(JSON.stringify({route,status:response.status(),path:new URL(page.url()).pathname,
        hasSeedProduct:visibleText.includes('Móc khóa khắc tên')}));
      if (response.status() >= 500) process.exitCode=1;
    }
    const email = 'browser-'+Date.now()+'@example.invalid';
    const password = 'CraftDemo!2026';
    const created = await page.request.post('http://localhost:3000/api/register', {
      data:{lastname:'Nguyen',name:'Minh An',email,phone:'0901123456',address:'123 Nguyen Trai, Ha Noi',password,confirmPassword:password},
    });
    console.log('Next.js register', created.status());
    if (!created.ok()) throw Error('Registration failed');
    const {csrfToken} = await page.request.get('http://localhost:3000/api/auth/csrf').then(response=>response.json());
    const signedIn = await page.request.post('http://localhost:3000/api/auth/callback/credentials', {
      form:{csrfToken,email,password,callbackUrl:'http://localhost:3000',json:'true'},
    });
    const session = await page.request.get('http://localhost:3000/api/auth/session').then(response => response.json());
    if (!signedIn.ok() || session.user?.email !== email) throw Error('Credentials session failed');
    console.log('NextAuth Credentials session verified');
    const orders = await page.request.get('http://localhost:3000/api/my-orders');
    console.log('Next.js my-orders proxy',orders.status());
    if (!orders.ok()) process.exitCode=1;
  } finally { await browser.close(); }
}
main().catch(error => { console.error(error.message); process.exitCode=1; });
