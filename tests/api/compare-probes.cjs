// Compare the same seeded read and invalid-write probes on both local servers.
const fs = require('node:fs');
const path = require('node:path');
const collection = require('./craft3d.postman_collection.json');

function differences(left, right, prefix = '$', changes = []) {
  if (Object.is(left, right)) return changes;
  if (changes.length >= 30) return changes;
  if (left && right && typeof left === 'object' && typeof right === 'object') {
    for (const key of new Set([...Object.keys(left), ...Object.keys(right)])) {
      if (key !== 'requestId' && key !== 'timestamp') {
        differences(left[key], right[key], prefix + '.' + key, changes);
      }
    }
  } else changes.push(prefix);
  return changes;
}
async function probe(base, request, headers) {
  const url = request.url.replace('{{baseUrl}}', base);
  const response = await fetch(url, {
    method: request.method, headers, body: request.body?.raw,
    signal: AbortSignal.timeout(10000),
  });
  const raw = await response.text();
  let data;
  try { data = JSON.parse(raw); } catch { data = raw; }
  return {status: response.status, data};
}
async function main() {
  const result = [];
  for (const {name: role, item} of collection.item) {
    for (const {name, request} of item) {
      if (name.includes('/api/auth/')) continue;
      const headers = Object.fromEntries(request.header.map(({key,value}) => [
        key, value.replace('{{adminKey}}', process.env.ADMIN_API_KEY || '')
          .replace('{{internalSecret}}', process.env.INTERNAL_API_SECRET || ''),
      ]));
      const [express, django] = await Promise.all([
        probe(process.env.PARITY_EXPRESS_URL || 'http://127.0.0.1:3002', request, headers),
        probe('http://127.0.0.1:3003', request, headers),
      ]);
      const changedFields = differences(express.data,django.data);
      result.push({endpoint:name, role, expressStatus:express.status, djangoStatus:django.status,
        match:express.status===django.status && !changedFields.length, changedFields});
    }
  }
  fs.mkdirSync(path.join(__dirname, '.runner'), { recursive: true });
  fs.writeFileSync(path.join(__dirname,'.runner/parity-probes.json'), JSON.stringify(result,null,2)+'\n');
  console.log(`${result.filter(row => row.match).length}/${result.length} legacy probes match`);
}
main().catch(error => {console.error(error.message);process.exitCode=1;});
