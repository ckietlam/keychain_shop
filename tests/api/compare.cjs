// Compare seeded GET contracts without modifying either database.
const fs = require('node:fs');
const path = require('node:path');
const {cases, endpoint, queries} = require('./contracts.cjs');

function normalize(value) {
  if (Array.isArray(value)) return value.map(normalize);
  if (value && typeof value === 'object') return Object.fromEntries(Object.keys(value).sort()
    .filter(key => key !== 'requestId').map(key => [key, normalize(value[key])]));
  return value;
}

async function read(base, url, headers) {
  const response = await fetch(base + url, {headers, signal:AbortSignal.timeout(10000)});
  const raw = await response.text();
  let body;
  try { body = normalize(JSON.parse(raw)); } catch { body = raw; }
  return [response.status, body];
}

async function main() {
  const result = [];
  for (const [, method, route, , guest, user] of cases) {
    if (method !== 'GET' || route.startsWith('/api/auth/')) continue;
    const headers = {};
    if (guest.trim() === 'Kh\u00f4ng') {
      if (user.trim() === 'Kh\u00f4ng') headers['x-admin-key'] = process.env.ADMIN_API_KEY;
      else {
        headers['x-user-id'] = 'demo-user';
        headers['x-internal-secret'] = process.env.INTERNAL_API_SECRET;
      }
    }
    const url = endpoint(route) + (queries[route] || '');
    const [legacy, django] = await Promise.all([
      read(process.env.PARITY_EXPRESS_URL || 'http://127.0.0.1:3002', url, headers),
      read(process.env.PARITY_DJANGO_URL || 'http://127.0.0.1:3003', url, headers),
    ]);
    if (route === '/health') {
      delete legacy[1].timestamp;
      delete django[1].timestamp;
    }
    result.push({route, legacyStatus:legacy[0], djangoStatus:django[0],
      match:JSON.stringify(legacy) === JSON.stringify(django)});
  }
  fs.mkdirSync(path.join(__dirname, '.runner'), { recursive: true });
  fs.writeFileSync(path.join(__dirname, '.runner/parity-results.json'), JSON.stringify(result,null,2)+'\n');
  console.log(`${result.filter(row => row.match).length}/${result.length} GET contracts match`);
}
main().catch(error => { console.error(error.message); process.exitCode = 1; });
