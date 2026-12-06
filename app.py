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

HTML = """
<!DOCTYPE html>
<html>
<head>
<meta name="viewport" content="width=device-width, initial-scale=1">
<style>
  body { font-family: Arial; background: #f2f2f2; margin: 0; padding: 0; }
  .header { background: #00a651; color: white; padding: 20px; text-align: center; border-radius: 0 0 20px 20px; }
  .header h1 { margin: 0; font-size: 28px; }
  .total-box { background: white; margin: -10px 15px 15px 15px; padding: 20px; border-radius: 15px; text-align: center; box-shadow: 0 2px 10px #ccc; }
  .total-box h2 { margin: 0; color: #00a651; font-size: 38px; }
  .total-box p { margin: 5px 0 0 0; color: #666; }
  .card { background: white; margin: 15px; padding: 15px; border-radius: 15px; box-shadow: 0 2px 10px #ddd; }
  .item { display: flex; justify-content: space-between; padding: 10px 0; border-bottom: 1px solid #eee; font-size: 18px; }
  input { width: 70%; padding: 15px; font-size: 18px; border-radius: 10px; border: 2px solid #00a651; }
  .btn-add { background: #00a651; color: white; border: none; padding: 15px 20px; font-size: 18px; border-radius: 10px; }
  .btn-remove { background: #ff9800; color: white; border: none; padding: 15px; width: 100%; font-size: 18px; border-radius: 10px; margin-top: 10px; }
  .btn-pay { background: #007bff; color: white; border: none; padding: 18px; width: 100%; font-size: 20px; font-weight: bold; border-radius: 10px; margin-top: 10px; }
  .empty { text-align: center; color: #999; padding: 20px; }
</style>
</head>
<body>
  <div class="header"><h1>🛒 SMART TROLLEY</h1><p>Shop Smart, Pay Fast</p></div>
  <div class="total-box"><p>TOTAL TO PAY</p><h2>R{{ total }}</h2><p>{{ count }} items in trolley</p></div>
  <div class="card">
    <h3>🧾 Your Items</h3>
    {% if trolley %}
      {% for name, price in trolley %}
        <div class="item"><span>{{ name }}</span><b>R{{ price }}</b></div>
      {% endfor %}
    {% else %}
      <div class="empty">Your trolley is empty<br>Scan an item to start!</div>
    {% endif %}
  </div>
  <div class="card">
    <h3>📷 Scan Item</h3>
    <form method="POST" action="/add">
      <input name="code" placeholder="Type barcode e.g. 123" required>
      <button class="btn-add">ADD +</button>
    </form>
    <form method="POST" action="/remove">
      <button class="btn-remove">↩ REMOVE LAST ITEM</button>
    </form>
    <form method="POST" action="/clear">
      <button class="btn-pay">✅ CLEAR / PAY</button>
    </form>
  </div>
  <p style="text-align:center; color:#999;">{{ message }}</p>
</body>
</html>
"""

@app.route("/")
def home():
    total = sum(p for n, p in trolley)
    return render_template_string(HTML, trolley=trolley, total=f"{total:.2f}", count=len(trolley), message="")

@app.route("/add", methods=["POST"])
def add():
    code = request.form["code"]
    if code in products:
        trolley.append(products[code])
    return redirect("/")

@app.route("/remove", methods=["POST", "GET"])
def remove():
    if trolley:
        trolley.pop()
    return redirect("/")

@app.route("/clear", methods=["POST", "GET"])
def clear():
    trolley.clear()
    return redirect("/")

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)
