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
last_payment = [0.0, 0]

HTML = """
<!DOCTYPE html><html><head><meta name="viewport" content="width=device-width, initial-scale=1">
<script src="https://unpkg.com/html5-qrcode"></script>
<style>
 body{font-family:Arial;background:#f2f2f2;margin:0}
 .header{background:#00a651;color:white;padding:20px;text-align:center;border-radius:0 0 20px 20px}
 .total-box{background:white;margin:-10px 15px 15px 15px;padding:20px;border-radius:15px;text-align:center;box-shadow:0 2px 10px #ccc}
 .total-box h2{margin:0;color:#00a651;font-size:38px}
 .card{background:white;margin:15px;padding:15px;border-radius:15px;box-shadow:0 2px 10px #ddd}
 .item{display:flex;justify-content:space-between;padding:10px 0;border-bottom:1px solid #eee;font-size:18px}
 input{width:95%;padding:15px;font-size:18px;border-radius:10px;border:2px solid #00a651;box-sizing:border-box}
 .btn-add{background:#00a651;color:white;border:none;padding:15px;font-size:18px;border-radius:10px;width:100%;margin-top:10px}
 .btn-remove{background:#ff9800;color:white;border:none;padding:15px;width:100%;font-size:18px;border-radius:10px;margin-top:10px}
 .btn-pay{background:#007bff;color:white;border:none;padding:18px;width:100%;font-size:20px;font-weight:bold;border-radius:10px;margin-top:10px}
 .btn-cam{background:#222;color:white;border:none;padding:15px;width:100%;font-size:18px;border-radius:10px;margin-top:10px}
</style></head><body>
 <div class="header"><h1>🛒 SMART TROLLEY</h1><p>Shop Smart, Pay Fast</p><a href="/manager" style="color:white;">📊 Manager Dashboard →</a></div>
 <div class="total-box"><p>TOTAL TO PAY</p><h2>R{{ total }}</h2><p>{{ count }} items in trolley</p></div>
 <div class="card"><h3>🧾 Your Items</h3>
 {% if trolley %}{% for name, price in trolley %}<div class="item"><span>{{ name }}</span><b>R{{ price }}</b></div>{% endfor %}
 {% else %}<p style="text-align:center;color:#999;">Your trolley is empty<br>Scan an item to start!</p>{% endif %}</div>
 <div class="card"><h3>📷 Scan Item</h3>
 <button class="btn-cam" onclick="startCam()">📷 OPEN CAMERA TO SCAN BARCODE</button><div id="reader" style="width:100%;margin-top:10px;"></div>
 <p style="text-align:center;color:#666;">or type manually below</p>
 <form method="POST" action="/add"><input id="codeInput" name="code" placeholder="Type barcode e.g. 123" required><button class="btn-add">ADD +</button></form>
 <form method="POST" action="/remove"><button class="btn-remove">↩ REMOVE LAST ITEM</button></form>
 <form action="/pay"><button class="btn-pay">💳 PAY NOW →</button></form></div>
<script>
function startCam(){ let s=new Html5QrcodeScanner("reader",{fps:10,qrbox:250}); s.render((code)=>{ document.getElementById("codeInput").value=code; s.clear(); alert("Scanned: "+code+" - Tap ADD +"); }); }
</script></body></html>
"""
PAY_HTML = """
<!DOCTYPE html><html><head><meta name="viewport" content="width=device-width, initial-scale=1"><style>body{font-family:Arial;background:#f2f2f2;margin:0}.card{background:white;margin:20px;padding:25px;border-radius:15px;text-align:center}.big{font-size:42px;color:#00a651;margin:0}.btn{border:none;padding:18px;width:100%;font-size:19px;border-radius:10px;margin-top:12px;color:white}.green{background:#00a651}.blue{background:#007bff}.grey{background:#888}</style></head><body>
<div class="card"><h1>💳 CHECKOUT</h1><p>You are paying for {{ count }} items</p><h1 class="big">R{{ total }}</h1><p>Choose payment method:</p>
<form method="POST" action="/confirm"><input type="hidden" name="method" value="Cash"><button class="btn green">💵 PAY WITH CASH</button></form>
<form method="POST" action="/confirm"><input type="hidden" name="method" value="Card"><button class="btn blue">💳 PAY WITH CARD</button></form>
<a href="/"><button class="btn grey">← BACK TO TROLLEY</button></a></div></body></html>
"""
SUCCESS = """
<!DOCTYPE html><html><head><meta name="viewport" content="width=device-width, initial-scale=1"><style>body{font-family:Arial;background:#e8f5e9;margin:0}.card{background:white;margin:20px;padding:30px;border-radius:15px;text-align:center}.big{font-size:42px;color:#00a651}</style></head><body>
<div class="card"><h1 style="font-size:60px;">✅</h1><h1>PAYMENT SUCCESSFUL!</h1><p>You paid with {{ method }}</p><h1 class="big">R{{ total }}</h1><p>{{ count }} items • Thank you for shopping!</p><p style="color:#666;">🧾 Receipt saved to Manager Dashboard</p><a href="/"><button style="background:#00a651;color:white;border:none;padding:18px;width:100%;font-size:19px;border-radius:10px;">🛒 START NEW SHOP →</button></a><br><br><a href="/manager" style="color:#007bff;">View Manager Dashboard →</a></div></body></html>
"""
MANAGER = """
<!DOCTYPE html><html><head><meta name="viewport" content="width=device-width, initial-scale=1"><style>body{font-family:Arial;background:#f2f2f2;margin:0}.header{background:#111;color:white;padding:20px;text-align:center}.card{background:white;margin:15px;padding:20px;border-radius:15px}.big{font-size:36px;color:#00a651;margin:0}.item{display:flex;justify-content:space-between;padding:8px 0;border-bottom:1px solid #eee}</style></head><body>
<div class="header"><h1>📊 MANAGER DASHBOARD</h1><a href="/" style="color:white;">← Back to Trolley</a></div>
<div class="card"><p>TOTAL SALES TODAY</p><h1 class="big">R{{ sales_total }}</h1><p>{{ sales_count }} transactions</p></div>
<div class="card"><h3>🧾 Sales History</h3>{% if history %}{% for s in history %}<div class="item"><span>{{ s[0] }} items • {{ s[2] }}</span><b>R{{ s[1] }}</b></div>{% endfor %}{% else %}<p>No sales yet</p>{% endif %}</div>
<div class="card"><h3>📦 Products</h3>{% for code, v in products.items() %}<div class="item"><span>{{ v[0] }} ({{ code }})</span><b>R{{ v[1] }}</b></div>{% endfor %}</div></body></html>
"""
@app.route("/")
def home():
    total = sum(p for n,p in trolley)
    return render_template_string(HTML, trolley=trolley, total=f"{total:.2f}", count=len(trolley))
@app.route("/manager")
def manager():
    return render_template_string(MANAGER, sales_total=f"{total_sales[0]:.2f}", sales_count=len(sales_history), history=sales_history, products=products)
@app.route("/add", methods=["POST"])
def add():
    code = request.form["code"].strip()
    if code in products: trolley.append(products[code])
    return redirect("/")
@app.route("/remove", methods=["POST","GET"])
def remove():
    if trolley: trolley.pop()
    return redirect("/")
@app.route("/pay")
def pay():
    total = sum(p for n,p in trolley)
    if total == 0: return redirect("/")
    return render_template_string(PAY_HTML, total=f"{total:.2f}", count=len(trolley))
@app.route("/confirm", methods=["POST"])
def confirm():
    method = request.form.get("method","Cash")
    total = sum(p for n,p in trolley)
    count = len(trolley)
    if trolley:
        total_sales[0] += total
        sales_history.append((count, f"{total:.2f}", method))
        trolley.clear()
        last_payment[0]=total; last_payment[1]=count
    return render_template_string(SUCCESS, total=f"{total:.2f}", count=count, method=method)
if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)
