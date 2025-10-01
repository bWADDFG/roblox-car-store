from flask import Flask, render_template, request, jsonify, session
from flask_cors import CORS
import os
import secrets
from datetime import datetime

app = Flask(__name__)
app.secret_key = os.environ.get('SECRET_KEY', secrets.token_hex(16))
CORS(app)

# قاعدة بيانات مؤقتة (في الذاكرة)
products_db = [
    {
        'id': 1,
        'name': 'لامبورغيني SUV البرتقالية',
        'description': 'سيارة فاخرة بتصميم رياضي عصري وأداء خارق',
        'price': 150,
        'stock': 5,
        'image': 'https://i.imgur.com/8KqXWHY.png',
        'codes': ['LAMBO-XXX1', 'LAMBO-XXX2', 'LAMBO-XXX3', 'LAMBO-XXX4', 'LAMBO-XXX5']
    },
    {
        'id': 2,
        'name': 'سيارة السرعة الخارقة',
        'description': 'أسرع سيارة في روبلوكس بتصميم مستقبلي',
        'price': 50,
        'stock': 15,
        'image': 'https://images.unsplash.com/photo-1503376780353-7e6692767b70?w=500&h=300&fit=crop',
        'codes': [f'SPEED-{i:03d}' for i in range(1, 16)]
    },
    {
        'id': 3,
        'name': 'سيارة الدفع الرباعي الفاخرة',
        'description': 'قوة وفخامة في سيارة واحدة',
        'price': 75,
        'stock': 8,
        'image': 'https://images.unsplash.com/photo-1519641471654-76ce0107ad1b?w=500&h=300&fit=crop',
        'codes': [f'SUV-{i:03d}' for i in range(1, 9)]
    }
]

orders_db = []

# معلومات المسؤول
ADMIN_USERNAME = 'admin'
ADMIN_PASSWORD = 'admin123'

# معلومات البنك
BANK_INFO = {
    'bank_name': 'الراجحي',
    'account_number': 'SA1234567890123456789012',
    'account_name': 'متجر سيارات روبلوكس'
}

@app.route('/')
def index():
    """الصفحة الرئيسية للمتجر"""
    return render_template('index.html')

@app.route('/api/products', methods=['GET'])
def get_products():
    """الحصول على جميع المنتجات"""
    # نرسل المنتجات بدون الأكواد للأمان
    products_safe = []
    for p in products_db:
        product = p.copy()
        product.pop('codes', None)
        products_safe.append(product)
    return jsonify(products_safe)

@app.route('/api/order', methods=['POST'])
def create_order():
    """إنشاء طلب جديد"""
    data = request.json
    
    # التحقق من البيانات
    if not data.get('email') or not data.get('name'):
        return jsonify({'error': 'البريد الإلكتروني والاسم مطلوبان'}), 400
    
    if not data.get('cart') or len(data['cart']) == 0:
        return jsonify({'error': 'السلة فارغة'}), 400
    
    # إنشاء رقم مرجعي للطلب
    order_ref = f"ORD-{datetime.now().strftime('%Y%m%d')}-{len(orders_db) + 1:04d}"
    
    # حساب المجموع وتجهيز الأكواد
    total = 0
    order_items = []
    assigned_codes = []
    
    for item in data['cart']:
        product = next((p for p in products_db if p['id'] == item['id']), None)
        if not product:
            continue
            
        quantity = item['quantity']
        
        # التحقق من المخزون
        if quantity > product['stock']:
            return jsonify({'error': f'الكمية المطلوبة من {product["name"]} غير متوفرة'}), 400
        
        # حساب السعر
        item_total = product['price'] * quantity
        total += item_total
        
        # تخصيص الأكواد
        codes = product['codes'][:quantity]
        assigned_codes.extend(codes)
        
        # تحديث المخزون
        product['stock'] -= quantity
        product['codes'] = product['codes'][quantity:]
        
        order_items.append({
            'product_name': product['name'],
            'quantity': quantity,
            'price': product['price'],
            'total': item_total,
            'codes': codes
        })
    
    # إنشاء الطلب
    order = {
        'order_ref': order_ref,
        'customer_email': data['email'],
        'customer_name': data['name'],
        'payment_method': data['payment_method'],
        'items': order_items,
        'total': total,
        'status': 'pending' if data['payment_method'] == 'bank' else 'completed',
        'created_at': datetime.now().isoformat(),
        'codes': assigned_codes
    }
    
    orders_db.append(order)
    
    # تحضير الرد
    response = {
        'order_ref': order_ref,
        'total': total,
        'status': order['status']
    }
    
    # إذا كان الدفع بنكي، نرسل معلومات البنك
    if data['payment_method'] == 'bank':
        response['bank_info'] = BANK_INFO
    else:
        # إذا كان PayPal، نرسل الأكواد مباشرة
        response['codes'] = assigned_codes
    
    return jsonify(response)

@app.route('/admin')
def admin_panel():
    """لوحة التحكم الإدارية"""
    return render_template('admin.html')

@app.route('/api/admin/login', methods=['POST'])
def admin_login():
    """تسجيل دخول المسؤول"""
    data = request.json
    
    if data.get('username') == ADMIN_USERNAME and data.get('password') == ADMIN_PASSWORD:
        session['admin'] = True
        return jsonify({'success': True})
    
    return jsonify({'error': 'اسم المستخدم أو كلمة المرور غير صحيحة'}), 401

@app.route('/api/admin/orders', methods=['GET'])
def get_orders():
    """الحصول على جميع الطلبات"""
    if not session.get('admin'):
        return jsonify({'error': 'غير مصرح'}), 403
    
    return jsonify(orders_db)

@app.route('/api/admin/products', methods=['GET'])
def admin_get_products():
    """الحصول على جميع المنتجات مع الأكواد"""
    if not session.get('admin'):
        return jsonify({'error': 'غير مصرح'}), 403
    
    return jsonify(products_db)

@app.route('/api/admin/order/<order_ref>/confirm', methods=['POST'])
def confirm_order(order_ref):
    """تأكيد دفع طلب (للتحويل البنكي)"""
    if not session.get('admin'):
        return jsonify({'error': 'غير مصرح'}), 403
    
    order = next((o for o in orders_db if o['order_ref'] == order_ref), None)
    if not order:
        return jsonify({'error': 'الطلب غير موجود'}), 404
    
    order['status'] = 'completed'
    return jsonify({'success': True})

@app.route('/api/admin/stats', methods=['GET'])
def get_stats():
    """إحصائيات المتجر"""
    if not session.get('admin'):
        return jsonify({'error': 'غير مصرح'}), 403
    
    total_products = len(products_db)
    total_orders = len(orders_db)
    total_revenue = sum(o['total'] for o in orders_db if o['status'] == 'completed')
    pending_orders = len([o for o in orders_db if o['status'] == 'pending'])
    
    return jsonify({
        'total_products': total_products,
        'total_orders': total_orders,
        'total_revenue': total_revenue,
        'pending_orders': pending_orders
    })

if __name__ == '__main__':
    # للتطوير المحلي
    app.run(debug=True, host='0.0.0.0', port=5000)