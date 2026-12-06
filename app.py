from flask import Flask, render_template_string, request, redirect
import os

app = Flask(__name__)

products = {
    "123": ("Milk 1L", 32.50),
    "456": ("Bread", 25.00),
    "789": ("Coke 2L", 29.99),
    "111": ("Chips", 22.50),
    "222": ("Eggs 6 pack", 34.99),
}

trolley = []
sales_history = []
total_sales = [0.0]

HTML = """
<!DOCTYPE html>
<html><head><meta name="viewport" content="width=device-width, initial-scale=1">
<script src="https://unpkg.com/html5-qrcode"></script>
<style>
  body { font-family: Arial; background: #f2f2f2; margin: 0; }
  .header { background: #00a651; color: white; padding: 20px; text-align: center; border-radius: 0 0 20px 20px; }
  .total-box { background: white; margin: -10px 15px 15px 15px; padding: 20px; border-radius: 15px; text-align: center; box-shadow: 0 2px 10px #ccc; }
  .total-box h2 { margin: 0; color: #00a651; font-size: 38px; }
  .card { background: white; margin: 15px; padding: 15px; border-radius: 15px; box-shadow: 0 2px 10px #ddd; }
  .item { display: flex; justify-content: space-between; padding: 10px 0; border-bottom: 1px solid #eee; font-size: 18px; }
  input { width: 95%; padding: 15px; font-size: 18px; border-radius: 10px; border: 2px solid #00a651; box-sizing: border-box; }
  .btn-add { background: #00a651; color: white; border: none; padding: 15px 20px; font-size: 18px; border-radius: 10px; width: 100%; margin-top: 10px; }
  .btn-remove { background: #ff9800; color: white; border: none; padding: 15px; width: 100%; font-size: 18px; border-radius: 10px; margin-top: 10px; }
  .btn-pay { background: #007bff; color: white; border: none; padding: 18px; width: 100%; font-size: 20px; font-weight: bold; border-radius: 10px; margin-top: 10px; }
  .btn-cam { background: #222; color: white; border: none; padding: 15px; width: 100%; font-size: 18px; border-radius: 10px; margin-top: 10px; }
  .top-link { color: white; font-size: 14px; }
</style></head><body>
  <div class="header"><h1>🛒 SMART TROLLEY</h1><p>Shop Smart, Pay Fast</p><a class="top-link" href="/manager">📊 Manager Dashboard →</a></div>
  <div class="total-box"><p>TOTAL TO PAY</p><h2>R{{ total }}</h2><p>{{ count }} items in trolley</p></div>
  <div class="card"><h3>🧾 Your Items</h3>
    {% if trolley %}{% for name, price in trolley %}<div class="item"><span>{{ name }}</span><b>R{{ price }}</b></div>{% endfor %}
    {% else %}<p style="text-align:center;color:#999;">Your trolley is empty<br>Scan an item to start!</p>{% endif %}</div>
  <div class="card"><h3>📷 Scan Item</h3>
    <button class="btn-cam" onclick="startCam()">📷 OPEN CAMERA TO SCAN BARCODE</button>
    <div id="reader" style="width:100%; margin-top:10px;"></div>
    <p style="text-align:center;color:#666;">or type manually below</p>
    <form method="POST" action="/add"><input id="codeInput" name="code" placeholder="Type barcode e.g. 123" required><button class="btn-add">ADD +</button></form>
    <form method="POST" action="/remove"><button class="btn-remove">↩ REMOVE LAST ITEM</button></form>
    <form method="POST" action="/clear"><button class="btn-pay">✅ CLEAR / PAY</button></form>
  </div>
<script>
function startCam(){
  let scanner = new Html5QrcodeScanner("reader", { fps: 10, qrbox: 250 });
  scanner.render((code) => {
    document.getElementById("codeInput").value = code;
    scanner.clear();
    alert("Scanned: " + code + " - Tap ADD +");
  });
}
</script></body></html>
"""

MANAGER = """
<!DOCTYPE html><html><head><meta name="viewport" content="width=device-width, initial-scale=1">
<style>body{font-family:Arial;background:#f2f2f2;margin:0}.header{background:#111;color:white;padding:20px;text-align:center}.card{background:white;margin:15px;padding:20px;border-radius:15px}.big{font-size:36px;color:#00a651;margin:0}.item{display:flex;justify-content:space-between;padding:8px 0;border-bottom:1px solid #eee}</style></head><body>
<div class="header"><h1>📊 MANAGER DASHBOARD</h1><a href="/" style="color:white;">← Back to Trolley</a></div>
<div class="card"><p>TOTAL SALES TODAY</p><h1 class="big">R{{ sales_total }}</h1><p>{{ sales_count }} transactions</p></div>
<div class="card"><h3>🧾 Sales History</h3>{% if history %}{% for s in history %}<div class="item"><span>{{ s[0] }} items</span><b>R{{ s[1] }}</b></div>{% endfor %}{% else %}<p>No sales yet</p>{% endif %}</div>
<div class="card"><h3>📦 Products in Store</h3>{% for code, v in products.items() %}<div class="item"><span>{{ v[0] }} ({{ code }})</span><b>R{{ v[1] }}</b></div>{% endfor %}</div>
</body></html>
"""

@app.route("/")
def home():
    total = sum(p for n, p in trolley)
    return render_template_string(HTML, trolley=trolley, total=f"{total:.2f}", count=len(trolley))

@app.route("/manager")
def manager():
    return render_template_string(MANAGER, sales_total=f"{total_sales[0]:.2f}", sales_count=len(sales_history), history=sales_history, products=products)

@app.route("/add", methods=["POST"])
def add():
    code = request.form["code"].strip()
    if code in products:
        trolley.append(products[code])
    return redirect("/")

@app.route("/remove", methods=["POST", "GET"])
def remove():
    if trolley: trolley.pop()
    return redirect("/")

@app.route("/clear", methods=["POST", "GET"])
def clear():
    if trolley:
        total = sum(p for n, p in trolley)
        total_sales[0] += total
        sales_history.append((len(trolley), f"{total:.2f}"))
        trolley.clear()
    return redirect("/")

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)
