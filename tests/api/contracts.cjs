// Derive coverage from the approved endpoint matrix.
const fs = require('node:fs');
const path = require('node:path');
const matrix = fs.readFileSync(path.join(__dirname, '../../docs/migration/01-plan.md'), 'utf8');
const cases = [...matrix.matchAll(/^\|(GET|POST|PUT|PATCH|DELETE) (\/[^|]+)\|([^|]+)\|([^|]+)\|([^|]+)\|([^|]+)\|/gm)];
function endpoint(route) {
  const id = route.includes('notifications') ? 'demo-alert'
    : route.includes('orders') ? 'demo-order'
    : route.includes('order-product') ? 'demo-line'
    : route.includes('users') ? 'demo-user'
    : route.includes('categories') ? 'demo-category'
    : route.includes('merchants') ? 'demo-merchant'
    : route.includes('variants') ? 'demo-variant' : 'demo-product';
  return route.replace(/:(\w+)/g, (_, key) => ({
    id, email: 'an@example.invalid', productId: 'demo-product', slug: 'moc-khoa-khac-ten',
    orderCode: 'MK-260120-ABCD', userId: 'demo-user', batchId: 'demo-batch',
  })[key] ?? 'demo');
}
const queries = {
  '/api/search': '?query=M%C3%B3c&format=paginated',
  '/api/orders/:id': '?phone=0900000000',
  '/api/payments/sepay/status/:orderCode': '?phone=0900000000',
};
module.exports = { cases, endpoint, queries };
