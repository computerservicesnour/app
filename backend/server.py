from fastapi import FastAPI, APIRouter, HTTPException, Depends, status, BackgroundTasks
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
from pathlib import Path
from pydantic import BaseModel, Field, ConfigDict, EmailStr
from typing import List, Optional, Dict, Any
import uuid
from datetime import datetime, timezone, timedelta
import jwt
import bcrypt
import json
from bson import ObjectId
import random
import string

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# MongoDB connection
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

# JWT Settings
JWT_SECRET = os.environ.get('JWT_SECRET', 'sina-hesab-secret-key-2024')
JWT_ALGORITHM = 'HS256'
JWT_EXPIRATION_HOURS = 24

# Create the main app
app = FastAPI(title="سینا حساب API")
api_router = APIRouter(prefix="/api")
security = HTTPBearer()

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# ============ MODELS ============

class UserCreate(BaseModel):
    email: EmailStr
    password: str
    name: str

class UserLogin(BaseModel):
    email: EmailStr
    password: str

class UserResponse(BaseModel):
    id: str
    email: str
    name: str
    created_at: str

class ForgotPassword(BaseModel):
    email: EmailStr

class ResetPassword(BaseModel):
    token: str
    new_password: str

# Personnel Model
class PersonnelCreate(BaseModel):
    name: str
    national_id: str
    phone: Optional[str] = None
    email: Optional[str] = None
    hire_date: str
    base_salary: float = 103909680  # حقوق پایه ماهانه 1404
    housing_allowance: float = 9000000  # حق مسکن
    food_allowance: float = 22000000  # بن کارگری
    marriage_allowance: float = 0  # حق تاهل
    children_count: int = 0  # تعداد فرزندان
    seniority_years: int = 0  # سنوات
    position: Optional[str] = None
    department: Optional[str] = None
    is_active: bool = True

class PersonnelResponse(BaseModel):
    id: str
    personnel_id: str  # شماره پرسنلی
    name: str
    national_id: str
    phone: Optional[str]
    email: Optional[str]
    hire_date: str
    base_salary: float
    housing_allowance: float
    food_allowance: float
    marriage_allowance: float
    children_count: int
    seniority_years: int
    position: Optional[str]
    department: Optional[str]
    is_active: bool
    created_at: str

# Attendance Model
class AttendanceCreate(BaseModel):
    personnel_id: str
    date: str  # YYYY-MM-DD in Shamsi
    entry_time: Optional[str] = None  # HH:MM
    exit_time: Optional[str] = None  # HH:MM
    status: str = "present"  # present, absent, leave, holiday

class AttendanceResponse(BaseModel):
    id: str
    personnel_id: str
    personnel_name: str
    date: str
    entry_time: Optional[str]
    exit_time: Optional[str]
    work_hours: float
    overtime_hours: float
    night_work_hours: float
    holiday_work_hours: float
    friday_work_hours: float
    status: str

# Petty Cash Model
class PettyCashCreate(BaseModel):
    transaction_type: str  # deposit, withdrawal
    amount: float
    description: str
    date: str
    account_number: Optional[str] = None
    card_number: Optional[str] = None
    category: Optional[str] = None

class PettyCashResponse(BaseModel):
    id: str
    transaction_type: str
    amount: float
    description: str
    date: str
    account_number: Optional[str]
    card_number: Optional[str]
    category: Optional[str]
    balance_after: float
    created_at: str

# Inventory Models
class WarehouseCreate(BaseModel):
    name: str
    location: Optional[str] = None
    description: Optional[str] = None

class ProductCreate(BaseModel):
    name: str
    code: str
    unit: str  # عدد، کیلوگرم، متر
    purchase_price: float = 0
    sale_price: float = 0
    min_stock: int = 0
    category: Optional[str] = None

class InventoryMovementCreate(BaseModel):
    product_id: str
    warehouse_id: str
    movement_type: str  # in, out
    quantity: float
    unit_price: float
    description: Optional[str] = None
    date: str
    reference_number: Optional[str] = None

# Store Accounting Models
class PurchaseCreate(BaseModel):
    supplier_name: str
    items: List[Dict[str, Any]]
    total_amount: float
    paid_amount: float = 0
    date: str
    invoice_number: Optional[str] = None
    description: Optional[str] = None

class SaleCreate(BaseModel):
    customer_name: str
    items: List[Dict[str, Any]]
    total_amount: float
    paid_amount: float = 0
    date: str
    invoice_number: Optional[str] = None
    description: Optional[str] = None

# Personal Accounting Models
class IncomeCreate(BaseModel):
    amount: float
    category: str
    description: str
    date: str

class ExpenseCreate(BaseModel):
    amount: float
    category: str
    description: str
    date: str

class BillCreate(BaseModel):
    title: str
    amount: float
    due_date: str
    category: str  # برق، آب، گاز، تلفن
    is_paid: bool = False
    paid_date: Optional[str] = None

class LoanCreate(BaseModel):
    title: str
    total_amount: float
    monthly_payment: float
    start_date: str
    total_installments: int
    paid_installments: int = 0
    description: Optional[str] = None

# Settings Model
class SettingsUpdate(BaseModel):
    moudian_api_key: Optional[str] = None
    moudian_api_secret: Optional[str] = None
    company_name: Optional[str] = None
    company_address: Optional[str] = None
    company_phone: Optional[str] = None
    company_tax_id: Optional[str] = None

# ============ HELPERS ============

def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')

def verify_password(password: str, hashed: str) -> bool:
    return bcrypt.checkpw(password.encode('utf-8'), hashed.encode('utf-8'))

def create_token(user_id: str, email: str) -> str:
    payload = {
        'user_id': user_id,
        'email': email,
        'exp': datetime.now(timezone.utc) + timedelta(hours=JWT_EXPIRATION_HOURS)
    }
    return jwt.encode(payload, JWT_SECRET, algorithm=JWT_ALGORITHM)

async def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)):
    try:
        payload = jwt.decode(credentials.credentials, JWT_SECRET, algorithms=[JWT_ALGORITHM])
        user = await db.users.find_one({'id': payload['user_id']}, {'_id': 0})
        if not user:
            raise HTTPException(status_code=401, detail="کاربر یافت نشد")
        return user
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="توکن منقضی شده است")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="توکن نامعتبر است")

async def generate_personnel_id() -> str:
    """Generate auto-incrementing personnel ID like 001, 002, etc."""
    last_personnel = await db.personnel.find_one(sort=[('personnel_id', -1)])
    if last_personnel and 'personnel_id' in last_personnel:
        last_num = int(last_personnel['personnel_id'])
        return str(last_num + 1).zfill(3)
    return "001"

def generate_reset_token() -> str:
    return ''.join(random.choices(string.ascii_letters + string.digits, k=32))

# Persian Holidays 1404
PERSIAN_HOLIDAYS_1404 = [
    "1404-01-01", "1404-01-02", "1404-01-03", "1404-01-04", "1404-01-12", "1404-01-13",
    "1404-02-02", "1404-02-14", "1404-02-15", "1404-03-14", "1404-03-15",
    "1404-04-07", "1404-06-04", "1404-06-13", "1404-06-23",
    "1404-08-08", "1404-08-17", "1404-08-28",
    "1404-09-09", "1404-10-05", "1404-11-22", "1404-12-29"
]

def is_holiday(date_str: str) -> bool:
    """Check if date is a holiday"""
    return date_str in PERSIAN_HOLIDAYS_1404

def is_friday(date_str: str) -> bool:
    """Check if date is Friday (need to convert from Shamsi to check day of week)"""
    # For simplicity, we'll check the last digit pattern for Fridays
    # In real implementation, use jalali-moment conversion
    return False  # This should be calculated properly with jalali calendar

def calculate_work_hours(entry_time: str, exit_time: str) -> Dict[str, float]:
    """Calculate different types of work hours"""
    if not entry_time or not exit_time:
        return {'total': 0, 'overtime': 0, 'night': 0}
    
    entry_h, entry_m = map(int, entry_time.split(':'))
    exit_h, exit_m = map(int, exit_time.split(':'))
    
    total_minutes = (exit_h * 60 + exit_m) - (entry_h * 60 + entry_m)
    total_hours = total_minutes / 60
    
    # Standard work hours: 8 hours
    overtime = max(0, total_hours - 8)
    
    # Night work: 22:00 - 06:00
    night_hours = 0
    if exit_h >= 22 or entry_h < 6:
        # Calculate night work hours
        if entry_h >= 22:
            night_hours = min(exit_h, 6) + 24 - entry_h if exit_h < 22 else exit_h - entry_h
        elif exit_h >= 22:
            night_hours = min(exit_h - 22, 8)
        elif entry_h < 6:
            night_hours = min(6 - entry_h, total_hours)
    
    return {
        'total': round(total_hours, 2),
        'overtime': round(overtime, 2),
        'night': round(night_hours, 2)
    }

# ============ AUTH ROUTES ============

@api_router.post("/auth/register")
async def register(user: UserCreate):
    existing = await db.users.find_one({'email': user.email})
    if existing:
        raise HTTPException(status_code=400, detail="این ایمیل قبلاً ثبت شده است")
    
    user_id = str(uuid.uuid4())
    user_doc = {
        'id': user_id,
        'email': user.email,
        'name': user.name,
        'password': hash_password(user.password),
        'created_at': datetime.now(timezone.utc).isoformat()
    }
    await db.users.insert_one(user_doc)
    
    token = create_token(user_id, user.email)
    return {
        'token': token,
        'user': {'id': user_id, 'email': user.email, 'name': user.name}
    }

@api_router.post("/auth/login")
async def login(user: UserLogin):
    db_user = await db.users.find_one({'email': user.email}, {'_id': 0})
    if not db_user or not verify_password(user.password, db_user['password']):
        raise HTTPException(status_code=401, detail="ایمیل یا رمز عبور اشتباه است")
    
    token = create_token(db_user['id'], db_user['email'])
    return {
        'token': token,
        'user': {'id': db_user['id'], 'email': db_user['email'], 'name': db_user['name']}
    }

@api_router.post("/auth/forgot-password")
async def forgot_password(data: ForgotPassword):
    user = await db.users.find_one({'email': data.email})
    if not user:
        # Don't reveal if email exists
        return {'message': 'اگر ایمیل در سیستم وجود داشته باشد، لینک بازیابی ارسال خواهد شد'}
    
    reset_token = generate_reset_token()
    await db.password_resets.insert_one({
        'email': data.email,
        'token': reset_token,
        'created_at': datetime.now(timezone.utc).isoformat(),
        'expires_at': (datetime.now(timezone.utc) + timedelta(hours=1)).isoformat(),
        'used': False
    })
    
    # In production, send email here
    logger.info(f"Password reset token for {data.email}: {reset_token}")
    
    return {'message': 'لینک بازیابی رمز عبور به ایمیل شما ارسال شد', 'token': reset_token}

@api_router.post("/auth/reset-password")
async def reset_password(data: ResetPassword):
    reset_doc = await db.password_resets.find_one({
        'token': data.token,
        'used': False
    })
    
    if not reset_doc:
        raise HTTPException(status_code=400, detail="توکن نامعتبر یا منقضی شده است")
    
    if datetime.fromisoformat(reset_doc['expires_at']) < datetime.now(timezone.utc):
        raise HTTPException(status_code=400, detail="توکن منقضی شده است")
    
    await db.users.update_one(
        {'email': reset_doc['email']},
        {'$set': {'password': hash_password(data.new_password)}}
    )
    
    await db.password_resets.update_one(
        {'token': data.token},
        {'$set': {'used': True}}
    )
    
    return {'message': 'رمز عبور با موفقیت تغییر کرد'}

@api_router.get("/auth/me")
async def get_me(user=Depends(get_current_user)):
    return {'id': user['id'], 'email': user['email'], 'name': user['name']}

# ============ PERSONNEL ROUTES ============

@api_router.post("/personnel")
async def create_personnel(data: PersonnelCreate, user=Depends(get_current_user)):
    personnel_id = await generate_personnel_id()
    doc = {
        'id': str(uuid.uuid4()),
        'personnel_id': personnel_id,
        **data.model_dump(),
        'user_id': user['id'],
        'created_at': datetime.now(timezone.utc).isoformat()
    }
    await db.personnel.insert_one(doc)
    doc.pop('_id', None)
    return doc

@api_router.get("/personnel")
async def get_personnel(user=Depends(get_current_user)):
    personnel = await db.personnel.find({'user_id': user['id']}, {'_id': 0}).to_list(1000)
    return personnel

@api_router.get("/personnel/{personnel_id}")
async def get_personnel_by_id(personnel_id: str, user=Depends(get_current_user)):
    person = await db.personnel.find_one({'id': personnel_id, 'user_id': user['id']}, {'_id': 0})
    if not person:
        raise HTTPException(status_code=404, detail="پرسنل یافت نشد")
    return person

@api_router.put("/personnel/{personnel_id}")
async def update_personnel(personnel_id: str, data: PersonnelCreate, user=Depends(get_current_user)):
    result = await db.personnel.update_one(
        {'id': personnel_id, 'user_id': user['id']},
        {'$set': data.model_dump()}
    )
    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="پرسنل یافت نشد")
    return {'message': 'با موفقیت به‌روزرسانی شد'}

@api_router.delete("/personnel/{personnel_id}")
async def delete_personnel(personnel_id: str, user=Depends(get_current_user)):
    result = await db.personnel.delete_one({'id': personnel_id, 'user_id': user['id']})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="پرسنل یافت نشد")
    return {'message': 'با موفقیت حذف شد'}

# ============ ATTENDANCE ROUTES ============

@api_router.post("/attendance")
async def create_attendance(data: AttendanceCreate, user=Depends(get_current_user)):
    # Get personnel info
    person = await db.personnel.find_one({'id': data.personnel_id, 'user_id': user['id']})
    if not person:
        raise HTTPException(status_code=404, detail="پرسنل یافت نشد")
    
    # Calculate work hours
    hours = calculate_work_hours(data.entry_time, data.exit_time)
    
    # Check if holiday or Friday
    holiday_hours = 0
    friday_hours = 0
    if is_holiday(data.date):
        holiday_hours = hours['total']
    
    doc = {
        'id': str(uuid.uuid4()),
        'personnel_id': data.personnel_id,
        'personnel_name': person['name'],
        'date': data.date,
        'entry_time': data.entry_time,
        'exit_time': data.exit_time,
        'work_hours': hours['total'],
        'overtime_hours': hours['overtime'],
        'night_work_hours': hours['night'],
        'holiday_work_hours': holiday_hours,
        'friday_work_hours': friday_hours,
        'status': data.status,
        'user_id': user['id'],
        'created_at': datetime.now(timezone.utc).isoformat()
    }
    
    # Update or insert
    existing = await db.attendance.find_one({
        'personnel_id': data.personnel_id,
        'date': data.date,
        'user_id': user['id']
    })
    
    if existing:
        await db.attendance.update_one(
            {'id': existing['id']},
            {'$set': doc}
        )
        doc['id'] = existing['id']
    else:
        await db.attendance.insert_one(doc)
    
    doc.pop('_id', None)
    return doc

@api_router.get("/attendance")
async def get_attendance(year: int = None, month: int = None, personnel_id: str = None, user=Depends(get_current_user)):
    query = {'user_id': user['id']}
    if personnel_id:
        query['personnel_id'] = personnel_id
    if year and month:
        month_str = f"{year}-{str(month).zfill(2)}"
        query['date'] = {'$regex': f'^{month_str}'}
    
    attendance = await db.attendance.find(query, {'_id': 0}).to_list(1000)
    return attendance

@api_router.get("/attendance/today")
async def get_today_attendance(user=Depends(get_current_user)):
    # Return today's attendance for dashboard
    today_records = await db.attendance.find(
        {'user_id': user['id']},
        {'_id': 0}
    ).sort('date', -1).to_list(100)
    return today_records

# ============ PETTY CASH ROUTES ============

@api_router.post("/petty-cash")
async def create_petty_cash(data: PettyCashCreate, user=Depends(get_current_user)):
    # Calculate balance
    last_transaction = await db.petty_cash.find_one(
        {'user_id': user['id']},
        sort=[('created_at', -1)]
    )
    
    current_balance = last_transaction['balance_after'] if last_transaction else 0
    
    if data.transaction_type == 'deposit':
        new_balance = current_balance + data.amount
    else:
        new_balance = current_balance - data.amount
    
    doc = {
        'id': str(uuid.uuid4()),
        **data.model_dump(),
        'balance_after': new_balance,
        'user_id': user['id'],
        'created_at': datetime.now(timezone.utc).isoformat()
    }
    await db.petty_cash.insert_one(doc)
    doc.pop('_id', None)
    return doc

@api_router.get("/petty-cash")
async def get_petty_cash(user=Depends(get_current_user)):
    transactions = await db.petty_cash.find({'user_id': user['id']}, {'_id': 0}).sort('created_at', -1).to_list(1000)
    return transactions

@api_router.get("/petty-cash/balance")
async def get_petty_cash_balance(user=Depends(get_current_user)):
    last_transaction = await db.petty_cash.find_one(
        {'user_id': user['id']},
        {'_id': 0},
        sort=[('created_at', -1)]
    )
    return {'balance': last_transaction['balance_after'] if last_transaction else 0}

@api_router.delete("/petty-cash/{transaction_id}")
async def delete_petty_cash(transaction_id: str, user=Depends(get_current_user)):
    result = await db.petty_cash.delete_one({'id': transaction_id, 'user_id': user['id']})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="تراکنش یافت نشد")
    return {'message': 'با موفقیت حذف شد'}

# ============ INVENTORY ROUTES ============

@api_router.post("/warehouses")
async def create_warehouse(data: WarehouseCreate, user=Depends(get_current_user)):
    doc = {
        'id': str(uuid.uuid4()),
        **data.model_dump(),
        'user_id': user['id'],
        'created_at': datetime.now(timezone.utc).isoformat()
    }
    await db.warehouses.insert_one(doc)
    doc.pop('_id', None)
    return doc

@api_router.get("/warehouses")
async def get_warehouses(user=Depends(get_current_user)):
    warehouses = await db.warehouses.find({'user_id': user['id']}, {'_id': 0}).to_list(100)
    return warehouses

@api_router.delete("/warehouses/{warehouse_id}")
async def delete_warehouse(warehouse_id: str, user=Depends(get_current_user)):
    result = await db.warehouses.delete_one({'id': warehouse_id, 'user_id': user['id']})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="انبار یافت نشد")
    return {'message': 'با موفقیت حذف شد'}

@api_router.post("/products")
async def create_product(data: ProductCreate, user=Depends(get_current_user)):
    doc = {
        'id': str(uuid.uuid4()),
        **data.model_dump(),
        'user_id': user['id'],
        'created_at': datetime.now(timezone.utc).isoformat()
    }
    await db.products.insert_one(doc)
    doc.pop('_id', None)
    return doc

@api_router.get("/products")
async def get_products(user=Depends(get_current_user)):
    products = await db.products.find({'user_id': user['id']}, {'_id': 0}).to_list(1000)
    return products

@api_router.put("/products/{product_id}")
async def update_product(product_id: str, data: ProductCreate, user=Depends(get_current_user)):
    result = await db.products.update_one(
        {'id': product_id, 'user_id': user['id']},
        {'$set': data.model_dump()}
    )
    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="محصول یافت نشد")
    return {'message': 'با موفقیت به‌روزرسانی شد'}

@api_router.delete("/products/{product_id}")
async def delete_product(product_id: str, user=Depends(get_current_user)):
    result = await db.products.delete_one({'id': product_id, 'user_id': user['id']})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="محصول یافت نشد")
    return {'message': 'با موفقیت حذف شد'}

@api_router.post("/inventory/movements")
async def create_inventory_movement(data: InventoryMovementCreate, user=Depends(get_current_user)):
    doc = {
        'id': str(uuid.uuid4()),
        **data.model_dump(),
        'user_id': user['id'],
        'created_at': datetime.now(timezone.utc).isoformat()
    }
    await db.inventory_movements.insert_one(doc)
    doc.pop('_id', None)
    return doc

@api_router.get("/inventory/movements")
async def get_inventory_movements(warehouse_id: str = None, product_id: str = None, user=Depends(get_current_user)):
    query = {'user_id': user['id']}
    if warehouse_id:
        query['warehouse_id'] = warehouse_id
    if product_id:
        query['product_id'] = product_id
    movements = await db.inventory_movements.find(query, {'_id': 0}).to_list(1000)
    return movements

@api_router.get("/inventory/stock")
async def get_inventory_stock(warehouse_id: str = None, user=Depends(get_current_user)):
    pipeline = [
        {'$match': {'user_id': user['id']}},
        {'$group': {
            '_id': {'product_id': '$product_id', 'warehouse_id': '$warehouse_id'},
            'total_in': {'$sum': {'$cond': [{'$eq': ['$movement_type', 'in']}, '$quantity', 0]}},
            'total_out': {'$sum': {'$cond': [{'$eq': ['$movement_type', 'out']}, '$quantity', 0]}}
        }},
        {'$project': {
            'product_id': '$_id.product_id',
            'warehouse_id': '$_id.warehouse_id',
            'stock': {'$subtract': ['$total_in', '$total_out']},
            '_id': 0
        }}
    ]
    
    if warehouse_id:
        pipeline[0]['$match']['warehouse_id'] = warehouse_id
    
    stock = await db.inventory_movements.aggregate(pipeline).to_list(1000)
    
    # Enrich with product and warehouse names
    for item in stock:
        product = await db.products.find_one({'id': item['product_id']}, {'_id': 0, 'name': 1})
        warehouse = await db.warehouses.find_one({'id': item['warehouse_id']}, {'_id': 0, 'name': 1})
        item['product_name'] = product['name'] if product else 'نامشخص'
        item['warehouse_name'] = warehouse['name'] if warehouse else 'نامشخص'
    
    return stock

# ============ STORE ACCOUNTING ROUTES ============

@api_router.post("/purchases")
async def create_purchase(data: PurchaseCreate, user=Depends(get_current_user)):
    doc = {
        'id': str(uuid.uuid4()),
        **data.model_dump(),
        'remaining_amount': data.total_amount - data.paid_amount,
        'user_id': user['id'],
        'created_at': datetime.now(timezone.utc).isoformat()
    }
    await db.purchases.insert_one(doc)
    doc.pop('_id', None)
    return doc

@api_router.get("/purchases")
async def get_purchases(user=Depends(get_current_user)):
    purchases = await db.purchases.find({'user_id': user['id']}, {'_id': 0}).sort('created_at', -1).to_list(1000)
    return purchases

@api_router.delete("/purchases/{purchase_id}")
async def delete_purchase(purchase_id: str, user=Depends(get_current_user)):
    result = await db.purchases.delete_one({'id': purchase_id, 'user_id': user['id']})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="فاکتور یافت نشد")
    return {'message': 'با موفقیت حذف شد'}

@api_router.post("/sales")
async def create_sale(data: SaleCreate, user=Depends(get_current_user)):
    doc = {
        'id': str(uuid.uuid4()),
        **data.model_dump(),
        'remaining_amount': data.total_amount - data.paid_amount,
        'user_id': user['id'],
        'created_at': datetime.now(timezone.utc).isoformat()
    }
    await db.sales.insert_one(doc)
    doc.pop('_id', None)
    return doc

@api_router.get("/sales")
async def get_sales(user=Depends(get_current_user)):
    sales = await db.sales.find({'user_id': user['id']}, {'_id': 0}).sort('created_at', -1).to_list(1000)
    return sales

@api_router.delete("/sales/{sale_id}")
async def delete_sale(sale_id: str, user=Depends(get_current_user)):
    result = await db.sales.delete_one({'id': sale_id, 'user_id': user['id']})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="فاکتور یافت نشد")
    return {'message': 'با موفقیت حذف شد'}

@api_router.get("/store/profit-loss")
async def get_profit_loss(start_date: str = None, end_date: str = None, user=Depends(get_current_user)):
    query = {'user_id': user['id']}
    if start_date and end_date:
        query['date'] = {'$gte': start_date, '$lte': end_date}
    
    purchases = await db.purchases.find(query, {'_id': 0}).to_list(10000)
    sales = await db.sales.find(query, {'_id': 0}).to_list(10000)
    
    total_purchases = sum(p['total_amount'] for p in purchases)
    total_sales = sum(s['total_amount'] for s in sales)
    profit = total_sales - total_purchases
    
    return {
        'total_purchases': total_purchases,
        'total_sales': total_sales,
        'profit': profit,
        'profit_margin': round((profit / total_sales * 100), 2) if total_sales > 0 else 0
    }

# ============ PERSONAL ACCOUNTING ROUTES ============

@api_router.post("/income")
async def create_income(data: IncomeCreate, user=Depends(get_current_user)):
    doc = {
        'id': str(uuid.uuid4()),
        **data.model_dump(),
        'user_id': user['id'],
        'created_at': datetime.now(timezone.utc).isoformat()
    }
    await db.income.insert_one(doc)
    doc.pop('_id', None)
    return doc

@api_router.get("/income")
async def get_income(user=Depends(get_current_user)):
    income = await db.income.find({'user_id': user['id']}, {'_id': 0}).sort('date', -1).to_list(1000)
    return income

@api_router.delete("/income/{income_id}")
async def delete_income(income_id: str, user=Depends(get_current_user)):
    result = await db.income.delete_one({'id': income_id, 'user_id': user['id']})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="درآمد یافت نشد")
    return {'message': 'با موفقیت حذف شد'}

@api_router.post("/expenses")
async def create_expense(data: ExpenseCreate, user=Depends(get_current_user)):
    doc = {
        'id': str(uuid.uuid4()),
        **data.model_dump(),
        'user_id': user['id'],
        'created_at': datetime.now(timezone.utc).isoformat()
    }
    await db.expenses.insert_one(doc)
    doc.pop('_id', None)
    return doc

@api_router.get("/expenses")
async def get_expenses(user=Depends(get_current_user)):
    expenses = await db.expenses.find({'user_id': user['id']}, {'_id': 0}).sort('date', -1).to_list(1000)
    return expenses

@api_router.delete("/expenses/{expense_id}")
async def delete_expense(expense_id: str, user=Depends(get_current_user)):
    result = await db.expenses.delete_one({'id': expense_id, 'user_id': user['id']})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="هزینه یافت نشد")
    return {'message': 'با موفقیت حذف شد'}

@api_router.post("/bills")
async def create_bill(data: BillCreate, user=Depends(get_current_user)):
    doc = {
        'id': str(uuid.uuid4()),
        **data.model_dump(),
        'user_id': user['id'],
        'created_at': datetime.now(timezone.utc).isoformat()
    }
    await db.bills.insert_one(doc)
    doc.pop('_id', None)
    return doc

@api_router.get("/bills")
async def get_bills(user=Depends(get_current_user)):
    bills = await db.bills.find({'user_id': user['id']}, {'_id': 0}).sort('due_date', 1).to_list(1000)
    return bills

@api_router.put("/bills/{bill_id}")
async def update_bill(bill_id: str, data: BillCreate, user=Depends(get_current_user)):
    result = await db.bills.update_one(
        {'id': bill_id, 'user_id': user['id']},
        {'$set': data.model_dump()}
    )
    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="قبض یافت نشد")
    return {'message': 'با موفقیت به‌روزرسانی شد'}

@api_router.delete("/bills/{bill_id}")
async def delete_bill(bill_id: str, user=Depends(get_current_user)):
    result = await db.bills.delete_one({'id': bill_id, 'user_id': user['id']})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="قبض یافت نشد")
    return {'message': 'با موفقیت حذف شد'}

@api_router.post("/loans")
async def create_loan(data: LoanCreate, user=Depends(get_current_user)):
    doc = {
        'id': str(uuid.uuid4()),
        **data.model_dump(),
        'remaining_amount': data.total_amount - (data.paid_installments * data.monthly_payment),
        'user_id': user['id'],
        'created_at': datetime.now(timezone.utc).isoformat()
    }
    await db.loans.insert_one(doc)
    doc.pop('_id', None)
    return doc

@api_router.get("/loans")
async def get_loans(user=Depends(get_current_user)):
    loans = await db.loans.find({'user_id': user['id']}, {'_id': 0}).to_list(100)
    return loans

@api_router.put("/loans/{loan_id}")
async def update_loan(loan_id: str, data: LoanCreate, user=Depends(get_current_user)):
    result = await db.loans.update_one(
        {'id': loan_id, 'user_id': user['id']},
        {'$set': {
            **data.model_dump(),
            'remaining_amount': data.total_amount - (data.paid_installments * data.monthly_payment)
        }}
    )
    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="وام یافت نشد")
    return {'message': 'با موفقیت به‌روزرسانی شد'}

@api_router.delete("/loans/{loan_id}")
async def delete_loan(loan_id: str, user=Depends(get_current_user)):
    result = await db.loans.delete_one({'id': loan_id, 'user_id': user['id']})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="وام یافت نشد")
    return {'message': 'با موفقیت حذف شد'}

# ============ PAYROLL ROUTES ============

# Salary constants for 1404
SALARY_CONSTANTS = {
    'daily_wage': 3463656,  # حداقل دستمزد روزانه
    'monthly_base': 103909680,  # پایه حقوق ماهانه
    'food_allowance': 22000000,  # بن کارگری
    'housing_allowance': 9000000,  # حق مسکن
    'marriage_allowance': 5000000,  # حق تاهل
    'child_allowance': 10390968,  # حق اولاد (هر فرزند)
    'daily_seniority': 94000,  # پایه سنوات روزانه
    'monthly_seniority': 2820000,  # پایه سنوات ماهانه
    'overtime_hourly': 661544,  # هزینه هر ساعت اضافه کاری
    'night_work_rate': 0.35,  # ضریب شب کاری
    'holiday_work_rate': 0.40,  # ضریب تعطیل کاری
    'min_bonus': 143323680,  # حداقل عیدی
    'max_bonus': 214985520,  # حداکثر عیدی
}

@api_router.get("/payroll/calculate/{personnel_id}")
async def calculate_payroll(personnel_id: str, year: int, month: int, user=Depends(get_current_user)):
    # Get personnel info
    person = await db.personnel.find_one({'id': personnel_id, 'user_id': user['id']}, {'_id': 0})
    if not person:
        raise HTTPException(status_code=404, detail="پرسنل یافت نشد")
    
    # Get attendance for the month
    month_str = f"{year}-{str(month).zfill(2)}"
    attendance = await db.attendance.find({
        'personnel_id': personnel_id,
        'date': {'$regex': f'^{month_str}'},
        'user_id': user['id']
    }, {'_id': 0}).to_list(31)
    
    # Calculate totals
    total_work_hours = sum(a.get('work_hours', 0) for a in attendance)
    total_overtime = sum(a.get('overtime_hours', 0) for a in attendance)
    total_night_work = sum(a.get('night_work_hours', 0) for a in attendance)
    total_holiday_work = sum(a.get('holiday_work_hours', 0) for a in attendance)
    total_friday_work = sum(a.get('friday_work_hours', 0) for a in attendance)
    
    # Calculate salary components
    base_salary = person.get('base_salary', SALARY_CONSTANTS['monthly_base'])
    housing = person.get('housing_allowance', SALARY_CONSTANTS['housing_allowance'])
    food = person.get('food_allowance', SALARY_CONSTANTS['food_allowance'])
    
    # Marriage allowance
    marriage = person.get('marriage_allowance', 0)
    
    # Children allowance (max 2 children)
    children_count = min(person.get('children_count', 0), 2)
    children_allowance = children_count * SALARY_CONSTANTS['child_allowance']
    
    # Seniority
    seniority_years = person.get('seniority_years', 0)
    seniority = seniority_years * SALARY_CONSTANTS['monthly_seniority']
    
    # Overtime pay
    overtime_pay = total_overtime * SALARY_CONSTANTS['overtime_hourly']
    
    # Night work pay (35% extra)
    hourly_rate = base_salary / 30 / 8
    night_work_pay = total_night_work * hourly_rate * SALARY_CONSTANTS['night_work_rate']
    
    # Holiday work pay (40% extra)
    holiday_work_pay = (total_holiday_work + total_friday_work) * hourly_rate * (1 + SALARY_CONSTANTS['holiday_work_rate'])
    
    # Gross salary
    gross_salary = base_salary + housing + food + marriage + children_allowance + seniority + overtime_pay + night_work_pay + holiday_work_pay
    
    # Deductions (Insurance: 7%)
    insurance_deduction = gross_salary * 0.07
    tax_deduction = 0  # Simplified - no tax for minimum wage earners
    
    # Net salary
    net_salary = gross_salary - insurance_deduction - tax_deduction
    
    payroll = {
        'personnel_id': personnel_id,
        'personnel_name': person['name'],
        'personnel_code': person.get('personnel_id', ''),
        'year': year,
        'month': month,
        'work_days': len([a for a in attendance if a.get('status') == 'present']),
        'total_work_hours': round(total_work_hours, 2),
        'total_overtime_hours': round(total_overtime, 2),
        'total_night_work_hours': round(total_night_work, 2),
        'total_holiday_work_hours': round(total_holiday_work + total_friday_work, 2),
        'base_salary': base_salary,
        'housing_allowance': housing,
        'food_allowance': food,
        'marriage_allowance': marriage,
        'children_allowance': children_allowance,
        'seniority_allowance': seniority,
        'overtime_pay': round(overtime_pay),
        'night_work_pay': round(night_work_pay),
        'holiday_work_pay': round(holiday_work_pay),
        'gross_salary': round(gross_salary),
        'insurance_deduction': round(insurance_deduction),
        'tax_deduction': round(tax_deduction),
        'net_salary': round(net_salary)
    }
    
    return payroll

@api_router.get("/payroll/list")
async def get_payroll_list(year: int, month: int, user=Depends(get_current_user)):
    personnel = await db.personnel.find({'user_id': user['id'], 'is_active': True}, {'_id': 0}).to_list(1000)
    
    payroll_list = []
    for person in personnel:
        payroll = await calculate_payroll(person['id'], year, month, user)
        payroll_list.append(payroll)
    
    return payroll_list

@api_router.get("/payroll/payslip/{personnel_code}")
async def get_payslip(personnel_code: str, year: int, month: int, user=Depends(get_current_user)):
    person = await db.personnel.find_one({'personnel_id': personnel_code, 'user_id': user['id']}, {'_id': 0})
    if not person:
        raise HTTPException(status_code=404, detail="پرسنل با این شماره پرسنلی یافت نشد")
    
    payroll = await calculate_payroll(person['id'], year, month, user)
    return payroll

# ============ SETTINGS ROUTES ============

@api_router.get("/settings")
async def get_settings(user=Depends(get_current_user)):
    settings = await db.settings.find_one({'user_id': user['id']}, {'_id': 0})
    return settings or {}

@api_router.put("/settings")
async def update_settings(data: SettingsUpdate, user=Depends(get_current_user)):
    settings_data = {k: v for k, v in data.model_dump().items() if v is not None}
    settings_data['user_id'] = user['id']
    settings_data['updated_at'] = datetime.now(timezone.utc).isoformat()
    
    await db.settings.update_one(
        {'user_id': user['id']},
        {'$set': settings_data},
        upsert=True
    )
    return {'message': 'تنظیمات با موفقیت ذخیره شد'}

# ============ MOUDIAN ROUTES ============

@api_router.get("/moudian/invoices")
async def get_moudian_invoices(user=Depends(get_current_user)):
    """Get list of invoices ready for Moudian submission"""
    sales = await db.sales.find({'user_id': user['id']}, {'_id': 0}).sort('created_at', -1).to_list(1000)
    return sales

@api_router.post("/moudian/submit")
async def submit_to_moudian(invoice_ids: List[str], user=Depends(get_current_user)):
    """Submit invoices to Moudian system (placeholder)"""
    settings = await db.settings.find_one({'user_id': user['id']}, {'_id': 0})
    
    if not settings or not settings.get('moudian_api_key'):
        raise HTTPException(status_code=400, detail="لطفاً ابتدا API سامانه مودیان را در تنظیمات وارد کنید")
    
    # In production, this would make actual API calls to Moudian
    # For now, we'll simulate the submission
    submitted = []
    for invoice_id in invoice_ids:
        sale = await db.sales.find_one({'id': invoice_id, 'user_id': user['id']})
        if sale:
            # Mark as submitted
            await db.sales.update_one(
                {'id': invoice_id},
                {'$set': {'moudian_submitted': True, 'moudian_submitted_at': datetime.now(timezone.utc).isoformat()}}
            )
            submitted.append(invoice_id)
    
    return {'message': f'{len(submitted)} فاکتور با موفقیت ارسال شد', 'submitted_ids': submitted}

# ============ BACKUP ROUTES ============

@api_router.get("/backup")
async def create_backup(user=Depends(get_current_user)):
    """Create a backup of all user data"""
    backup_data = {
        'created_at': datetime.now(timezone.utc).isoformat(),
        'user_id': user['id'],
        'data': {}
    }
    
    collections = ['personnel', 'attendance', 'petty_cash', 'warehouses', 'products', 
                   'inventory_movements', 'purchases', 'sales', 'income', 'expenses', 
                   'bills', 'loans', 'settings']
    
    for collection in collections:
        data = await db[collection].find({'user_id': user['id']}, {'_id': 0}).to_list(10000)
        backup_data['data'][collection] = data
    
    return backup_data

@api_router.post("/restore")
async def restore_backup(backup_data: Dict[str, Any], user=Depends(get_current_user)):
    """Restore user data from backup"""
    if 'data' not in backup_data:
        raise HTTPException(status_code=400, detail="فرمت فایل پشتیبان نامعتبر است")
    
    collections = ['personnel', 'attendance', 'petty_cash', 'warehouses', 'products', 
                   'inventory_movements', 'purchases', 'sales', 'income', 'expenses', 
                   'bills', 'loans', 'settings']
    
    restored_counts = {}
    
    for collection in collections:
        if collection in backup_data['data']:
            # Delete existing data
            await db[collection].delete_many({'user_id': user['id']})
            
            # Insert backup data
            items = backup_data['data'][collection]
            if items:
                for item in items:
                    item['user_id'] = user['id']
                await db[collection].insert_many(items)
            restored_counts[collection] = len(items)
    
    return {'message': 'بازگردانی با موفقیت انجام شد', 'restored_counts': restored_counts}

# ============ DASHBOARD ROUTES ============

@api_router.get("/dashboard/stats")
async def get_dashboard_stats(user=Depends(get_current_user)):
    """Get dashboard statistics"""
    # Personnel stats
    total_personnel = await db.personnel.count_documents({'user_id': user['id'], 'is_active': True})
    
    # Petty cash balance
    last_transaction = await db.petty_cash.find_one(
        {'user_id': user['id']},
        sort=[('created_at', -1)]
    )
    petty_cash_balance = last_transaction['balance_after'] if last_transaction else 0
    
    # Today's attendance
    # Get most recent attendance records
    recent_attendance = await db.attendance.find(
        {'user_id': user['id']},
        {'_id': 0}
    ).sort('date', -1).to_list(100)
    
    present_today = len([a for a in recent_attendance if a.get('status') == 'present'][:total_personnel])
    
    # Unpaid bills
    unpaid_bills = await db.bills.count_documents({'user_id': user['id'], 'is_paid': False})
    
    # Monthly sales
    sales = await db.sales.find({'user_id': user['id']}, {'_id': 0, 'total_amount': 1}).to_list(1000)
    total_sales = sum(s.get('total_amount', 0) for s in sales)
    
    # Monthly purchases
    purchases = await db.purchases.find({'user_id': user['id']}, {'_id': 0, 'total_amount': 1}).to_list(1000)
    total_purchases = sum(p.get('total_amount', 0) for p in purchases)
    
    return {
        'total_personnel': total_personnel,
        'present_today': present_today,
        'petty_cash_balance': petty_cash_balance,
        'unpaid_bills': unpaid_bills,
        'total_sales': total_sales,
        'total_purchases': total_purchases,
        'profit': total_sales - total_purchases
    }

@api_router.get("/salary-constants")
async def get_salary_constants():
    """Get salary constants for 1404"""
    return SALARY_CONSTANTS

@api_router.get("/persian-holidays")
async def get_persian_holidays():
    """Get Persian holidays for 1404"""
    return PERSIAN_HOLIDAYS_1404

# ============ MAIN APP SETUP ============

app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get('CORS_ORIGINS', '*').split(','),
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()
