// Export the verified route inventory. Use the Postman examples for request probes.
const fs = require('node:fs');
const path = require('node:path');
const {cases} = require('./contracts.cjs');
const document = {
  openapi:'3.1.0',
  info:{title:'Craft3D API',version:'1.0.0',description:'Danh mục tuyến HTTP và quyền đã rà soát. Chi tiết payload xem tài liệu backend và mã nguồn.'},
  servers:[{url:'http://localhost:3001'}], paths:{},
};
const canonical = route => route.replace(/:(\w+)/g, '{$1}');
for (const [,method,route,,guest,user,admin] of cases) {
  const alias = Object.keys(document.paths).find(key => key.replace(/\{\w+\}/g,'{}') === canonical(route).replace(/\{\w+\}/g,'{}'));
  const url = alias || canonical(route);
  const parameters = [...url.matchAll(/\{(\w+)\}/g)]
    .map(([,name])=>({in:'path',name,required:true,schema:{type:'string'}}));
  const responses = Object.fromEntries([
    ['200','Thành công'],['400','Đầu vào không hợp lệ'],['401','Thiếu hoặc sai xác thực'],
    ['403','Không có quyền'],['404','Không tìm thấy'],['429','Quá hạn mức'],
  ].map(([code,description])=>[code,{description}]));
  if (method === 'POST') responses['201']={description:'Tạo bản ghi'};
  if (method === 'DELETE') responses['204']={description:'Xóa thành công'};
  (document.paths[url] ||= {})[method.toLowerCase()] = {
    summary:method+' '+route, parameters, responses,
    'x-roles':{guest,user,admin},
  };
}
const count = Object.values(document.paths).reduce((sum,methods)=>sum+Object.keys(methods).length,0);
if (count !== cases.length || count !== 105) throw Error('Incomplete route inventory');
fs.writeFileSync(path.join(__dirname,'../../docs/openapi.yaml'), JSON.stringify(document,null,2)+'\n');
console.log(count+' OpenAPI operations');
