from contextlib import asynccontextmanager
from pathlib import Path
import sqlite3
from datetime import datetime
from typing import Optional

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

BASE = Path(__file__).resolve().parent.parent
DB = Path("/tmp/loqma.db")
STATIC = BASE / "app" / "static"

MENU = [
    {"id": 1, "name": "Classic Burger", "category": "برجر", "description": "برجر لحم، جبنة شيدر، خس، طماطم وصوص لقمة.", "price": 145, "tag": "الأكثر طلباً", "emoji": "🍔"},
    {"id": 2, "name": "Crispy Chicken", "category": "ساندوتشات", "description": "فراخ كرسبي مقرمشة، خس ومايونيز بصوص خاص.", "price": 125, "tag": "مميز", "emoji": "🍗"},
    {"id": 3, "name": "Margherita Pizza", "category": "بيتزا", "description": "صلصة طماطم، موتزاريلا وريحان طازج.", "price": 165, "tag": "جديد", "emoji": "🍕"},
    {"id": 4, "name": "Loaded Fries", "category": "جانبيات", "description": "بطاطس مقرمشة مع جبنة وصوص لقمة.", "price": 75, "tag": "", "emoji": "🍟"},
    {"id": 5, "name": "Chicken Wrap", "category": "ساندوتشات", "description": "شرائح دجاج مشوي وخضار طازجة في خبز تورتيلا.", "price": 110, "tag": "", "emoji": "🌯"},
    {"id": 6, "name": "Cola", "category": "مشروبات", "description": "مشروب غازي بارد.", "price": 30, "tag": "", "emoji": "🥤"},
    {"id": 7, "name": "Chocolate Brownie", "category": "حلويات", "description": "براوني شوكولاتة غني وطري.", "price": 65, "tag": "حلو", "emoji": "🍫"},
    {"id": 8, "name": "Family Combo", "category": "عروض", "description": "2 برجر كلاسيك + بطاطس كبيرة + 2 مشروب.", "price": 330, "tag": "وفر 55 جنيه", "emoji": "🍱"},
]

@asynccontextmanager
async def lifespan(app: FastAPI):
    with sqlite3.connect(DB) as con:
        con.execute("""
            CREATE TABLE IF NOT EXISTS orders (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                customer_name TEXT NOT NULL,
                phone TEXT NOT NULL,
                address TEXT NOT NULL,
                items_json TEXT NOT NULL,
                total INTEGER NOT NULL,
                notes TEXT DEFAULT '',
                created_at TEXT NOT NULL
            )
        """)
    yield

app = FastAPI(title="Loqma Restaurant", description="Restaurant menu and simple order assistant", version="1.0.0", lifespan=lifespan)
app.mount("/static", StaticFiles(directory=STATIC), name="static")

class OrderItem(BaseModel):
    menu_id: int
    quantity: int = Field(ge=1, le=20)

class OrderRequest(BaseModel):
    customer_name: str = Field(min_length=2, max_length=80)
    phone: str = Field(min_length=8, max_length=20)
    address: str = Field(min_length=5, max_length=250)
    items: list[OrderItem] = Field(min_length=1)
    notes: str = Field(default="", max_length=300)

class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=500)

@app.get("/", include_in_schema=False)
def home():
    return FileResponse(STATIC / "index.html")

@app.get("/health")
def health():
    return {"status": "ok", "service": "Loqma Restaurant"}

@app.get("/api/menu")
def get_menu(category: Optional[str] = None):
    if category and category != "الكل":
        return [item for item in MENU if item["category"] == category]
    return MENU

@app.post("/api/orders", status_code=201)
def create_order(payload: OrderRequest):
    by_id = {item["id"]: item for item in MENU}
    order_lines, total = [], 0
    for requested in payload.items:
        item = by_id.get(requested.menu_id)
        if not item:
            raise HTTPException(status_code=400, detail=f"الصنف رقم {requested.menu_id} غير موجود.")
        line_total = item["price"] * requested.quantity
        total += line_total
        order_lines.append({
            "menu_id": item["id"], "name": item["name"],
            "quantity": requested.quantity, "unit_price": item["price"],
            "line_total": line_total
        })
    import json
    with sqlite3.connect(DB) as con:
        cur = con.execute(
            """INSERT INTO orders(customer_name, phone, address, items_json, total, notes, created_at)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (payload.customer_name.strip(), payload.phone.strip(), payload.address.strip(),
             json.dumps(order_lines, ensure_ascii=False), total, payload.notes.strip(),
             datetime.now().isoformat(timespec="seconds"))
        )
        order_id = cur.lastrowid
    return {"message": "تم استلام طلبك بنجاح!", "order_id": order_id, "total": total, "items": order_lines}

FAQ = [
    (["مواعيد", "تفتح", "تقفل", "العمل", "شغالين"], "مواعيد مطعم لقمة يومياً من 12 ظهراً حتى 12 منتصف الليل."),
    (["عنوان", "مكان", "فين", "الموقع"], "عنواننا التجريبي: 10 شارع المثال، القاهرة. العنوان ده افتراضي ضمن المشروع التعليمي."),
    (["توصيل", "الدليفري", "يوصل", "الشحن"], "التوصيل متاح داخل نطاق المطعم التجريبي. اكتب عنوانك عند إرسال الطلب."),
    (["دفع", "كاش", "فيزا", "بطاقة"], "في النسخة التجريبية، الدفع عند الاستلام فقط."),
    (["منيو", "قائمة", "الأكل", "الوجبات", "الاسعار", "أسعار"], "تقدر تشوف كل الأصناف والأسعار في قسم المنيو أعلى الصفحة."),
    (["اطلب", "طلب", "اوردر", "أوردر", "ازاي"], "اختار الأصناف من المنيو واضغط «أضف للسلة»، وبعدها افتح السلة واملأ بيانات التوصيل واضغط تأكيد الطلب."),
    (["برجر"], "عندنا Classic Burger بسعر 145 جنيه. هتلاقيه في قسم البرجر بالمنيو."),
    (["بيتزا"], "عندنا Margherita Pizza بسعر 165 جنيه."),
    (["خصم", "عرض", "عروض"], "عندنا Family Combo بسعر 330 جنيه: 2 برجر + بطاطس كبيرة + 2 مشروب."),
]

@app.post("/api/chat")
def chat(payload: ChatRequest):
    q = payload.message.strip().lower()
    for keywords, answer in FAQ:
        if any(word in q for word in keywords):
            return {"answer": answer, "source": "restaurant_faq"}
    return {"answer": "مش متأكد من المعلومة دي حالياً. أقدر أساعدك في المنيو والأسعار ومواعيد العمل والتوصيل وطريقة الطلب.", "source": "fallback"}
