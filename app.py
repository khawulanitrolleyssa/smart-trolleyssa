from flask import Flask, render_template_string, request, redirect, session
import os
app = Flask(__name__)
app.secret_key = "smart-trolley-amazon-style"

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
users = {}  # phone -> {name, card_last4, card_name}

def current_user():
    phone = session.get("phone")
    return users.get(phone) if phone else None

LOGIN_HTML = """
<!DOCTYPE html><html><head><meta name="viewport" content="width=device-width, initial-scale=1">
<style>body{font-family:Arial;background:#131921;margin:0;color:white}.card{background:white;color:#111;margin:20px;padding:25px;border-radius:15px;text-align:center}.logo{font-size:40px}input{width:95%;padding:15px;font-size:18px;border-radius:10px;border:2px solid #ff9900;margin-top:10px;box-sizing:border-box}.btn{background:#ff9900;border:none;padding:18px;width:100%;font-size:19px;font-weight:bold;border-radius:10px;margin-top:12px}</style></head><body>
<div style="text-align:center;padding:20px;"><div class="logo">🛒</div><h1>SMART TROLLEY</h1><p>Just like Amazon Go - Scan & Walk Out</p></div>
<div class="card"><h2>👤 Welcome! Sign In</h2><p>Enter your details to start shopping</p>
<form method="POST" action="/login"><input name="name" placeholder="Your Name e.g. Thabo" required><input name="phone" placeholder="Phone e.g. 0731234567" required><button class="btn">START SHOPPING →</button></form>
<p style="color:#666;font-size:13px;">Demo: Your card is saved once, then you just Walk Out.</p></div></body></html>
"""
CARD_HTML = """
<!DOCTYPE html><html><head><meta name="viewport" content="width=device-width, initial-scale=1"><style>body{font-family:Arial;background:#f2f2f2;margin:0}.card{background:white;margin:20px;padding:25px;border-radius:15px;text-align:center}input{width:95%;padding:15px;font-size:18px;border-radius:10px;border:2px solid #131921;margin-top:10px;box-sizing:border-box}.btn{background:#131921;color:white;border:none;padding:18px;width:100%;font-size:19px;border-radius:10px;margin-top:12px}</style></head><body>
<div class="card"><h1>💳 Save Your Card Once</h1><p>Hi {{ name }}! Like Amazon, save your card now.<br>After this, you just Walk Out - no till queue.</p>
<form method="POST" action="/save_card"><input name="card_name" placeholder="Name on Card" required><input name="card_num" placeholder="Card Number e.g. 4242 4242 4242 4242" maxlength="19" required><input placeholder="Expiry MM/YY e.g. 12/28" required><input placeholder="CVV e.g. 123" maxlength="3" required><button class="btn">💾 SAVE CARD & START SHOPPING →</button></form>
<p style="color:#888;font-size:12px;">🔒 Demo Only - Use test card 4242... No real money taken.</p></div></body></html>
"""
HTML = """
<!DOCTYPE html><html><head><meta name="viewport" content="width=device-width, initial-scale=1">
<script src="https://unpkg.com/html5-qrcode"></script>
<style>body{font-family:Arial;background:#f2f2f2;margin:0}.header{background:#131921;color:white;padding:18px;text-align:center}.header span{color:#ff9900}.total-box{background:white;margin:-5px 15px 15px 15px;padding:20px;border-radius:15px;text-align:center;box-shadow:0 2px 10px #ccc}.total-box h2{margin:0;color:#00a651;font-size:38px}.card{background:white;margin:15px;padding:15px;border-radius:15px}.item{display:flex;justify-content:space-between;padding:10px 0;border-bottom:1px solid #eee}input{width:95%;padding:15px;font-size:18px;border-radius:10px;border:2px solid #ff9900;box-sizing:border-box}.btn-add{background:#ff9900;border:none;padding:15px;font-size:18px;border-radius:10px;width:100%;margin-top:10px;font-weight:bold}.btn-remove{background:#eee;border:none;padding:15px;width:100%;border-radius:10px;margin-top:10px}.btn-pay{background:#00a651;color:white;border:none;padding:18px;width:100%;font-size:20px;font-weight:bold;border-radius:10px;margin-top:10px}.btn-cam{background:#131921;color:white;border:none;padding:15px;width:100%;border-radius:10px;margin-top:10px}.saved{background:#e8f5e9;padding:12px;border-radius:10px;text-align:center}</style></head><body>
<div class="header"><h1>🛒 SMART <span>TROLLEY</span></h1><p>Hi {{ name }} 👋 • Card •••• {{ last4 }} • <a href="/logout" style="color:white;">Logout</a> • <a href="/manager" style="color:#ff9900;">Manager →</a></p></div>
<div class="total-box"><p>TOTAL TO PAY</p><h2>R{{ total }}</h2><p>{{ count }} items in trolley</p></div>
<div class="card"><div class="saved">💳 Saved Card •••• {{ last4 }} • Amazon-style Walk Out enabled ✅</div></div>
<div class="card"><h3>🧾 Your Items</h3>{% if trolley %}{% for name, price in trolley %}<div class="item"><span>{{ name }}</span><b>R{{ price }}</b></div>{% endfor %}{% else %}<p style="text-align:center;color:#999;">Trolley empty<br>Scan to start!</p>{% endif %}</div>
<div class="card"><h3>📷 Scan Item</h3><button class="btn-cam" onclick="startCam()">📷 OPEN CAMERA TO SCAN</button><div id="reader" style="width:100%;margin-top:10px;"></div><p style="text-align:center;color:#666;">or type manually</p><form method="POST" action="/add"><input id="codeInput" name="code" placeholder="Type barcode e.g. 123" required><button class="btn-add">ADD +</button></form><form method="POST" action="/remove"><button class="btn-remove">↩ REMOVE LAST ITEM</button></form><form action="/walkout"><button class="btn-pay">🚶 WALK OUT & PAY →</button></form><p style="text-align:center;color:#666;font-size:13px;">We will auto-charge your saved card •••• {{ last4 }}</p></div>
<script>function startCam(){let s=new Html5QrcodeScanner("reader",{fps:10,qrbox:250});s.render((c)=>{document.getElementById("codeInput").value=c;s.clear();alert("Scanned: "+c+" - Tap ADD +");});}</script></body></html>
"""
WALKOUT = """
<!DOCTYPE html><html><head><meta name="viewport" content="width=device-width, initial-scale=1"><style>body{font-family:Arial;background:#f2f2f2;margin:0}.card{background:white;margin:20px;padding:25px;border-radius:15px;text-align:center}.big{font-size:42px;color:#00a651}.btn{border:none;padding:18px;width:100%;font-size:19px;border-radius:10px;margin-top:12px;color:white}.green{background:#00a651}.grey{background:#888}</style></head><body>
<div class="card"><h1>🚶 WALK OUT & PAY</h1><p>Hi {{ name }}, you are paying for {{ count }} items</p><h1 class="big">R{{ total }}</h1><p>💳 Charging saved card:</p><p style="font-size:20px;"><b>•••• •••• •••• {{ last4 }}</b><br>{{ card_name }}</p><p style="color:#666;">Just like Amazon Go - No queue, no till, just walk out!</p>
<form method="POST" action="/confirm_walkout"><button class="btn green">✅ CONFIRM & WALK OUT</button></form><a href="/"><button class="btn grey">← BACK</button></a></div></body></html>
"""
SUCCESS = """
<!DOCTYPE html><html><head><meta name="viewport" content="width=device-width, initial-scale=1"><style>body{font-family:Arial;background:#e8f5e9;margin:0}.card{background:white;margin:20px;padding:30px;border-radius:15px;text-align:center}.big{font-size:40px;color:#00a651}</style></head><body>
<div class="card"><h1 style="font-size:60px;">✅</h1><h1>PAYMENT SUCCESSFUL!</h1><p>Thanks {{ name }}!</p><h1 class="big">R{{ total }}</h1><p>{{ count }} items • Charged to card •••• {{ last4 }}</p><p>🧾 Receipt sent to {{ phone }}</p><p style="color:#666;">You can walk out now. No till needed!</p><a href="/"><button style="background:#ff9900;border:none;padding:18px;width:100%;font-size:19px;border-radius:10px;font-weight:bold;">🛒 SHOP AGAIN →</button></a><br><br><a href="/manager" style="color:#007bff;">View Manager Dashboard →</a></div></body></html>
"""
MANAGER = """
<!DOCTYPE html><html><head><meta name="viewport" content="width=device-width, initial-scale=1"><style>body{font-family:Arial;background:#f2f2f2;margin:0}.header{background:#111;color:white;padding:20px;text-align:center}.card{background:white;margin:15px;padding:20px;border-radius:15px}.big{font-size:36px;color:#00a651;margin:0}.item{display:flex;justify-content:space-between;padding:8px 0;border-bottom:1px solid #eee}</style></head><body>
<div class="header"><h1>📊 MANAGER DASHBOARD</h1><a href="/" style="color:white;">← Back to Trolley</a></div>
<div class="card"><p>TOTAL SALES TODAY</p><h1 class="big">R{{ sales_total }}</h1><p>{{ sales_count }} transactions</p></div>
<div class="card"><h3>🧾 Sales History</h3>{% if history %}{% for s in history %}<div class="item"><span>{{ s[0] }} items • {{ s[2] }} • Card •••• {{ s[3] }}</span><b>R{{ s[1] }}</b></div>{% endfor %}{% else %}<p>No sales yet</p>{% endif %}</div>
<div class="card"><h3>📦 Products</h3>{% for code, v in products.items() %}<div class="item"><span>{{ v[0] }} ({{ code }})</span><b>R{{ v[1] }}</b></div>{% endfor %}</div></body></html>
"""

@app.route("/")
def home():
    u = current_user()
    if not u: return redirect("/login")
    if not u.get("card_last4"): return redirect("/save_card_page")
    total = sum(p for n,p in trolley)
    return render_template_string(HTML, trolley=trolley, total=f"{total:.2f}", count=len(trolley), name=u["name"], last4=u["card_last4"])

@app.route("/login")
def login_page(): return render_template_string(LOGIN_HTML)
@app.route("/login", methods=["POST"])
def login():
    name = request.form["name"].strip()
    phone = request.form["phone"].strip()
    if phone not in users: users[phone] = {"name": name, "card_last4": "", "card_name": ""}
    else: users[phone]["name"] = name
    session["phone"] = phone
    session["name"] = name
    if users[phone].get("card_last4"): return redirect("/")
    return redirect("/save_card_page")

@app.route("/save_card_page")
def save_card_page():
    u = current_user()
    if not u: return redirect("/login")
    return render_template_string(CARD_HTML, name=u["name"])

@app.route("/save_card", methods=["POST"])
def save_card():
    u = current_user()
    if not u: return redirect("/login")
    num = request.form.get("card_num","").replace(" ","").strip()
    u["card_last4"] = num[-4:] if len(num)>=4 else "4242"
    u["card_name"] = request.form.get("card_name","")
    return redirect("/")

@app.route("/logout")
def logout():
    session.clear(); trolley.clear(); return redirect("/login")

@app.route("/add", methods=["POST"])
def add():
    if not current_user(): return redirect("/login")
    code = request.form["code"].strip()
    if code in products: trolley.append(products[code])
    return redirect("/")

@app.route("/remove", methods=["POST","GET"])
def remove():
    if trolley: trolley.pop()
    return redirect("/")

@app.route("/walkout")
def walkout():
    u = current_user()
    if not u: return redirect("/login")
    total = sum(p for n,p in trolley)
    if total == 0: return redirect("/")
    return render_template_string(WALKOUT, total=f"{total:.2f}", count=len(trolley), name=u["name"], last4=u["card_last4"], card_name=u["card_name"])

@app.route("/confirm_walkout", methods=["POST"])
def confirm_walkout():
    u = current_user()
    if not u: return redirect("/login")
    total = sum(p for n,p in trolley)
    count = len(trolley)
    if trolley:
        total_sales[0] += total
        sales_history.append((count, f"{total:.2f}", u["name"], u["card_last4"]))
        trolley.clear()
    return render_template_string(SUCCESS, total=f"{total:.2f}", count=count, name=u["name"], last4=u["card_last4"], phone=session.get("phone",""))

@app.route("/manager")
def manager():
    return render_template_string(MANAGER, sales_total=f"{total_sales[0]:.2f}", sales_count=len(sales_history), history=sales_history, products=products)

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)
