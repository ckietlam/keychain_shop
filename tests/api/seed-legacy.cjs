// Synthetic data for the isolated, disposable Express test database only.
process.env.DATABASE_URL = 'mysql://demo:demo@127.0.0.1:33307/craft3d_legacy';
const path = require('node:path');
const legacyRoot = process.env.PARITY_EXPRESS_DIR;
if (!legacyRoot || !path.isAbsolute(legacyRoot)) {
  throw new Error('Set PARITY_EXPRESS_DIR to an absolute path to a separate Express checkout.');
}
const { PrismaClient } = require(path.join(legacyRoot, 'node_modules/@prisma/client'));
const db = new PrismaClient();
const stamp = new Date('2026-01-20T00:00:00Z');
const times = {createdAt:stamp,updatedAt:stamp};
async function seed(tx) {
  async function add(table, id, data, key='id') {
    await tx[table].upsert({where:{[key]:id},create:{[key]:id,...data},update:{}});
  }
  const userId='demo-user', productId='demo-product', variantId='demo-variant', orderId='demo-order', orderCode='MK-260120-ABCD';
  const email='an@example.invalid';
  await add('user',userId,{name:'An',lastname:'Nguyễn',email,role:'user',phone:'0900000000'});
  await add('category','demo-category',{name:'Móc khóa'});
  await add('merchant','demo-merchant',{name:'Xưởng Mây',...times});
  await add('product',productId,{title:'Móc khóa khắc tên',slug:'moc-khoa-khac-ten',categoryId:'demo-category',merchantId:'demo-merchant',mainImage:'/demo.png',description:'Móc khóa cá nhân hóa',manufacturer:'Xưởng Mây',price:35000,inStock:1,allowCustomImage:true,...times});
  await add('productVariant',variantId,{productId,variantKey:'size:6cm',sizeLabel:'6cm',price:35000,stock:50,sku:'MK-DEMO-6',costPrice:15000,...times});
  await add('image','demo-image',{productID:productId,variantId,image:'/demo.png'},'imageID');
  await add('customer_order',orderId,{userId,orderCode,name:'An',lastname:'Nguyễn',email,phone:'0900000000',total:65000,subtotal:35000,shippingFee:30000,status:'PENDING',paymentStatus:'PENDING',paymentMethod:'COD',dateTime:stamp,...times});
  await add('customer_order_product','demo-line',{customerOrderId:orderId,productId,variantId,quantity:1,productTitle:'Móc khóa khắc tên',unitPrice:35000});
  await add('orderStatusHistory','demo-history',{orderId,toStatus:'PENDING',createdAt:stamp});
  await add('payment','demo-payment',{orderId,provider:'COD',txnRef:'COD-'+orderCode,amount:65000,...times});
  await add('notification','demo-alert',{userId,title:'Đã nhận đơn',message:'Cảm ơn bạn',type:'ORDER_UPDATE',...times});
  await add('emailOutbox','demo-mail',{orderId,orderCode,eventType:'ORDER_CONFIRMATION',recipient:email,subject:'Nhận đơn',htmlContent:'<p>Cảm ơn bạn</p>',status:'SENT',idempotencyKey:'demo-mail',...times});
  await add('bulk_upload_batch','demo-batch',{fileName:'demo.csv',status:'COMPLETED',itemCount:1,createdAt:stamp});
  await add('bulk_upload_item','demo-item',{batchId:'demo-batch',title:'Móc khóa',slug:'moc-khoa',price:35000,categoryId:'demo-category',inStock:1});
  await add('idempotencyRecord','demo-request',{key:'demo-old',payloadHash:'0'.repeat(64),status:'COMPLETED',expiresAt:stamp,...times});
  await add('wishlist','demo-list',{productId,userId});
  await add('event','demo-event',{sessionId:'demo',type:'view_product',createdAt:stamp});
  await add('migrationAuditLog','demo-audit',{phase:'demo',tableName:'Product',recordId:productId,action:'CREATE',createdAt:stamp});
}
db.$transaction(seed,{timeout:30000}).then(()=>console.log('Seeded 18 synthetic records')).catch(e=>{console.error(e.message);process.exitCode=1}).finally(()=>db.$disconnect());
