// Coverage probes are read-only or use incomplete input to avoid fixture mutations.
const fs = require('node:fs');
const path = require('node:path');
const {cases, endpoint, queries} = require('./contracts.cjs');
const folders = {Guest: [], User: [], Admin: []};
for (const [, method, route, , guest, user, admin] of cases) {
  const role = route.includes('/ipn') ? 'Guest' : guest.trim() === 'Kh\u00f4ng'
    ? (user.trim() === 'Kh\u00f4ng' ? 'Admin' : 'User') : 'Guest';
  const url = endpoint(route) + (queries[route] || '');
  const header = [{key:'Content-Type', value:'application/json'}];
  if (role === 'Admin') header.push({key:'x-admin-key',value:'{{adminKey}}'});
  if (role === 'User') header.push(
    {key:'x-internal-secret',value:'{{internalSecret}}'},
    {key:'x-user-id',value:'demo-user'},
  );
  const successRead = method === 'GET'
    && !route.includes('customer-images') && !route.includes('/auth/me')
    && !route.includes('/order-product/:id');
  // Deletes may be valid without a body. Use a missing identifier or required empty body.
  const safeUrl = method !== 'GET' ? url.replace(/\/(demo-[^/?]+)/g, '/missing-fixture') : url;
  folders[role].push({
    name: method + ' ' + route,
    request: {method, header, url:'{{baseUrl}}'+safeUrl,
      ...(method === 'GET' ? {} : {body:{mode:'raw',raw:'{}'}})},
    event:[{listen:'test',script:{exec:[
      'pm.test("JSON response", () => pm.response.to.be.json);',
      `pm.test("Expected status", () => pm.expect(pm.response.code).to.be.oneOf(${JSON.stringify(successRead ? [200] : method === 'GET' ? [200,400,401,403,404] : [400,401,403,404])}));`,
    ]}}],
  });
}
const collection = {info:{name:'Craft3D API contract probes',schema:'https://schema.getpostman.com/json/collection/v2.1.0/collection.json'},item:Object.entries(folders).map(([name,item])=>({name,item}))};
fs.writeFileSync(path.join(__dirname,'craft3d.postman_collection.json'),JSON.stringify(collection,null,2)+'\n');
fs.writeFileSync(path.join(__dirname,'local.postman_environment.json'),JSON.stringify({name:'Craft3D local',values:[{key:'baseUrl',value:'http://localhost:3001',enabled:true},{key:'adminKey',value:'',enabled:true},{key:'internalSecret',value:'',enabled:true}]},null,2)+'\n');
console.log(cases.length+' endpoints');
