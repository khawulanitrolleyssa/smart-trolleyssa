from flask import Flask, render_template_string, request, redirect, session, g
import sqlite3, os
app = Flask(__name__)
app.secret_key = "smart-trolley-v6-real-app-2026"
DB = "smart_trolley.db"

def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(DB)
        g.db.row_factory = sqlite3.Row
    return g.db

@app.teardown_appcontext
def close_db(e=None):
    db = g.pop("db", None)
    if db: db.close()

def init_db():
    db = sqlite3.connect(DB)
    db.execute("CREATE TABLE IF NOT EXISTS stores (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT, phone TEXT UNIQUE, password TEXT)")
    db.execute("CREATE TABLE IF NOT EXISTS products (id INTEGER PRIMARY KEY AUTOINCREMENT, store_id INTEGER, code TEXT, name TEXT, price REAL, UNIQUE(store_id, code))")
    db.execute("CREATE TABLE IF NOT EXISTS sales (id INTEGER PRIMARY KEY AUTOINCREMENT, store_id INTEGER, items INTEGER, total REAL, customer TEXT, last4 TEXT, created_at DATETIME DEFAULT CURRENT_TIMESTAMP)")
    # Demo store if empty
    c = db.execute("SELECT count(*) FROM stores").fetchone()[0]
    if c == 0:
        db.execute("INSERT INTO stores (name, phone, password) VALUES (?,?,?)", ("Demo Spar Umtata", "0730000000", "1234"))
        sid = db.execute("SELECT id FROM stores WHERE phone=?", ("0730000000",)).fetchone()[0]
        demo = [("123","Milk 1L",32.50),("456","Bread White",25.00),("789","Coke 2L",29.99),("111","Simba Chips 120g",22.50),("222","Eggs 6 pack",34.99),("333","Sugar 2kg",45.99),("444","Rice 2kg",52.99),("555","Maize Meal 5kg",68.99)]
        for code,name,price in demo:
            db.execute("INSERT INTO products (store_id, code, name, price) VALUES (?,?,?,?)", (sid,code,name,price))
        db.commit()
    db.close()
init_db()

BASE = "<meta name='viewport' content='width=device-width, initial-scale=1'><style>body{font-family:Arial;background:#f2f2f2;margin:0}.header{background:#131921;color:white;padding:18px;text-align:center}.header span{color:#ff9900}.card{background:white;margin:15px;padding:20px;border-radius:15px}.big{font-size:36px;color:#00a651;margin:0}input{width:95%;padding:14px;font-size:16px;border-radius:10px;border:2px solid #131921;margin-top:8px;box-sizing:border-box}.btn{border:none;padding:16px;width:100%;font-size:18px;border-radius:10px;margin-top:10px;font-weight:bold;cursor:pointer}.orange{background:#ff9900}.green{background:#00a651;color:white}.black{background:#131921;color:white}.grey{background:#888;color:white}.red{background:#e53935;color:white}.item{display:flex;justify-content:space-between;padding:10px 0;border-bottom:1px solid #eee;align-items:center}</style>"

# ---------- HOME - CHOOSE STORE ----------
@app.route("/")
def home():
    db = get_db()
    stores = db.execute("SELECT * FROM stores").fetchall()
    cards = "".join([f"<div class='card'><h3>🏪 {s['name']}</h3><p>📞 {s['phone']}</p><a href='/shop/{s['id']}'><button class='btn orange'>SHOP HERE →</button></a><a href='/manager_login?store_id={s['id']}'><button class='btn black'>MANAGER LOGIN →</button></a></div>" for s in stores])
    return f"<!DOCTYPE html><html><head>{BASE}</head><body><div class='header'><h1>🛒 SMART <span>TROLLEY</span></h1><p>Amazon Go for South Africa</p></div><div class='card' style='text-align:center;'><h2>Welcome! Choose Your Store</h2><p>For NYDA / Spar Demo</p><a href='/register_store'><button class='btn green'>➕ REGISTER NEW STORE (For Rent)</button></a></div>{cards}<div class='card' style='text-align:center;color:#666;'><p>Demo Store Login: Phone 0730000000 / Pass 1234</p></div></body></html>"

@app.route("/register_store")
def reg_page():
    return f"<!DOCTYPE html><html><head>{BASE}</head><body><div class='card'><h2>🏪 Register Your Store</h2><p>You rent Smart Trolley. No code needed.</p><form method='POST' action='/register_store'><input name='name' placeholder='Store Name e.g. Spar Mthatha' required><input name='phone' placeholder='Store Phone / Login e.g. 0731112222' required><input name='password' placeholder='Create Password' required><button class='btn green'>CREATE MY STORE →</button></form><a href='/'><button class='btn grey'>← BACK</button></a></div></body></html>"

@app.route("/register_store", methods=["POST"])
def reg():
    db = get_db()
    try:
        db.execute("INSERT INTO stores (name, phone, password) VALUES (?,?,?)", (request.form["name"], request.form["phone"], request.form["password"]))
        db.commit()
    except: pass
    return redirect("/")

# ---------- MANAGER ----------
@app.route("/manager_login")
def mlogin_page():
    sid = request.args.get("store_id","")
    return f"<!DOCTYPE html><html><head>{BASE}</head><body><div class='card'><h2>📊 Manager Login</h2><form method='POST' action='/manager_login'><input type='hidden' name='store_id' value='{sid}'><input name='phone' placeholder='Store Phone' required><input name='password' placeholder='Password' type='password' required><button class='btn black'>LOGIN →</button></form></div></body></html>"

@app.route("/manager_login", methods=["POST"])
def mlogin():
    db = get_db()
    s = db.execute("SELECT * FROM stores WHERE phone=? AND password=?", (request.form["phone"], request.form["password"])).fetchone()
    if not s: return "Wrong login. <a href='/'>Back</a>"
    session["manager_store"] = s["id"]
    return redirect("/manager")

@app.route("/manager")
def manager():
    if "manager_store" not in session: return redirect("/")
    sid = session["manager_store"]
    db = get_db()
    store = db.execute("SELECT * FROM stores WHERE id=?", (sid,)).fetchone()
    prods = db.execute("SELECT * FROM products WHERE store_id=? ORDER BY name", (sid,)).fetchall()
    sales = db.execute("SELECT * FROM sales WHERE store_id=? ORDER BY id DESC LIMIT 20", (sid,)).fetchall()
    total = db.execute("SELECT COALESCE(SUM(total),0) FROM sales WHERE store_id=?", (sid,)).fetchone()[0]
    plist = "".join([f"<div class='item'><span>{p['name']} ({p['code']}) - R{p['price']:.2f}</span><span><a href='/edit_product/{p['id']}'>✏️</a> <a href='/delete_product/{p['id']}' onclick=\"return confirm('Delete?')\">🗑️</a></span></div>" for p in prods]) or "<p>No products yet. Add below.</p>"
    slist = "".join([f"<div class='item'><span>{s['items']} items • {s['customer']} • ••••{s['last4']}</span><b>R{s['total']:.2f}</b></div>" for s in sales]) or "<p>No sales yet.</p>"
    return f"<!DOCTYPE html><html><head>{BASE}</head><body><div class='header'><h1>📊 {store['name']}</h1><p>Manager Dashboard • <a href='/' style='color:#ff9900;'>All Stores</a> • <a href='/manager_logout' style='color:white;'>Logout</a></p></div><div class='card'><p>TOTAL SALES</p><h1 class='big'>R{total:.2f}</h1><p>{len(sales)} transactions • {len(prods)} products</p><a href='/shop/{sid}'><button class='btn orange'>🛒 GO TO CUSTOMER SHOP →</button></a></div><div class='card'><h3>➕ ADD PRODUCT - No Code Needed!</h3><form method='POST' action='/add_product'><input name='code' placeholder='Barcode - Scan product back e.g. 600123456789' required><input name='name' placeholder='Name e.g. Lucky Star Pilchards' required><input name='price' type='number' step='0.01' placeholder='Price e.g. 32.99' required><button class='btn green'>💾 SAVE PRODUCT</button></form><p style='color:#666;font-size:13px;'>At Spar: Pick product, type barcode + name + price from shelf. Done. Saved forever.</p></div><div class='card'><h3>📦 Products ({len(prods)})</h3>{plist}</div><div class='card'><h3>🧾 Recent Sales</h3>{slist}</div></body></html>"

@app.route("/add_product", methods=["POST"])
def add_product():
    if "manager_store" not in session: return redirect("/")
    db = get_db()
    try: db.execute("INSERT INTO products (store_id, code, name, price) VALUES (?,?,?,?)", (session["manager_store"], request.form["code"].strip(), request.form["name"].strip(), float(request.form["price"])))
    except: db.execute("UPDATE products SET name=?, price=? WHERE store_id=? AND code=?", (request.form["name"].strip(), float(request.form["price"]), session["manager_store"], request.form["code"].strip()))
    db.commit()
    return redirect("/manager")

@app.route("/edit_product/<int:pid>")
def edit_page(pid):
    db = get_db()
    p = db.execute("SELECT * FROM products WHERE id=?", (pid,)).fetchone()
    return f"<!DOCTYPE html><html><head>{BASE}</head><body><div class='card'><h3>✏️ Edit Product</h3><form method='POST' action='/edit_product/{pid}'><input name='code' value='{p['code']}' required><input name='name' value='{p['name']}' required><input name='price' type='number' step='0.01' value='{p['price']}' required><button class='btn green'>UPDATE</button></form></div></body></html>"
@app.route("/edit_product/<int:pid>", methods=["POST"])
def edit_do(pid):
    db = get_db(); db.execute("UPDATE products SET code=?, name=?, price=? WHERE id=?", (request.form["code"], request.form["name"], float(request.form["price"]), pid)); db.commit(); return redirect("/manager")
@app.route("/delete_product/<int:pid>")
def delete_do(pid):
    db = get_db(); db.execute("DELETE FROM products WHERE id=?", (pid,)); db.commit(); return redirect("/manager")
@app.route("/manager_logout")
def mlogout(): session.pop("manager_store", None); return redirect("/")

# ---------- CUSTOMER SHOP (Amazon Style) ----------
@app.route("/shop/<int:sid>")
def shop_home(sid):
    session["shop_id"] = sid
    if "cust_name" not in session: return redirect(f"/customer_login/{sid}")
    if "card_last4" not in session: return redirect(f"/save_card/{sid}")
    db = get_db()
    store = db.execute("SELECT * FROM stores WHERE id=?", (sid,)).fetchone()
    trolley = session.get("trolley", [])
    total = 0; items_html = ""
    for code in trolley:
        p = db.execute("SELECT * FROM products WHERE store_id=? AND code=?", (sid, code)).fetchone()
        if p: total += p["price"]; items_html += f"<div class='item'><span>{p['name']}</span><b>R{p['price']:.2f}</b></div>"
    if not items_html: items_html = "<p style='text-align:center;color:#999;'>Trolley empty - Scan to start!</p>"
    return f"<!DOCTYPE html><html><head>{BASE}<script src='https://unpkg.com/html5-qrcode'></script></head><body><div class='header'><h1>🛒 SMART <span>TROLLEY</span> - {store['name']}</h1><p>Hi {session.get('cust_name')} 👋 • Card •••• {session.get('card_last4')} • <a href='/customer_logout' style='color:white;'>Logout</a></p></div><div class='card' style='text-align:center;'><p>TOTAL TO PAY</p><h1 class='big'>R{total:.2f}</h1><p>{len(trolley)} items</p><div style='background:#e8f5e9;padding:10px;border-radius:10px;'>💳 Saved Card •••• {session.get('card_last4')} • Walk Out enabled ✅</div></div><div class='card'><h3>🧾 Your Items</h3>{items_html}</div><div class='card'><h3>📷 Scan Item</h3><button class='btn black' onclick='startCam()'>📷 OPEN CAMERA TO SCAN</button><div id='reader' style='width:100%;margin-top:10px;'></div><form method='POST' action='/add_to_trolley'><input id='codeInput' name='code' placeholder='Type barcode e.g. 123' required><button class='btn orange'>ADD +</button></form><form method='POST' action='/remove_last'><button class='btn grey'>↩ REMOVE LAST ITEM</button></form><form action='/walkout'><button class='btn green'>🚶 WALK OUT & PAY →</button></form></div><script>function startCam(){{let s=new Html5QrcodeScanner('reader',{{fps:10,qrbox:250}});s.render((c)=>{{document.getElementById('codeInput').value=c;s.clear();alert('Scanned: '+c+' - Tap ADD +');}});}}</script></body></html>"

@app.route("/customer_login/<int:sid>")
def cust_login_page(sid): return f"<!DOCTYPE html><html><head>{BASE}</head><body><div class='card' style='text-align:center;'><h1>🛒 SMART TROLLEY</h1><p>Amazon Go Style - Scan & Walk Out</p><form method='POST' action='/customer_login/{sid}'><input name='name' placeholder='Your Name e.g. Thabo' required><input name='phone' placeholder='Phone e.g. 0731234567' required><button class='btn orange'>START SHOPPING →</button></form></div></body></html>"
@app.route("/customer_login/<int:sid>", methods=["POST"])
def cust_login(sid):
    session["cust_name"] = request.form["name"]; session["cust_phone"] = request.form["phone"]; session["shop_id"] = sid; session["trolley"] = []
    if "card_last4" in session: return redirect(f"/shop/{sid}")
    return redirect(f"/save_card/{sid}")
@app.route("/save_card/<int:sid>")
def save_card_page(sid): return f"<!DOCTYPE html><html><head>{BASE}</head><body><div class='card' style='text-align:center;'><h1>💳 Save Card Once</h1><p>Like Amazon - Save once, then just Walk Out.</p><form method='POST' action='/save_card/{sid}'><input name='card_name' placeholder='Name on Card' required><input name='card_num' placeholder='Card e.g. 4242 4242 4242 4242' maxlength='19' required><input placeholder='Expiry MM/YY' required><input placeholder='CVV' maxlength='3' required><button class='btn black'>💾 SAVE CARD & SHOP →</button></form><p style='color:#888;font-size:12px;'>Demo Only - Use 4242...</p></div></body></html>"
@app.route("/save_card/<int:sid>", methods=["POST"])
def save_card_do(sid):
    num = request.form.get("card_num","").replace(" ","")
    session["card_last4"] = num[-4:] if len(num)>=4 else "4242"; session["card_name"] = request.form.get("card_name","")
    return redirect(f"/shop/{sid}")
@app.route("/customer_logout")
def cust_logout(): session.clear(); return redirect("/")
@app.route("/add_to_trolley", methods=["POST"])
def add_trolley():
    sid = session.get("shop_id"); code = request.form["code"].strip()
    db = get_db(); p = db.execute("SELECT * FROM products WHERE store_id=? AND code=?", (sid, code)).fetchone()
    if not p:
        # Unknown product -> go to manager add hint
        return f"<!DOCTYPE html><html><head>{BASE}</head><body><div class='card' style='text-align:center;'><h2>⚠️ Product Not Found</h2><p>Barcode <b>{code}</b> is not in this store yet.</p><p>Manager: Add it in Manager Dashboard, then scan again.</p><a href='/shop/{sid}'><button class='btn grey'>← BACK TO SHOP</button></a><a href='/manager'><button class='btn green'>GO ADD PRODUCT →</button></a></div></body></html>"
    t = session.get("trolley", []); t.append(code); session["trolley"] = t
    return redirect(f"/shop/{sid}")
@app.route("/remove_last", methods=["POST"])
def remove_last():
    t = session.get("trolley", []); 
    if t: t.pop()
    session["trolley"] = t; return redirect(f"/shop/{session.get('shop_id')}")
@app.route("/walkout")
def walkout():
    sid = session.get("shop_id"); db = get_db(); trolley = session.get("trolley", []); total = 0
    for code in trolley:
        p = db.execute("SELECT * FROM products WHERE store_id=? AND code=?", (sid, code)).fetchone()
        if p: total += p["price"]
    if total == 0: return redirect(f"/shop/{sid}")
    return f"<!DOCTYPE html><html><head>{BASE}</head><body><div class='card' style='text-align:center;'><h1>🚶 WALK OUT & PAY</h1><p>{session.get('cust_name')}, {len(trolley)} items</p><h1 class='big'>R{total:.2f}</h1><p>💳 Charging saved card •••• {session.get('card_last4')}</p><form method='POST' action='/confirm_walkout'><button class='btn green'>✅ CONFIRM & WALK OUT</button></form><a href='/shop/{sid}'><button class='btn grey'>← BACK</button></a></div></body></html>"
@app.route("/confirm_walkout", methods=["POST"])
def confirm_walkout():
    sid = session.get("shop_id"); db = get_db(); trolley = session.get("trolley", []); total = 0
    for code in trolley:
        p = db.execute("SELECT * FROM products WHERE store_id=? AND code=?", (sid, code)).fetchone()
        if p: total += p["price"]
    if trolley:
        db.execute("INSERT INTO sales (store_id, items, total, customer, last4) VALUES (?,?,?,?,?)", (sid, len(trolley), total, session.get("cust_name",""), session.get("card_last4","")))
        db.commit(); session["trolley"] = []
    return f"<!DOCTYPE html><html><head>{BASE}</head><body><div class='card' style='text-align:center;background:#e8f5e9;'><h1 style='font-size:60px;'>✅</h1><h1>PAYMENT SUCCESSFUL!</h1><p>Thanks {session.get('cust_name')}!</p><h1 class='big'>R{total:.2f}</h1><p>{len(trolley)} items • Charged •••• {session.get('card_last4')}</p><p>🧾 Receipt saved to Manager Dashboard</p><p>You can walk out now!</p><a href='/shop/{sid}'><button class='btn orange'>🛒 SHOP AGAIN →</button></a><a href='/manager'><button class='btn black'>VIEW MANAGER →</button></a></div></body></html>"

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)))
