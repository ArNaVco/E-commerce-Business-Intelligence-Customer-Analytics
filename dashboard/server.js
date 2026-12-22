// No dependencies. Run: node dashboard/server.js
const http = require('http'), fs = require('fs'), path = require('path');
const root = path.join(__dirname, '..');
const read = f => fs.readFileSync(path.join(root, f), 'utf8');
const [head, ...lines] = read('data/transactions.csv').trim().split(/\r?\n/);
const keys = head.split(',');
const rows = lines.map(l => Object.fromEntries(l.split(',').map((v, i) => [keys[i], v])));
const summary = JSON.parse(read('output/summary.json'));

function query(q) {
  const data = rows.filter(r =>
    (!q.get('country') || r.country === q.get('country')) &&
    (!q.get('category') || r.category === q.get('category')) &&
    (!q.get('from') || r.order_date >= q.get('from')) &&
    (!q.get('to') || r.order_date <= q.get('to')));
  const month = {}, product = {}, orders = new Set(), customers = new Set();
  let revenue = 0, profit = 0;
  for (const r of data) {
    const v = r.quantity * r.unit_price, m = r.order_date.slice(0, 7);
    revenue += v; profit += v - r.quantity * r.unit_cost;
    month[m] = (month[m] || 0) + v;
    product[r.product] = (product[r.product] || 0) + v;
    orders.add(r.order_id); customers.add(r.customer_id);
  }
  return { kpis: { revenue, profit, orders: orders.size, customers: customers.size },
    months: Object.entries(month).sort(),
    products: Object.entries(product).sort((a, b) => b[1] - a[1]).slice(0, 8) };
}

http.createServer((req, res) => {
  const url = new URL(req.url, 'http://localhost');
  const send = (type, body) => { res.writeHead(200, { 'Content-Type': type }); res.end(body); };
  if (url.pathname === '/api/data') return send('application/json', JSON.stringify(query(url.searchParams)));
  if (url.pathname === '/api/summary') return send('application/json', JSON.stringify(summary));
  send('text/html; charset=utf-8', read('dashboard/index.html'));
}).listen(3000, () => console.log('http://localhost:3000'));
