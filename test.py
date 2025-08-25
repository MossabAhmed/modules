import tkinter as tk
from tkinter import ttk, messagebox, scrolledtext, filedialog
import sqlite3
import datetime
import os
import webbrowser
import csv
import calendar
import tempfile
from PIL import Image, ImageTk, ImageGrab
import locale
import arabic_reshaper
from bidi.algorithm import get_display

# إضافة المكتبات الجديدة
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas
from reportlab.lib.units import inch
from reportlab.platypus import Table, TableStyle
from reportlab.lib import colors
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

# تهيئة المحلية للغة العربية
locale.setlocale(locale.LC_ALL, 'ar_AE.UTF-8')

# تسجيل الخط العربي
try:
    pdfmetrics.registerFont(TTFont('Arabic-Bold', 'arial.ttf'))
except:
    pass

class AdvancedWoodFactoryApp:
    STARTING_INVOICE_NUMBER = 1  # رقم بداية الفواتير
    STARTING_PRODUCT_NUMBER = 1  # رقم بداية المنتجات
    STARTING_CUSTOMER_NUMBER = 1  # رقم بداية العملاء
    STARTING_SUPPLIER_NUMBER = 1  # رقم بداية الموردين

    def __init__(self, root):
        self.root = root
        self.root.title("نظام إدارة مصنع الخشب")
        self.root.geometry("1200x800")
        self.root.configure(bg="#f0f5ff")
        
        # إنشاء قاعدة البيانات والجداول
        self.create_database()
        
        # إنشاء شريط التبويبات
        self.notebook = ttk.Notebook(root)
        self.notebook.pack(fill='both', expand=True, padx=15, pady=15)
        
        # إنشاء التبويبات
        self.create_customer_tab()
        self.create_supplier_tab()
        self.create_product_tab()
        self.create_invoice_tab()
        self.create_view_invoices_tab()
        self.create_reports_tab()
        self.create_sales_report_tab()
        self.notebook.select(self.invoice_tab)

        self.customer_id_map = {}
        self.product_id_map = {}
        self.supplier_id_map = {}
        self.apply_styles()
        
        # تحديث القوائم
        self.update_customer_list()
        self.update_product_list()
        self.update_supplier_list()
        self.update_invoice_list()
        self.update_sales_customer_dropdown()
        # شريط الحالة
        self.status_bar = tk.Label(root, text="جاهز", bd=1, relief=tk.SUNKEN, anchor=tk.W, 
                                 bg="#4e73df", fg="white", font=("Arial", 12))
        self.status_bar.pack(side=tk.BOTTOM, fill=tk.X)
        
        self.editing_customer_id = None
        self.editing_product_id = None
        self.editing_supplier_id = None 

        # تحميل شعار الشركة بصيغة JPG
        self.logo_path = "logo.jpg"
        self.logo_image = None
        self.logo_width = 60
        self.logo_height = 60
        
        try:
            if os.path.exists(self.logo_path):
                # تحميل الصورة وتغيير حجمها
                pil_image = Image.open(self.logo_path)
                # تغيير حجم الصورة
                pil_image = pil_image.resize((self.logo_width, self.logo_height), Image.LANCZOS)
                self.logo_image = ImageTk.PhotoImage(pil_image)
        except Exception as e:
            print(f"فشل تحميل الشعار: {str(e)}")
        
    def apply_styles(self):
        style = ttk.Style()
        style.theme_use("clam")
        style.configure("TNotebook", background="#e9ecef")
        style.configure("TNotebook.Tab", background="#e9ecef", padding=[10, 5], font=("Arial", 12, "bold"))
        style.map("TNotebook.Tab", background=[("selected", "#4e73df")], foreground=[("selected", "white")])
        style.configure("Treeview", font=("Arial", 14), rowheight=30)
        style.configure("Treeview.Heading", font=("Arial", 14, "bold"))
        style.configure("TFrame", background="#f8f9fa")
        style.configure("TLabelFrame", background="#f8f9fa", font=("Arial", 14, "bold"))
        style.configure("TLabelFrame.Label", background="#f8f9fa", foreground="#2e59d9", font=("Arial", 14, "bold"))
        style.configure("TButton", font=("Arial", 12))
    
    def create_database(self):
        conn = sqlite3.connect('wood_factory.db')
        cursor = conn.cursor()
        
        # جدول الموردين الجديد
        cursor.execute('''
        CREATE TABLE IF NOT EXISTS suppliers (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE,
            phone TEXT DEFAULT 'لا يوجد',
            address TEXT DEFAULT 'لا يوجد'
        )''')
        
        # جدول المنتجات
        cursor.execute('''
        CREATE TABLE IF NOT EXISTS products (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE,
            unit TEXT NOT NULL,
            quantity REAL NOT NULL,
            available REAL NOT NULL,
            purchase_price REAL NOT NULL,
            supplier_id INTEGER,
            FOREIGN KEY (supplier_id) REFERENCES suppliers(id)
        )''')

        
        # جدول العملاء
        cursor.execute('''
        CREATE TABLE IF NOT EXISTS customers (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE,
            phone TEXT DEFAULT 'لا يوجد',
            address TEXT DEFAULT 'لا يوجد'
        )''')
        
        # جدول الفواتير
        cursor.execute('''
        CREATE TABLE IF NOT EXISTS invoices (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            customer_id INTEGER NOT NULL,
            date TEXT NOT NULL,
            total REAL NOT NULL,
            paid REAL NOT NULL DEFAULT 0.0,
            remaining REAL NOT NULL DEFAULT 0.0,
            invoice_status TEXT DEFAULT 'غير خالص',
            payment_method TEXT DEFAULT 'نقدًا',
            notes TEXT DEFAULT 'لا يوجد',
            FOREIGN KEY (customer_id) REFERENCES customers(id)
        )''')

        
        # جدول تفاصيل الفاتورة
        cursor.execute('''
        CREATE TABLE IF NOT EXISTS invoice_details (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            invoice_id INTEGER NOT NULL,
            product_id INTEGER NOT NULL,
            unit TEXT NOT NULL,
            quantity REAL NOT NULL,
            price REAL NOT NULL,
            total REAL NOT NULL,
            FOREIGN KEY (invoice_id) REFERENCES invoices(id),
            FOREIGN KEY (product_id) REFERENCES products(id)
        )''')
        
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_customers_name ON customers(name)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_products_name ON products(name)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_invoices_date ON invoices(date)')

        
        conn.close()
    
    def validate_multilingual(self, value):
        """دالة التحقق من صحة المدخلات متعددة اللغات"""
        try:
            return True
        except:
            return False

    def create_supplier_tab(self):
        """إنشاء تبويب إدارة الموردين"""
        self.supplier_tab = ttk.Frame(self.notebook)
        self.notebook.add(self.supplier_tab, text='إدارة الموردين')

        # إطار بيانات المورد
        title_frame = ttk.LabelFrame(self.supplier_tab, text="بيانات المورد")
        title_frame.pack(fill='x', padx=15, pady=10)
        
        fields_frame = ttk.Frame(title_frame)
        fields_frame.pack(fill='x', padx=10, pady=10)
        
        # تسجيل دالة التحقق
        vcmd = (self.root.register(self.validate_multilingual), '%P')
        
        tk.Label(fields_frame, text=": اسم المورد", font=("Arial", 14, "bold")).pack(side='right', padx=5, pady=5)
        self.supplier_name = tk.Entry(fields_frame, font=("Arial", 14), width=30, validate="key", validatecommand=vcmd, justify='right')
        self.supplier_name.pack(side='right', padx=5, pady=5)

        tk.Label(fields_frame, text=": رقم الهاتف", font=("Arial", 14, "bold")).pack(side='right', padx=5, pady=5)
        self.supplier_phone = tk.Entry(fields_frame, font=("Arial", 14), width=20, validate="key", validatecommand=vcmd, justify='right')
        self.supplier_phone.pack(side='right', padx=5, pady=5)

        tk.Label(fields_frame, text=": العنوان", font=("Arial", 14, "bold")).pack(side='right', padx=5, pady=5)
        self.supplier_address = tk.Entry(fields_frame, font=("Arial", 14), width=30, validate="key", validatecommand=vcmd, justify='right')
        self.supplier_address.pack(side='right', padx=5, pady=5)

        # أزرار المورد
        btn_frame = ttk.Frame(title_frame)
        btn_frame.pack(fill='x', padx=10, pady=5)
        
        add_btn = tk.Button(btn_frame, text="إضافة مورد", font=("Arial", 14, "bold"), 
                           bg="#4CAF50", fg="white", padx=10, command=self.add_supplier)
        add_btn.pack(side='right', padx=5, pady=5)

        update_btn = tk.Button(btn_frame, text="تحديث المورد", font=("Arial", 14, "bold"),
                             bg="#2196F3", fg="white", padx=10, command=self.update_supplier)
        update_btn.pack(side='right', padx=5, pady=5)

        delete_btn = tk.Button(btn_frame, text="حذف المحدد", font=("Arial", 14, "bold"),
                             bg="#f44336", fg="white", padx=10, command=self.delete_supplier)
        delete_btn.pack(side='right', padx=5, pady=5)

        clear_btn = tk.Button(btn_frame, text="مسح الحقول", font=("Arial", 14, "bold"),
                            bg="#FF9800", fg="white", padx=10, command=self.clear_supplier_fields)
        clear_btn.pack(side='right', padx=5, pady=5)

        # إطار البحث
        search_frame = ttk.Frame(self.supplier_tab)
        search_frame.pack(fill='x', padx=15, pady=5)

        tk.Label(search_frame, text=": بحث", font=("Arial", 14, "bold")).pack(side='right', padx=5)
        self.supplier_search = tk.Entry(search_frame, font=("Arial", 14), width=30, validate="key", validatecommand=vcmd)
        self.supplier_search.pack(side='right', padx=5)
        self.supplier_search.bind('<KeyRelease>', self.filter_suppliers)
        
        # إطار عرض الموردين
        list_frame = ttk.LabelFrame(self.supplier_tab, text="قائمة الموردين")
        list_frame.pack(fill='both', expand=True, padx=15, pady=10)
        
        # شجرة الموردين
        columns = ( "address", "phone", "name", "id")
        self.supplier_tree = ttk.Treeview(list_frame, columns=columns, show="headings", height=10)
        
        self.supplier_tree.heading("id", text="رقم المورد")
        self.supplier_tree.heading("name", text="الاسم")
        self.supplier_tree.heading("phone", text="الهاتف")
        self.supplier_tree.heading("address", text="العنوان")
        
        self.supplier_tree.column("id", width=100, anchor='center')
        self.supplier_tree.column("name", width=200)
        self.supplier_tree.column("phone", width=150)
        self.supplier_tree.column("address", width=300)
        
        scrollbar = ttk.Scrollbar(list_frame, orient="vertical", command=self.supplier_tree.yview)
        self.supplier_tree.configure(yscrollcommand=scrollbar.set)
        
        self.supplier_tree.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        
        # ربط حدث النقر المزدوج للتعديل
        self.supplier_tree.bind("<Double-1>", self.edit_supplier)

    def create_customer_tab(self):
        self.customer_tab = ttk.Frame(self.notebook)
        self.notebook.add(self.customer_tab, text='إدارة العملاء')

        # إطار بيانات العميل
        title_frame = ttk.LabelFrame(self.customer_tab, text="بيانات العميل")
        title_frame.pack(fill='x', padx=15, pady=10)
        
        fields_frame = ttk.Frame(title_frame)
        fields_frame.pack(fill='x', padx=10, pady=10)
        
        # تسجيل دالة التحقق
        vcmd = (self.root.register(self.validate_multilingual), '%P')
        
        tk.Label(fields_frame, text=": اسم العميل", font=("Arial", 14, "bold")).pack(side='right', padx=5, pady=5)
        self.customer_name = tk.Entry(fields_frame, font=("Arial", 14), width=30, validate="key", validatecommand=vcmd, justify='right')
        self.customer_name.pack(side='right', padx=5, pady=5)

        tk.Label(fields_frame, text=": رقم الهاتف", font=("Arial", 14, "bold")).pack(side='right', padx=5, pady=5)
        self.customer_phone = tk.Entry(fields_frame, font=("Arial", 14), width=30, validate="key", validatecommand=vcmd, justify='right')
        self.customer_phone.pack(side='right', padx=5, pady=5)

        tk.Label(fields_frame, text=": العنوان", font=("Arial", 14, "bold")).pack(side='right', padx=5, pady=5)
        self.customer_address = tk.Entry(fields_frame, font=("Arial", 14), width=30, validate="key", validatecommand=vcmd, justify='right')
        self.customer_address.pack(side='right', padx=5, pady=5)

        # أزرار العميل
        btn_frame = ttk.Frame(title_frame)
        btn_frame.pack(fill='x', padx=10, pady=5)
        
        add_btn = tk.Button(btn_frame, text="إضافة عميل", font=("Arial", 14, "bold"), 
                           bg="#4CAF50", fg="white", padx=10, command=self.add_customer)
        add_btn.pack(side='right', padx=5, pady=5)

        update_btn = tk.Button(btn_frame, text="تحديث العميل", font=("Arial", 14, "bold"),
                             bg="#2196F3", fg="white", padx=10, command=self.update_customer)
        update_btn.pack(side='right', padx=5, pady=5)

        delete_btn = tk.Button(btn_frame, text="حذف المحدد", font=("Arial", 14, "bold"),
                             bg="#f44336", fg="white", padx=10, command=self.delete_customer)
        delete_btn.pack(side='right', padx=5, pady=5)

        clear_btn = tk.Button(btn_frame, text="مسح الحقول", font=("Arial", 14, "bold"),
                            bg="#FF9800", fg="white", padx=10, command=self.clear_customer_fields)
        clear_btn.pack(side='right', padx=5, pady=5)

        # إطار البحث
        search_frame = ttk.Frame(self.customer_tab)
        search_frame.pack(fill='x', padx=15, pady=5)

        tk.Label(search_frame, text=": بحث", font=("Arial", 14, "bold")).pack(side='right', padx=5)
        self.customer_search = tk.Entry(search_frame, font=("Arial", 14), width=30, validate="key", validatecommand=vcmd)
        self.customer_search.pack(side='right', padx=5)
        self.customer_search.bind('<KeyRelease>', self.filter_customers)
        
        # إطار عرض العملاء
        list_frame = ttk.LabelFrame(self.customer_tab, text="قائمة العملاء")
        list_frame.pack(fill='both', expand=True, padx=15, pady=10)
        
        # شجرة العملاء
        columns = ( "address", "phone", "name", "id")
        self.customer_tree = ttk.Treeview(list_frame, columns=columns, show="headings", height=10)
        
        self.customer_tree.heading("id", text="رقم العميل")
        self.customer_tree.heading("name", text="الاسم")
        self.customer_tree.heading("phone", text="الهاتف")
        self.customer_tree.heading("address", text="العنوان")
        
        self.customer_tree.column("id", width=100, anchor='center')
        self.customer_tree.column("name", width=200)
        self.customer_tree.column("phone", width=150)
        self.customer_tree.column("address", width=300)
        
        scrollbar = ttk.Scrollbar(list_frame, orient="vertical", command=self.customer_tree.yview)
        self.customer_tree.configure(yscrollcommand=scrollbar.set)
        
        self.customer_tree.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        
        # ربط حدث النقر المزدوج للتعديل
        self.customer_tree.bind("<Double-1>", self.edit_customer)

    def create_product_tab(self):
        self.product_tab = ttk.Frame(self.notebook)
        self.notebook.add(self.product_tab, text='المخزن')
        
        # إطار المخزن
        title_frame = ttk.LabelFrame(self.product_tab, text="بيانات الصنف")
        title_frame.pack(fill='x', padx=10, pady=10)
        
        fields_frame = ttk.Frame(title_frame)
        fields_frame.pack(fill='x', padx=10, pady=10)
        
        # تسجيل دالة التحقق
        vcmd = (self.root.register(self.validate_multilingual), '%P')
        tk.Label(fields_frame, text="الصنف:", font=("Arial", 14, "bold")).grid(row=0, column=0, padx=5, pady=5, sticky='e')
        self.product_name = tk.Entry(fields_frame, font=("Arial", 14), width=30, validate="key", validatecommand=vcmd, justify='right')
        self.product_name.grid(row=0, column=1, padx=5, pady=5)

        tk.Label(fields_frame, text="وحدة القياس:", font=("Arial", 14, "bold")).grid(row=1, column=0, padx=5, pady=5, sticky='e')
        self.product_unit = ttk.Combobox(fields_frame, font=("Arial", 14), width=28, state="readonly")
        self.product_unit['values'] = ('متر مكعب', 'قطعة')
        self.product_unit.grid(row=1, column=1, padx=5, pady=5)
        self.product_unit.current(0)

        tk.Label(fields_frame, text="الكمية الأساسية:", font=("Arial", 14, "bold")).grid(row=2, column=0, padx=5, pady=5, sticky='e')
        self.product_quantity = tk.Spinbox(fields_frame, from_=0, to=100, increment=1, font=("Arial", 14), width=30, validate="key", validatecommand=vcmd, justify='right')
        self.product_quantity.grid(row=2, column=1, padx=5, pady=5)

        tk.Label(fields_frame, text="الكمية المتوفرة:", font=("Arial", 14, "bold")).grid(row=3, column=0, padx=5, pady=5, sticky='e')
        self.product_available = tk.Spinbox(fields_frame, from_=0, to=100, increment=1, font=("Arial", 14), width=30, validate="key", validatecommand=vcmd, justify='right')
        self.product_available.grid(row=3, column=1, padx=5, pady=5)

        tk.Label(fields_frame, text="سعر الشراء:", font=("Arial", 14, "bold")).grid(row=4, column=0, padx=5, pady=5, sticky='e')
        self.product_price = tk.Entry(fields_frame, font=("Arial", 14), width=30, validate="key", validatecommand=vcmd, justify='right')
        self.product_price.grid(row=4, column=1, padx=5, pady=5)

        tk.Label(fields_frame, text="المورد:", font=("Arial", 14, "bold")).grid(row=5, column=0, padx=5, pady=5, sticky='e')
        self.product_supplier = ttk.Combobox(fields_frame, font=("Arial", 14), width=28, state="readonly")
        self.product_supplier.grid(row=5, column=1, padx=5, pady=5)
        
        # أزرار المنتج
        btn_frame = ttk.Frame(title_frame)
        btn_frame.pack(fill='x', padx=10, pady=5)
        
        add_btn = tk.Button(btn_frame, text="إضافة صنف", font=("Arial", 14, "bold"), 
                           bg="#2196F3", fg="white", padx=10, command=self.add_product)
        add_btn.grid(row=0, column=0, padx=5, pady=5)

        update_btn = tk.Button(btn_frame, text="تحديث الصنف", font=("Arial", 14, "bold"), 
                             bg="#4CAF50", fg="white", padx=10, command=self.update_product)
        update_btn.grid(row=0, column=1, padx=5, pady=5)

        delete_btn = tk.Button(btn_frame, text="حذف المحدد", font=("Arial", 14, "bold"), 
                             bg="#f44336", fg="white", padx=10, command=self.delete_product)
        delete_btn.grid(row=0, column=2, padx=5, pady=5)

        clear_btn = tk.Button(btn_frame, text="مسح الحقول", font=("Arial", 14, "bold"), 
                            bg="#FF9800", fg="white", padx=10, command=self.clear_product_fields)
        clear_btn.grid(row=0, column=3, padx=5, pady=5)
        
        # إطار البحث
        search_frame = ttk.Frame(self.product_tab)
        search_frame.pack(fill='x', padx=15, pady=5)

        tk.Label(search_frame, text="بحث الصنف:", font=("Arial", 14, "bold")).pack(side='left', padx=5)
        self.product_search = tk.Entry(search_frame, font=("Arial", 14), width=30, validate="key", validatecommand=vcmd)
        self.product_search.pack(side='left', padx=5)
        self.product_search.bind('<KeyRelease>', self.filter_products)

        tk.Label(search_frame, text="بحث المورد:", font=("Arial", 14, "bold")).pack(side='left', padx=5)
        self.supplier_in_search = tk.Entry(search_frame, font=("Arial", 14), width=30, validate="key", validatecommand=vcmd)
        self.supplier_in_search.pack(side='left', padx=5)
        self.supplier_in_search.bind('<KeyRelease>', self.filter_suppliers_in)

        # إطار عرض الصنف
        list_frame = ttk.LabelFrame(self.product_tab, text="قائمة الاصناف")
        list_frame.pack(fill='both', expand=True, padx=15, pady=10)
        
        # شجرة الاصناف
        columns = ("id", "name", "unit", "quantity", "available", "purchase_price", "supplier")
        self.product_tree = ttk.Treeview(list_frame, columns=columns, show="headings", height=10)

        self.product_tree.heading("id", text="رقم الصنف")
        self.product_tree.heading("name", text="الصنف")
        self.product_tree.heading("unit", text="وحدة القياس")
        self.product_tree.heading("quantity", text="الكمية الأساسية")
        self.product_tree.heading("available", text="المتوفرة")
        self.product_tree.heading("purchase_price", text="سعر الشراء")
        self.product_tree.heading("supplier", text="المورد")
        
        self.product_tree.column("id", width=100, anchor='center')
        self.product_tree.column("name", width=200)
        self.product_tree.column("unit", width=150, anchor='center')
        self.product_tree.column("quantity", width=100, anchor='center')
        self.product_tree.column("available", width=100, anchor='center')
        self.product_tree.column("purchase_price", width=150, anchor='center')
        self.product_tree.column("supplier", width=200)
        
        scrollbar = ttk.Scrollbar(list_frame, orient="vertical", command=self.product_tree.yview)
        self.product_tree.configure(yscrollcommand=scrollbar.set)
        
        self.product_tree.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        
        # ربط حدث النقر المزدوج للتعديل
        self.product_tree.bind("<Double-1>", self.edit_product)
        # تحديث قائمة الموردين في Combobox
        self.update_supplier_combobox()
    
    def update_supplier_combobox(self):
        """تحديث قائمة الموردين في Combobox"""
        conn = sqlite3.connect('wood_factory.db')
        cursor = conn.cursor()
        cursor.execute("SELECT id, name FROM suppliers")
        suppliers = cursor.fetchall()
        conn.close()
        
        supplier_names = [s[1] for s in suppliers]
        self.product_supplier['values'] = supplier_names
        self.supplier_id_map = {s[1]: s[0] for s in suppliers}
        
        if supplier_names:
            self.product_supplier.current(0)

    
    def create_invoice_tab(self):
        self.invoice_tab = ttk.Frame(self.notebook)
        self.notebook.add(self.invoice_tab, text='إنشاء فاتورة')
        
        # إطار بيانات الفاتورة - تصميم جديد
        info_frame = ttk.LabelFrame(self.invoice_tab, text="بيانات الفاتورة")
        info_frame.pack(fill='x', padx=15, pady=10)
        
        # إطار العميل والتاريخ
        customer_date_frame = ttk.Frame(info_frame)
        customer_date_frame.pack(fill='x', padx=10, pady=5)
        
        # إطار البحث عن العميل
        search_frame = ttk.Frame(customer_date_frame)
        search_frame.pack(fill='x', pady=5)
        
        # تسجيل دالة التحقق
        vcmd = (self.root.register(self.validate_multilingual), '%P')
        
        tk.Label(search_frame, text=": بحث العميل", font=("Arial", 14, "bold")).pack(side='right', padx=5)
        self.customer_invoice_search = tk.Entry(search_frame, font=("Arial", 14, "bold"), width=30, validate="key", validatecommand=vcmd, justify='right')
        self.customer_invoice_search.pack(side='right', padx=5, pady=5)
        self.customer_invoice_search.bind('<KeyRelease>', self.filter_customer_dropdown)
        
        # اختيار العميل والتاريخ
        customer_frame = ttk.Frame(customer_date_frame)
        customer_frame.pack(fill='x', pady=5)

        tk.Label(customer_frame, text=": العميل", font=("Arial", 14, "bold")).pack(side='right', padx=5)
        self.customer_var = tk.StringVar()
        self.customer_dropdown = ttk.Combobox(customer_frame, textvariable=self.customer_var, 
                                    font=("Arial", 14, "bold"), width=35, state="normal", justify='right')
        self.customer_dropdown.pack(side='right', padx=5, pady=5)

        # زر إضافة عميل جديد
        add_customer_btn = tk.Button(customer_frame, text="إضافة عميل جديد", font=("Arial", 14, "bold"),
                                    bg="#4CAF50", fg="white", command=self.add_new_customer_from_invoice)
        add_customer_btn.pack(side='right', padx=5, pady=5)

        tk.Label(customer_frame, text=": التاريخ", font=("Arial", 14, "bold")).pack(side='right', padx=5, pady=5)
        today = datetime.datetime.now().strftime("%Y-%m-%d")
        self.invoice_date = tk.Label(customer_frame, text=today, font=("Arial", 14))
        self.invoice_date.pack(side='right', padx=5, pady=5)
        
        # جعل الأعمدة قابلة للتوسع
        customer_frame.columnconfigure(1, weight=1)
        
        # إضافة منتجات للفاتورة - تصميم جديد
        products_frame = ttk.LabelFrame(self.invoice_tab, text="إضافة منتجات")
        products_frame.pack(fill='x', padx=15, pady=10)
        
        # إطار البحث عن المنتج
        product_search_frame = ttk.Frame(products_frame)
        product_search_frame.pack(fill='x', padx=10, pady=5)

        tk.Label(product_search_frame, text=": بحث الصنف", font=("Arial", 14, "bold")).pack(side='right', padx=5)
        self.product_invoice_search = tk.Entry(product_search_frame, font=("Arial", 14, "bold"), width=25, validate="key", validatecommand=vcmd, justify='right')
        self.product_invoice_search.pack(side='right', padx=5, fill='x', expand=True)
        self.product_invoice_search.bind('<KeyRelease>', self.filter_product_dropdown)
        
        # حقول إضافة المنتجات - تصميم جديد في صف واحد
        input_frame = ttk.Frame(products_frame)
        input_frame.pack(fill='x', padx=10, pady=5)
        
        # حقل اختيار المنتج
        tk.Label(input_frame, text=": الصنف", font=("Arial", 14, "bold")).pack(side='right', padx=5, pady=5)
        self.product_var = tk.StringVar()
        self.product_dropdown = ttk.Combobox(input_frame, textvariable=self.product_var, 
                                            font=("Arial", 14), width=25, state="readonly")
        self.product_dropdown.pack(side='right', padx=5, pady=5)
        
        # حقل الكمية
        tk.Label(input_frame, text=": الكمية", font=("Arial", 14, "bold")).pack(side='right', padx=5, pady=5)
        self.quantity_var = tk.StringVar()
        self.quantity_entry = tk.Spinbox(input_frame, from_=0, to=100, increment=1, textvariable=self.quantity_var, 
                                    font=("Arial", 14), width=8, validate="key", validatecommand=vcmd, justify='right')
        self.quantity_entry.pack(side='right', padx=5, pady=5)
        
        # حقل السعر
        tk.Label(input_frame, text=": سعر الوحدة", font=("Arial", 14, "bold")).pack(side='right', padx=5, pady=5)
        self.unit_price_var = tk.StringVar()
        self.unit_price_entry = tk.Entry(input_frame, textvariable=self.unit_price_var, 
                                        font=("Arial", 14), width=8, validate="key", validatecommand=vcmd, justify='right')
        self.unit_price_entry.pack(side='right', padx=5, pady=5)

        # زر الإضافة
        add_btn = tk.Button(input_frame, text="إضافة إلى الفاتورة", font=("Arial", 14, "bold"), 
                        bg="#4CAF50", fg="white", padx=10, command=self.add_to_invoice)
        add_btn.pack(side='right', padx=10, pady=5)

        # جعل أعمدة البحث قابلة للتوسع
        input_frame.columnconfigure(1, weight=1)
        
        # جدول الفاتورة
        invoice_frame = ttk.LabelFrame(self.invoice_tab, text="تفاصيل الفاتورة")
        invoice_frame.pack(fill='both', expand=True, padx=15, pady=10)
        
        # شجرة الفاتورة
        columns = ("id", "total", "price", "quantity", "unit","product", "no")
        self.invoice_tree = ttk.Treeview(invoice_frame, columns=columns, show="headings", height=8)
        
        self.invoice_tree.heading("no", text="الرقم")
        self.invoice_tree.heading("product", text="الصنف")
        self.invoice_tree.heading("unit", text="الوحدة")
        self.invoice_tree.heading("quantity", text="الكمية")
        self.invoice_tree.heading("price", text="السعر")
        self.invoice_tree.heading("total", text="الإجمالي")
        self.invoice_tree.heading("id", text="")
        
        self.invoice_tree.column("no", width=50, anchor='center')
        self.invoice_tree.column("product", width=250)
        self.invoice_tree.column("unit", width=100, anchor='center')
        self.invoice_tree.column("quantity", width=100, anchor='center')
        self.invoice_tree.column("price", width=100, anchor='center')
        self.invoice_tree.column("total", width=150, anchor='center')
        self.invoice_tree.column("id", width=0, stretch=tk.NO)
        
        scrollbar = ttk.Scrollbar(invoice_frame, orient="vertical", command=self.invoice_tree.yview)
        self.invoice_tree.configure(yscrollcommand=scrollbar.set)
        
        self.invoice_tree.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        
        # زر حذف عنصر من الفاتورة
        delete_item_btn = tk.Button(invoice_frame, text="حذف العنصر المحدد", font=("Arial", 14, "bold"), 
                                bg="#f44336", fg="white", command=self.delete_invoice_item)
        delete_item_btn.pack(side="bottom", pady=5)
        
        # إجمالي الفاتورة
        total_frame = ttk.Frame(self.invoice_tab)
        total_frame.pack(fill='x', padx=15, pady=5)
        
        tk.Label(total_frame, text="إجمالي الفاتورة:", font=("Arial", 14, "bold")).pack(side='left', padx=5)
        self.invoice_total = tk.Label(total_frame, text="0.00", font=("Arial", 14, "bold"), fg="red")
        self.invoice_total.pack(side='left', padx=5)
        
        # إطار المدفوع والباقي
        payment_frame = ttk.Frame(self.invoice_tab)
        payment_frame.pack(fill='x', padx=15, pady=5)

        tk.Label(payment_frame, text="المدفوع:", font=("Arial", 14, "bold")).grid(row=0, column=0, padx=5, pady=5, sticky='e')
        self.paid_var = tk.StringVar()
        self.paid_entry = tk.Entry(payment_frame, textvariable=self.paid_var, font=("Arial", 14), width=15, validate="key", validatecommand=vcmd)
        self.paid_entry.grid(row=0, column=1, padx=5, pady=5)
        self.paid_entry.bind('<KeyRelease>', self.calculate_remaining)

        tk.Label(payment_frame, text="الباقي:", font=("Arial", 14, "bold")).grid(row=0, column=2, padx=5, pady=5, sticky='e')
        self.remaining_var = tk.StringVar()
        self.remaining_var.set("0.00")
        self.remaining_label = tk.Label(payment_frame, textvariable=self.remaining_var, font=("Arial", 14))
        self.remaining_label.grid(row=0, column=3, padx=5, pady=5, sticky='w')

        tk.Label(payment_frame, text="الإجمالي بالحروف:", font=("Arial", 14, "bold")).grid(row=0, column=4, padx=5, pady=5, sticky='e')
        self.total_words_var = tk.StringVar()
        self.total_words_label = tk.Label(payment_frame, textvariable=self.total_words_var, font=("Arial", 14), wraplength=400)
        self.total_words_label.grid(row=0, column=5, padx=5, pady=5, sticky='w')
        
        payment_method_frame = ttk.Frame(self.invoice_tab)
        payment_method_frame.pack(fill='x', padx=15, pady=5)

        tk.Label(payment_method_frame, text="نوع المعاملة:", font=("Arial", 14, "bold")).grid(row=0, column=0, padx=5, pady=5, sticky='e')
        self.payment_method_var = tk.StringVar()
        self.payment_method = ttk.Combobox(payment_method_frame, textvariable=self.payment_method_var, 
                                        font=("Arial", 14), width=15, state="readonly")
        self.payment_method['values'] = ('نقدًا', 'شيك مصدق', 'بطاقة مصرفية', 'تحويل مصرفي')
        self.payment_method.grid(row=0, column=1, padx=5, pady=5)
        self.payment_method.current(0)

        # إضافة حقل الملاحظات
        tk.Label(payment_method_frame, text="الملاحظات:", font=("Arial", 14, "bold")).grid(row=0, column=2, padx=5, pady=5, sticky='e')
        self.notes_var = tk.StringVar()
        self.notes_entry = tk.Entry(payment_method_frame, textvariable=self.notes_var, font=("Arial", 14), width=70, validatecommand=vcmd, justify='right')
        self.notes_entry.grid(row=0, column=3, padx=5, pady=5)

        # أزرار التحكم
        btn_frame = ttk.Frame(self.invoice_tab)
        btn_frame.pack(fill='x', padx=15, pady=10)
        
        save_btn = tk.Button(btn_frame, text="حفظ الفاتورة", font=("Arial", 14, "bold"), 
                        bg="#4CAF50", fg="white", padx=15, command=self.save_invoice)
        save_btn.pack(side='right', padx=10)

        print_btn = tk.Button(btn_frame, text="عرض الفاتورة", font=("Arial", 14, "bold"), 
                            bg="#36b9cc", fg="white", padx=15, command=self.print_current_invoice)
        print_btn.pack(side='right', padx=10)

        clear_btn = tk.Button(btn_frame, text="مسح الفاتورة", font=("Arial", 14, "bold"), 
                            bg="#f44336", fg="white", padx=15, command=self.clear_invoice)
        clear_btn.pack(side='right', padx=10)
        
        # تهيئة متغيرات الفاتورة
        self.invoice_items = []
        self.total_amount = 0.0
        self.item_counter = 1
        
        # تحديث القوائم المنسدلة
        self.update_customer_dropdown()
        self.update_product_dropdown()
        
    def add_new_customer_from_invoice(self):
        """إضافة عميل جديد مباشرة من تبويب الفواتير"""
        customer_name = self.customer_dropdown.get().strip()
        
        if not customer_name:
            messagebox.showerror("خطأ", "يرجى إدخال اسم العميل أولاً")
            return
        
        # التحقق من وجود العميل
        if customer_name in self.customer_id_map:
            messagebox.showinfo("معلومات", "العميل موجود بالفعل في النظام")
            self.customer_var.set(customer_name)
            return
        
        # إضافة العميل إلى قاعدة البيانات
        try:
            conn = sqlite3.connect('wood_factory.db')
            cursor = conn.cursor()
            next_id = self.get_next_customer_number()
            cursor.execute("INSERT INTO customers (id, name) VALUES (?, ?)", (next_id, customer_name))
            conn.commit()
            
            # تحديث قائمة العملاء
            self.update_customer_list()
            self.update_sales_customer_dropdown()
            self.update_customer_dropdown()

            
            # تحديد العميل المضاف حديثاً
            self.customer_var.set(customer_name)
            messagebox.showinfo("نجاح", f"تم إضافة العميل {customer_name} بنجاح")
            self.status_bar.config(text=f"تم إضافة عميل جديد: {customer_name}")
        except sqlite3.IntegrityError:
            messagebox.showerror("خطأ", "العميل موجود مسبقاً")
        except Exception as e:
            messagebox.showerror("خطأ", f"فشل في إضافة العميل: {str(e)}")
        finally:
            conn.close()

    def filter_customer_dropdown(self, event=None):
        search_text = self.customer_invoice_search.get().lower()
        conn = sqlite3.connect('wood_factory.db')
        cursor = conn.cursor()
        cursor.execute("SELECT id, name FROM customers WHERE name LIKE ?", (f'%{search_text}%',))
        customers = cursor.fetchall()
        conn.close()
        
        filtered_customers = [
            c[1] for c in customers
        ]
        
        self.customer_dropdown['values'] = filtered_customers
        if filtered_customers:
            self.customer_dropdown.current(0)

    def filter_product_dropdown(self, event=None):
        search_text = self.product_invoice_search.get().lower()
        conn = sqlite3.connect('wood_factory.db')
        cursor = conn.cursor()
        cursor.execute("SELECT id, name FROM products WHERE name LIKE ?", (f'%{search_text}%',))
        products = cursor.fetchall()
        conn.close()
        
        filtered_products = [
            p[1] for p in products
        ]
        
        self.product_dropdown['values'] = filtered_products
        if filtered_products:
            self.product_dropdown.current(0)

    def update_customer_dropdown(self):
        conn = sqlite3.connect('wood_factory.db')
        cursor = conn.cursor()
        cursor.execute("SELECT id, name FROM customers")
        customers = cursor.fetchall()
        conn.close()
        
        customer_names = [c[1] for c in customers]
        self.customer_dropdown['values'] = customer_names
        
        self.customer_id_map = {c[1]: c[0] for c in customers}
        
        if customer_names:
            self.customer_dropdown.current(0)

    def update_product_dropdown(self):
        conn = sqlite3.connect('wood_factory.db')
        cursor = conn.cursor()
        cursor.execute("SELECT id, name FROM products")
        products = cursor.fetchall()
        conn.close()
        
        product_names = [p[1] for p in products]
        self.product_dropdown['values'] = product_names
        
        self.product_id_map = {p[1]: p[0] for p in products}
        
        if product_names:
            self.product_dropdown.current(0)
    
    def create_view_invoices_tab(self):
        self.view_invoices_tab = ttk.Frame(self.notebook)
        self.notebook.add(self.view_invoices_tab, text='عرض الفواتير')
        
        # إطار البحث والتصفية
        filter_frame = ttk.LabelFrame(self.view_invoices_tab, text="بحث وتصفية الفواتير")
        filter_frame.pack(fill='x', padx=15, pady=10)
        
        # حقل البحث
        tk.Label(filter_frame, text="رقم الفاتورة أو اسم العميل:", font=("Arial", 14, "bold")).grid(row=0, column=0, padx=5, pady=5, sticky='e')
        self.invoice_search = tk.Entry(filter_frame, font=("Arial", 12), width=20)
        self.invoice_search.grid(row=0, column=1, padx=5, pady=5)
        self.invoice_search.bind('<KeyRelease>', self.filter_invoices)
        
        # التصفية حسب التاريخ
        tk.Label(filter_frame, text="من تاريخ:", font=("Arial", 14, "bold")).grid(row=0, column=2, padx=5, pady=5, sticky='e')
        self.from_date = tk.Entry(filter_frame, font=("Arial", 12), width=12)
        self.from_date.grid(row=0, column=3, padx=5, pady=5)
        self.from_date.insert(0, datetime.datetime.now().replace(day=1).strftime("%Y-%m-%d"))

        tk.Label(filter_frame, text="إلى تاريخ:", font=("Arial", 14, "bold")).grid(row=0, column=4, padx=5, pady=5, sticky='e')
        self.to_date = tk.Entry(filter_frame, font=("Arial", 12), width=12)
        self.to_date.grid(row=0, column=5, padx=5, pady=5)
        self.to_date.insert(0, datetime.datetime.now().strftime("%Y-%m-%d"))

        self.invoice_status = tk.StringVar()
        status_check = ttk.Combobox(filter_frame, 
                                    font=("Arial", 14, "bold"), textvariable=self.invoice_status, state="readonly")
        status_check.grid(row=0, column=8, padx=5, pady=5)
        status_check['values'] = ("غير خالص", "خالص", "دائن", "ملغي", "لا شيء")
        status_check.current(0)

        # أزرار التصفية
        filter_btn = tk.Button(filter_frame, text="تصفية", font=("Arial", 14, "bold"), 
                             bg="#4CAF50", fg="white", command=self.filter_invoices)
        filter_btn.grid(row=0, column=6, padx=5, pady=5)

        reset_btn = tk.Button(filter_frame, text="إعادة تعيين", font=("Arial", 14, "bold"), 
                            bg="#f44336", fg="white", command=self.reset_filter)
        reset_btn.grid(row=0, column=7, padx=5, pady=5)
        
        # إطار الفواتير
        list_frame = ttk.LabelFrame(self.view_invoices_tab, text="قائمة الفواتير")
        list_frame.pack(fill='both', expand=True, padx=15, pady=10)
        
        # شجرة الفواتير - تم التعديل لإضافة عرض الحالة
        columns = ("id", "date", "customer", "total", "status")
        self.invoices_tree = ttk.Treeview(list_frame, columns=columns, show="headings", height=10)
        
        self.invoices_tree.heading("id", text="رقم الفاتورة")
        self.invoices_tree.heading("date", text="التاريخ")
        self.invoices_tree.heading("customer", text="العميل")
        self.invoices_tree.heading("total", text="الإجمالي")
        self.invoices_tree.heading("status", text="الحالة")
        
        self.invoices_tree.column("id", width=120, anchor='center')
        self.invoices_tree.column("date", width=180)
        self.invoices_tree.column("customer", width=250)
        self.invoices_tree.column("total", width=150, anchor='center')
        self.invoices_tree.column("status", width=100, anchor='center')
        
        scrollbar = ttk.Scrollbar(list_frame, orient="vertical", command=self.invoices_tree.yview)
        self.invoices_tree.configure(yscrollcommand=scrollbar.set)

        self.invoices_tree.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        
        # أزرار التحكم - تم التعديل هنا
        btn_frame = ttk.Frame(self.view_invoices_tab)
        btn_frame.pack(fill='x', padx=15, pady=5)
        
        # زر سداد الفاتورة
        pay_btn = tk.Button(btn_frame, text="سداد الفاتورة", font=("Arial", 14, "bold"), 
                             bg="#4CAF50", fg="white", padx=10, command=self.pay_invoice)
        pay_btn.pack(side='right', padx=5)
        
        print_btn = tk.Button(btn_frame, text="عرض الفاتورة المحددة", font=("Arial", 14, "bold"), 
                             bg="#36b9cc", fg="white", padx=10, command=self.print_selected_invoice)
        print_btn.pack(side='right', padx=5)
        
        # تم تغيير اسم الزر من "حذف" إلى "إلغاء الفاتورة"
        delete_btn = tk.Button(btn_frame, text="إلغاء الفاتورة", font=("Arial", 14, "bold"), 
                             bg="#f44336", fg="white", padx=10, command=self.cancel_invoice)
        delete_btn.pack(side='right', padx=5)

        export_btn = tk.Button(btn_frame, text="تصدير إلى CSV", font=("Arial", 14, "bold"), 
                             bg="#4CAF50", fg="white", padx=10, command=self.export_invoices)
        export_btn.pack(side='right', padx=5)
        
        # تفاصيل الفاتورة
        details_frame = ttk.LabelFrame(self.view_invoices_tab, text="تفاصيل الفاتورة")
        details_frame.pack(fill='both', expand=True, padx=15, pady=10)
        
        self.invoice_details = scrolledtext.ScrolledText(details_frame, font=("Arial", 14), 
                                                       height=10, state='disabled')
        self.invoices_tree.bind('<<TreeviewSelect>>', self.show_invoice_details)
        self.invoice_details.pack(fill='both', expand=True, padx=5, pady=5)

    def pay_invoice(self):
        """فتح نافذة سداد الفاتورة المحددة"""
        selected = self.invoices_tree.selection()
        if not selected:
            messagebox.showerror("خطأ", "يرجى تحديد فاتورة")
            return
            
        invoice_id = self.invoices_tree.item(selected)['values'][0]
        
        # جلب بيانات الفاتورة
        conn = sqlite3.connect('wood_factory.db')
        cursor = conn.cursor()
        cursor.execute('''SELECT invoices.id, invoices.date, customers.name, 
                        invoices.total, invoices.paid, invoices.remaining, invoices.invoice_status
                        FROM invoices JOIN customers ON invoices.customer_id = customers.id
                        WHERE invoices.id = ?''', (invoice_id,))
        invoice = cursor.fetchone()
        conn.close()
        
        if not invoice:
            messagebox.showerror("خطأ", "الفاتورة غير موجودة")
            return
            
        invoice_id, date, customer, total, paid, remaining, status = invoice
        
        # التحقق من حالة الفاتورة
        if status not in ['غير خالص', 'دائن']:
            messagebox.showinfo("معلومات", "لا يمكن سداد فاتورة خالصة أو ملغية")
            
            return
            
        # فتح نافذة السداد
        self.open_payment_window(invoice_id, date, customer, total, paid, remaining, status)

    def open_payment_window(self, invoice_id, date, customer, total, paid, remaining, status):
        """نافذة سداد الفاتورة"""
        payment_window = tk.Toplevel(self.root)
        payment_window.title(f"سداد الفاتورة رقم {invoice_id}")
        payment_window.geometry("600x600")
        payment_window.configure(bg="#f0f5ff")
        
        # إطار المعلومات
        info_frame = ttk.LabelFrame(payment_window, text="معلومات الفاتورة")
        info_frame.pack(fill='x', padx=15, pady=10)
        
        tk.Label(info_frame, text=f"رقم الفاتورة: {invoice_id}", font=("Arial", 14, "bold")).grid(row=0, column=0, sticky='w', padx=5, pady=5)
        tk.Label(info_frame, text=f"التاريخ: {date}", font=("Arial", 14, "bold")).grid(row=1, column=0, sticky='w', padx=5, pady=5)
        tk.Label(info_frame, text=f"العميل: {customer}", font=("Arial", 14, "bold")).grid(row=2, column=0, sticky='w', padx=5, pady=5)
        tk.Label(info_frame, text=f"الإجمالي: {total:.2f}", font=("Arial", 14, "bold")).grid(row=3, column=0, sticky='w', padx=5, pady=5)
        tk.Label(info_frame, text=f"المدفوع: {paid:.2f}", font=("Arial", 14, "bold")).grid(row=4, column=0, sticky='w', padx=5, pady=5)
        tk.Label(info_frame, text=f"المتبقي: {remaining:.2f}", font=("Arial", 14, "bold")).grid(row=5, column=0, sticky='w', padx=5, pady=5)
        tk.Label(info_frame, text=f"الحالة: {status}", font=("Arial", 14, "bold")).grid(row=6, column=0, sticky='w', padx=5, pady=5)

        # إطار السداد
        payment_frame = ttk.LabelFrame(payment_window, text="المبلغ المدفوع")
        payment_frame.pack(fill='x', padx=15, pady=10)

        tk.Label(payment_frame, text="المبلغ:", font=("Arial", 14, "bold")).grid(row=0, column=0, padx=5, pady=5)
        payment_amount = tk.DoubleVar()
        payment_entry = tk.Entry(payment_frame, textvariable=payment_amount, font=("Arial", 14, "bold"))
        payment_entry.grid(row=0, column=1, padx=5, pady=5)
        
        # زر التأكيد
        def confirm_payment():
            amount = payment_amount.get()
                
            new_paid = paid + amount
            if remaining > 0:
                new_remaining = remaining - amount
            else:
                new_remaining = remaining + amount
            
            # تحديد الحالة الجديدة
            if new_remaining == 0:
                new_status = 'خالص'
            elif new_remaining > 0:
                new_status = 'غير خالص'
            elif new_remaining < 0:
                new_status = 'دائن'
            
            try:
                conn = sqlite3.connect('wood_factory.db')
                cursor = conn.cursor()
                cursor.execute("UPDATE invoices SET paid = ?, remaining = ?, invoice_status = ? WHERE id = ?",
                              (new_paid, new_remaining, new_status, invoice_id))
                conn.commit()
                messagebox.showinfo("نجاح", f"تم سداد {amount:.2f} للفاتورة رقم {invoice_id}")
                payment_window.destroy()
                self.update_invoice_list()
            except Exception as e:
                messagebox.showerror("خطأ", f"فشل في السداد: {str(e)}")
                payment_window.destroy()
            finally:
                conn.close()
                
        confirm_btn = tk.Button(payment_window, text="تأكيد السداد", font=("Arial", 14, "bold"),
                               bg="#4CAF50", fg="white", command=confirm_payment)
        confirm_btn.pack(pady=20)

    
    def create_reports_tab(self):
        self.reports_tab = ttk.Frame(self.notebook)
        self.notebook.add(self.reports_tab, text='التقارير والإحصائيات')
        
        # إطار الإحصائيات
        stats_frame = ttk.LabelFrame(self.reports_tab, text="إحصائيات عامة")
        stats_frame.pack(fill='x', padx=15, pady=10)
        
        # شبكة الإحصائيات
        stats_frame.columnconfigure(0, weight=1)
        stats_frame.columnconfigure(1, weight=1)
        stats_frame.rowconfigure(0, weight=1)
        stats_frame.rowconfigure(1, weight=1)
        
        # بطاقة العملاء
        customer_frame = ttk.Frame(stats_frame, relief=tk.RAISED, borderwidth=1)
        customer_frame.grid(row=0, column=0, padx=10, pady=10, sticky='nsew')
        tk.Label(customer_frame, text="عدد العملاء", font=("Arial", 14, "bold")).pack(pady=5)
        self.customer_count = tk.Label(customer_frame, text="0", font=("Arial", 28), fg="#4e73df")
        self.customer_count.pack(pady=10)
        
        # بطاقة المنتجات
        product_frame = ttk.Frame(stats_frame, relief=tk.RAISED, borderwidth=1)
        product_frame.grid(row=0, column=1, padx=10, pady=10, sticky='nsew')
        tk.Label(product_frame, text="عدد المنتجات", font=("Arial", 14, "bold")).pack(pady=5)
        self.product_count = tk.Label(product_frame, text="0", font=("Arial", 28), fg="#1cc88a")
        self.product_count.pack(pady=10)
        
        # بطاقة المبيعات اليومية (تم التعديل من المبيعات الشهرية إلى اليومية)
        sales_frame = ttk.Frame(stats_frame, relief=tk.RAISED, borderwidth=1)
        sales_frame.grid(row=1, column=0, columnspan=2, padx=10, pady=10, sticky='nsew')
        tk.Label(sales_frame, text="إجمالي المبيعات اليومية", font=("Arial", 14, "bold")).pack(pady=5)
        self.sales_total = tk.Label(sales_frame, text="0.00", font=("Arial", 28), fg="#36b9cc")
        self.sales_total.pack(pady=10)
        
        # تحديث الإحصائيات
        self.update_stats()
        
        # إطار الرسوم البيانية
        charts_frame = ttk.LabelFrame(self.reports_tab, text="الرسوم البيانية")
        charts_frame.pack(fill='both', expand=True, padx=15, pady=10)
        
        try:
            import matplotlib.pyplot as plt
            from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
            
            # إنشاء إطارات للرسوم البيانية
            frame1 = ttk.Frame(charts_frame)
            frame1.pack(side='left', fill='both', expand=True, padx=10, pady=10)
            
            frame2 = ttk.Frame(charts_frame)
            frame2.pack(side='left', fill='both', expand=True, padx=10, pady=10)
            
            # رسم بياني للمبيعات اليومية (تم التعديل)
            fig1, ax1 = plt.subplots(figsize=(5, 4))
            
            # جلب بيانات المبيعات اليومية
            daily_sales = self.get_daily_sales_data()
            
            # تحضير البيانات للرسم البياني
            dates = list(daily_sales.keys())
            amounts = list(daily_sales.values())
            
            # رسم البيانات
            ax1.plot(dates, amounts, marker='o', color='#4e73df', linestyle='-')
            ax1.set_title('المبيعات اليومية', fontname='DejaVu Sans')
            ax1.set_ylabel('المبلغ (دينار)')
            ax1.tick_params(axis='x', rotation=45)
            ax1.grid(True, linestyle='--', alpha=0.7)
            
            canvas1 = FigureCanvasTkAgg(fig1, master=frame1)
            canvas1.draw()
            canvas1.get_tk_widget().pack(fill='both', expand=True)
            
            # رسم بياني لأفضل المنتجات مبيعاً (بقي كما هو)
            fig2, ax2 = plt.subplots(figsize=(5, 4))
            products = ['خشب زان', 'خشب سنديان', 'خشب جوز', 'خشب صنوبر']
            sales = [120, 95, 80, 65]
            ax2.pie(sales, labels=products, autopct='%1.1f%%', 
                colors=['#4e73df', '#1cc88a', '#36b9cc', '#f6c23e'])
            ax2.set_title('أفضل المنتجات مبيعاً', fontname='DejaVu Sans')
            
            canvas2 = FigureCanvasTkAgg(fig2, master=frame2)
            canvas2.draw()
            canvas2.get_tk_widget().pack(fill='both', expand=True)
        except ImportError:
            tk.Label(charts_frame, text="ملاحظة: لتشغيل الرسوم البيانية، قم بتثبيت matplotlib", 
                    font=("Arial", 14), fg="red").pack(pady=20)

    def create_sales_report_tab(self):
        self.sales_report_tab = ttk.Frame(self.notebook)
        self.notebook.add(self.sales_report_tab, text='كشف المبيعات')
        
        # إطار اختيار العميل والتاريخ
        filter_frame = ttk.LabelFrame(self.sales_report_tab, text="فلترة البيانات")
        filter_frame.pack(fill='x', padx=15, pady=10)
        
        # تسجيل دالة التحقق
        vcmd = (self.root.register(self.validate_multilingual), '%P')
        
        # اختيار العميل
        customer_frame = ttk.Frame(filter_frame)
        customer_frame.pack(fill='x', padx=10, pady=5)

        tk.Label(customer_frame, text="العميل:", font=("Arial", 14, "bold")).grid(row=0, column=0, padx=5, sticky='e')
        self.sales_customer_var = tk.StringVar()
        self.sales_customer_dropdown = ttk.Combobox(customer_frame, textvariable=self.sales_customer_var, 
                                              font=("Arial", 12), width=35, state="readonly")
        self.sales_customer_dropdown.grid(row=0, column=1, padx=5, sticky='ew')
        
        # التواريخ
        date_frame = ttk.Frame(filter_frame)
        date_frame.pack(fill='x', padx=10, pady=5)

        tk.Label(date_frame, text="من تاريخ:", font=("Arial", 14, "bold")).grid(row=0, column=0, padx=5, sticky='e')
        self.from_date_report = tk.Entry(date_frame, font=("Arial", 12), width=12)
        self.from_date_report.grid(row=0, column=1, padx=5)
        self.from_date_report.insert(0, datetime.datetime.now().replace(day=1).strftime("%Y-%m-%d"))

        tk.Label(date_frame, text="إلى تاريخ:", font=("Arial", 14, "bold")).grid(row=0, column=2, padx=5, sticky='e')
        self.to_date_report = tk.Entry(date_frame, font=("Arial", 12), width=12)
        self.to_date_report.grid(row=0, column=3, padx=5)
        self.to_date_report.insert(0, datetime.datetime.now().strftime("%Y-%m-%d"))
        
        # زر التوليد
        btn_frame = ttk.Frame(filter_frame)
        btn_frame.pack(fill='x', padx=10, pady=10)
        
        generate_btn = tk.Button(btn_frame, text="عرض التقرير", font=("Arial", 14, "bold"), 
                               bg="#4e73df", fg="white", padx=15, command=self.generate_sales_report)
        generate_btn.pack(side='right', padx=10)
        
        # زر جديد لعرض الفواتير
        show_invoices_btn = tk.Button(btn_frame, text="عرض الفواتير", font=("Arial", 14, "bold"), 
                                    bg="#36b9cc", fg="white", padx=15, command=self.show_invoices_report)
        show_invoices_btn.pack(side='right', padx=10)
        
        # إضافة زر سداد الفواتير
        pay_invoices_btn = tk.Button(btn_frame, text="سداد الفواتير", font=("Arial", 14, "bold"), 
                                bg="#4CAF50", fg="white", padx=15, command=self.open_payment_dialog)
        pay_invoices_btn.pack(side='right', padx=10)

        
        
        # إطار النتائج
        results_frame = ttk.LabelFrame(self.sales_report_tab, text="نتائج التقرير")
        results_frame.pack(fill='both', expand=True, padx=15, pady=10)
        
        # شجرة كشف المبيعات
        columns = ("notes", "balance", "credit", "debit", "date", "type", "id")
        self.sales_tree = ttk.Treeview(results_frame, columns=columns, show="headings", height=10)
        
        self.sales_tree.heading("id", text="رقم الفاتورة")
        self.sales_tree.heading("type", text="نوع العملية")
        self.sales_tree.heading("date", text="التاريخ")
        self.sales_tree.heading("debit", text="مدين")
        self.sales_tree.heading("credit", text="دائن")
        self.sales_tree.heading("balance", text="الرصيد")
        self.sales_tree.heading("notes", text="ملاحظات")
        
        self.sales_tree.column("id", width=100, anchor='center')
        self.sales_tree.column("type", width=120, anchor='center')
        self.sales_tree.column("date", width=120, anchor='center')
        self.sales_tree.column("debit", width=100, anchor='center')
        self.sales_tree.column("credit", width=100, anchor='center')
        self.sales_tree.column("balance", width=120, anchor='center')
        self.sales_tree.column("notes", width=200)
        
        scrollbar = ttk.Scrollbar(results_frame, orient="vertical", command=self.sales_tree.yview)
        self.sales_tree.configure(yscrollcommand=scrollbar.set)

        self.sales_tree.pack(side="right", fill="both", expand=True)
        scrollbar.pack(side="left", fill="y")

        # تنسيق الألوان
        self.sales_tree.tag_configure('debit', foreground='red')
        self.sales_tree.tag_configure('credit', foreground='green')
        self.sales_tree.tag_configure('positive', foreground='green')
        self.sales_tree.tag_configure('negative', foreground='red')
        
        # إطار الإجماليات
        totals_frame = ttk.Frame(results_frame)
        totals_frame.pack(fill='x', side='bottom', pady=10)
        
        tk.Label(totals_frame, text="إجمالي مدين:", font=("Arial", 12, "bold")).grid(row=0, column=0, padx=10)
        self.total_debit = tk.Label(totals_frame, text="0.00", font=("Arial", 12), fg="red")
        self.total_debit.grid(row=0, column=1, padx=10)
        
        tk.Label(totals_frame, text="إجمالي دائن:", font=("Arial", 12, "bold")).grid(row=5, column=0, padx=10)
        self.total_credit = tk.Label(totals_frame, text="0.00", font=("Arial", 12), fg="green")
        self.total_credit.grid(row=5,column=1, padx=10)

        tk.Label(totals_frame, text="صافي الرصيد:", font=("Arial", 12, "bold")).grid(row=7, column=0, padx=10)
        self.net_balance = tk.Label(totals_frame, text="0.00", font=("Arial", 12, "bold"))
        self.net_balance.grid(row=7, column=1, padx=10)

        # تحديث القوائم
        self.update_sales_customer_dropdown()


    def open_payment_dialog(self):
            """فتح نافذة سداد الفواتير"""
            customer_str = self.sales_customer_var.get()
            from_date = self.from_date_report.get()
            to_date = self.to_date_report.get()
            
            if not customer_str:
                messagebox.showerror("خطأ", "يرجى اختيار عميل")
                return
                
            customer_id = self.sales_customer_id_map.get(customer_str)
            if customer_id is None:
                messagebox.showerror("خطأ", "العميل المحدد غير موجود")
                return
            
            # حساب الإجماليات من الشجرة
            total_debit = 0.0
            total_credit = 0.0
            net_balance = 0.0
            
            for item in self.sales_tree.get_children():
                values = self.sales_tree.item(item)['values']
                debit = float(values[3]) if values[3] != '-' else 0.0
                credit = float(values[2]) if values[2] != '-' else 0.0
                
                total_debit += debit
                total_credit += credit
                if debit > credit:
                    net_balance -= debit
                elif credit > debit:
                    net_balance += credit

            if net_balance == 0:
                messagebox.showinfo("معلومات", "الفواتير مسددة بالكامل")
                return
            
            # فتح نافذة السداد
            payment_window = tk.Toplevel(self.root)
            payment_window.title(f"سداد فواتير العميل: {customer_str}")
            payment_window.geometry("500x400")
            payment_window.configure(bg="#f0f5ff")
            
            # إطار المعلومات
            info_frame = ttk.LabelFrame(payment_window, text="إجماليات الفواتير")
            info_frame.pack(fill='x', padx=15, pady=10)
            
            tk.Label(info_frame, text=f"إجمالي مدين: {total_debit:.2f}", 
                    font=("Arial", 14), bg="#f0f5ff", fg="red").pack(pady=5)
            tk.Label(info_frame, text=f"إجمالي دائن: {total_credit:.2f}", 
                    font=("Arial", 14), bg="#f0f5ff", fg="green").pack(pady=5)
            tk.Label(info_frame, text=f"صافي الرصيد: {net_balance:.2f}", 
                    font=("Arial", 14, "bold"), bg="#f0f5ff", fg="green" if net_balance >= 0 else "red").pack(pady=5)
            
            # إطار إدخال المبلغ
            amount_frame = ttk.LabelFrame(payment_window, text="المبلغ المسدد")
            amount_frame.pack(fill='x', padx=15, pady=10)
            
            tk.Label(amount_frame, text="المبلغ:", font=("Arial", 14)).grid(row=0, column=0, padx=5, pady=5)
            payment_amount = tk.DoubleVar()
            payment_entry = tk.Entry(amount_frame, textvariable=payment_amount, font=("Arial", 14))
            payment_entry.grid(row=0, column=1, padx=5, pady=5)
            
            # أزرار التنفيذ
            btn_frame = ttk.Frame(payment_window)
            btn_frame.pack(pady=20)
            
            def process_payment():
                amount = abs(payment_amount.get())
                
                if amount != abs(net_balance):
                    messagebox.showerror("خطأ", f"المبلغ المسدد يجب أن يساوي صافي الرصيد: {net_balance:.2f}")
                    payment_window.focus()
                    return
                    
                # تأكيد العملية
                if not messagebox.askyesno("تأكيد السداد", f"هل تريد سداد المبلغ {amount:.2f} للفواتير المحددة؟"):
                    payment_window.destroy()
                    return
                    
                try:
                    conn = sqlite3.connect('wood_factory.db')
                    cursor = conn.cursor()
                    
                    # الحصول على الفواتير المعنية
                    cursor.execute('''SELECT id, total, paid, remaining 
                                    FROM invoices 
                                    WHERE customer_id = ? AND date >= ? AND date <= ? AND invoice_status <> "ملغي"''',
                                (customer_id, from_date, to_date))
                    invoices = cursor.fetchall()
                    
                    # تحديث كل فاتورة
                    for invoice in invoices:
                        invoice_id, total, paid, remaining = invoice
                        
                        # إذا كان هناك باقٍ غير مسدد
                        if remaining > 0 or remaining < 0:
                            new_paid = total  # جعل المدفوع = الإجمالي
                            new_remaining = 0  # جعل الباقي = 0
                            new_status = 'خالص'  # تغيير الحالة إلى خالص
                            
                            cursor.execute('''UPDATE invoices 
                                            SET paid = ?, remaining = ?, invoice_status = ? 
                                            WHERE id = ?''',
                                        (new_paid, new_remaining, new_status, invoice_id))
                    
                    conn.commit()
                    messagebox.showinfo("نجاح", "تم سداد الفواتير بنجاح")
                    payment_window.destroy()
                    
                    # تحديث التقرير
                    self.generate_sales_report()
                    self.status_bar.config(text=f"تم سداد فواتير العميل: {customer_str}")
                    self.update_invoice_list()

                    
                except Exception as e:
                    messagebox.showerror("خطأ", f"فشل في سداد الفواتير: {str(e)}")
                    payment_window.destroy()
                finally:
                    conn.close()
            
            pay_btn = tk.Button(btn_frame, text="سداد", font=("Arial", 14, "bold"),
                            bg="#4CAF50", fg="white", padx=20, command=process_payment)
            pay_btn.grid(row=0, column=0, padx=10)
            
            cancel_btn = tk.Button(btn_frame, text="إلغاء", font=("Arial", 14, "bold"),
                                bg="#f44336", fg="white", padx=20, command=payment_window.destroy)
            cancel_btn.grid(row=0, column=1, padx=10)

    # دالة جديدة لعرض تقرير الفواتير
    def show_invoices_report(self):
        customer_str = self.sales_customer_var.get()
        from_date = self.from_date_report.get()
        to_date = self.to_date_report.get()
        
        if not customer_str:
            messagebox.showerror("خطأ", "يرجى اختيار عميل")
            return
            
        customer_id = self.sales_customer_id_map.get(customer_str)
        if customer_id is None:
            messagebox.showerror("خطأ", "العميل المحدد غير موجود")
            return
        
        # إنشاء نافذة جديدة لعرض الفواتير
        report_window = tk.Toplevel(self.root)
        report_window.title(f"كشف فواتير العميل: {customer_str}")
        report_window.geometry("1200x800")
        report_window.configure(bg="#f0f5ff")
        
        # إطار الرأس (اسم الشركة، الشعار، أرقام الهاتف)
        header_frame = tk.Frame(report_window, bg="white", padx=20, pady=10)
        header_frame.pack(fill='x', padx=10, pady=10)
        
        # اسم الشركة والشعار
        company_frame = tk.Frame(header_frame, bg="white")
        company_frame.pack(fill='x', pady=5)
        
        if self.logo_image:
            logo_label = tk.Label(company_frame, image=self.logo_image, bg="white")
            logo_label.pack(side='right', padx=10)
        
        tk.Label(company_frame, text="شركة السنديان", font=("Arial", 20, "bold"), 
                bg="white", fg="#1a237e").pack(side='right', padx=10)
        
        # أرقام الهاتف
        phone_frame = tk.Frame(header_frame, bg="white")
        phone_frame.pack(fill='x', pady=5)
        
        tk.Label(phone_frame, text="هاتف: 0912118290 - 0922118290", 
                font=("Arial", 14), bg="white").pack(side='right')
        
        # خط فاصل
        separator = tk.Frame(header_frame, height=2, bg="#bdbdbd")
        separator.pack(fill='x', pady=10)
        
        # معلومات الفترة والعميل
        info_frame = tk.Frame(report_window, bg="#f0f5ff", padx=20, pady=10)
        info_frame.pack(fill='x', padx=10, pady=5)
        
        tk.Label(info_frame, text=f"العميل: {customer_str}", 
                font=("Arial", 14, "bold"), bg="#f0f5ff").pack(side='right', padx=10)
        
        tk.Label(info_frame, text=f"الفترة: من {from_date} إلى {to_date}", 
                font=("Arial", 14, "bold"), bg="#f0f5ff").pack(side='left', padx=10)
        
        # إطار الجدول
        table_frame = tk.Frame(report_window, bg="#f0f5ff")
        table_frame.pack(fill='both', expand=True, padx=10, pady=10)
        
        # شجرة الفواتير
        columns = ("balance", "credit", "debit", "date", "type", "id")
        invoices_tree = ttk.Treeview(table_frame, columns=columns, show="headings", height=15)
        
        invoices_tree.heading("id", text="رقم الفاتورة")
        invoices_tree.heading("type", text="العملية")
        invoices_tree.heading("date", text="التاريخ")
        invoices_tree.heading("debit", text="مدين")
        invoices_tree.heading("credit", text="دائن")
        invoices_tree.heading("balance", text="الرصيد")
        
        invoices_tree.column("id", width=100, anchor='center')
        invoices_tree.column("type", width=120, anchor='center')
        invoices_tree.column("date", width=120, anchor='center')
        invoices_tree.column("debit", width=100, anchor='center')
        invoices_tree.column("credit", width=100, anchor='center')
        invoices_tree.column("balance", width=120, anchor='center')
        
        scrollbar = ttk.Scrollbar(table_frame, orient="vertical", command=invoices_tree.yview)
        invoices_tree.configure(yscrollcommand=scrollbar.set)

        invoices_tree.pack(side="right", fill="both", expand=True)
        scrollbar.pack(side="left", fill="y")
        
        # إطار الإجماليات
        totals_frame = tk.Frame(report_window, bg="#f0f5ff", padx=20, pady=10)
        totals_frame.pack(fill='x', padx=10, pady=10)
        
        tk.Label(totals_frame, text="إجمالي مدين:", font=("Arial", 14, "bold"), 
                bg="#f0f5ff").grid(row=0, column=0, padx=10, sticky='e')
        total_debit_label = tk.Label(totals_frame, text="0.00", font=("Arial", 14), 
                                   fg="red", bg="#f0f5ff")
        total_debit_label.grid(row=0, column=1, padx=10, sticky='w')
        
        tk.Label(totals_frame, text="إجمالي دائن:", font=("Arial", 14, "bold"), 
                bg="#f0f5ff").grid(row=0, column=2, padx=10, sticky='e')
        total_credit_label = tk.Label(totals_frame, text="0.00", font=("Arial", 14), 
                                    fg="green", bg="#f0f5ff")
        total_credit_label.grid(row=0, column=3, padx=10, sticky='w')

        tk.Label(totals_frame, text="صافي الرصيد:", font=("Arial", 14, "bold"), 
                bg="#f0f5ff").grid(row=0, column=4, padx=10, sticky='e')
        net_balance_label = tk.Label(totals_frame, text="0.00", font=("Arial", 14, "bold"), 
                                   bg="#f0f5ff")
        net_balance_label.grid(row=0, column=5, padx=10, sticky='w')
        
        # زر الطباعة
        print_btn = tk.Button(report_window, text="طباعة التقرير", font=("Arial", 14, "bold"), 
                            bg="#4e73df", fg="white", padx=15, 
                            command=lambda: self.print_report(invoices_tree, customer_str, from_date, to_date))
        print_btn.pack(pady=10)
        
        # ملء الجدول بالبيانات
        self.fill_invoices_report(invoices_tree, customer_id, from_date, to_date, 
                                total_debit_label, total_credit_label, net_balance_label)

    # دالة جديدة لملء تقرير الفواتير
    def fill_invoices_report(self, tree, customer_id, from_date, to_date, 
                           total_debit_label, total_credit_label, net_balance_label):
        try:
            conn = sqlite3.connect('wood_factory.db')
            cursor = conn.cursor()
            
            # جلب الفواتير للعميل في الفترة المحددة
            cursor.execute('''SELECT id, date, total, paid, payment_method, remaining, notes
                            FROM invoices
                            WHERE customer_id = ? AND date >= ? AND date <= ? AND invoice_status <> "ملغي"
                            ORDER BY date''',
                        (customer_id, from_date, to_date))
            invoices = cursor.fetchall()
            
            # جلب جميع المعاملات
            transactions = []
            total_debit = 0.0
            total_credit = 0.0
            balance = 0.0
            
            for invoice in invoices:
                # إعادة تعيين debit و credit لكل فاتورة
                debit = 0.0
                credit = 0.0
                
                if invoice[5] < 0.0:  # remaining < 0
                    credit = abs(invoice[5])
                elif invoice[5] > 0.0:  # remaining > 0
                    debit = invoice[5]
                
                balance += -(invoice[5])
                
                transactions.append({
                    'id': invoice[0],
                    'type': invoice[4],
                    'date': invoice[1],
                    'debit': debit,
                    'credit': credit,
                    'balance': balance
                })
                
                total_debit += debit
                total_credit += credit
            
            # تحديث الشجرة
            tree.delete(*tree.get_children())
            for t in transactions:
                debit_str = f"{t['debit']:.2f}" if t['debit'] > 0 else "-"
                credit_str = f"{t['credit']:.2f}" if t['credit'] > 0 else "-"
                
                tree.insert('', 'end', values=(
                    f"{t['balance']:.2f}",
                    credit_str,
                    debit_str,
                    t['date'],
                    t['type'],
                    t['id']
                ))

            # تحديث الإجماليات
            total_debit_label.config(text=f"{total_debit:.2f}")
            total_credit_label.config(text=f"{total_credit:.2f}")
            net_balance_label.config(text=f"{balance:.2f}")

            # تلوين صافي الرصيد
            if balance >= 0:
                net_balance_label.config(fg="green")
            else:
                net_balance_label.config(fg="red")
                
        except Exception as e:
            messagebox.showerror("خطأ", f"حدث خطأ أثناء توليد التقرير: {str(e)}")
        finally:
            conn.close()

    def print_report(self, tree, customer_name, from_date, to_date):
        try:
            # جمع البيانات من الشجرة
            transactions = []
            for item in tree.get_children():
                values = tree.item(item)['values']
                transactions.append({
                    'id': values[5],          # رقم الفاتورة
                    'type': values[4],       # نوع العملية
                    'date': values[3],       # التاريخ
                    'debit': float(values[2]) if values[2] != '-' else 0.0,  # مدين
                    'credit': float(values[1]) if values[1] != '-' else 0.0, # دائن
                    'balance': float(values[0])  # الرصيد
                })
            
            # حساب الإجماليات
            total_debit = sum(t['debit'] for t in transactions)
            total_credit = sum(t['credit'] for t in transactions)
            net_balance = transactions[-1]['balance'] if transactions else 0.0
            
            # إنشاء ملف PDF مؤقت
            temp_dir = tempfile.gettempdir()
            file_path = os.path.join(temp_dir, f"report_{customer_name}_{from_date}_{to_date}.pdf")
            
            # إنشاء مستند PDF
            c = canvas.Canvas(file_path, pagesize=letter)
            width, height = letter
            
            # إعداد الخطوط العربية
            try:
                pdfmetrics.registerFont(TTFont('Arabic', 'arial.ttf'))
                c.setFont("Arabic", 12)
            except:
                c.setFont("Helvetica", 12)
            
            # إعداد الألوان
            header_color = "#1a237e"
            bg_color = "#f3f4f6"
            debit_color = colors.red
            credit_color = colors.green

            
            # رأس التقرير (Header)
            c.setFillColor(header_color)
            c.setFont("Arabic-Bold", 16)
            
            # أرقام الهاتف (الجزء الأيسر)
            c.drawString(50, height - 50, get_display(arabic_reshaper.reshape("0912118290")))
            c.drawString(50, height - 70, get_display(arabic_reshaper.reshape("0922118290")))
            
            # الشعار (الجزء الأوسط)
            logo_x = width - 150
            logo_y = height - 80
            logo_width = 50
            logo_height = 50
            
            if os.path.exists(self.logo_path):
                c.drawImage(self.logo_path, logo_x - 110, logo_y - 10, 
                          width=logo_width, height=logo_height, 
                          preserveAspectRatio=True)
            
            # اسم الشركة
            c.setFont("Arabic-Bold", 16)
            company_name = "شركة السنديان"
            text_x = logo_x - 150
            text_y = logo_y + 20
            c.drawString(text_x - 40, text_y, get_display(arabic_reshaper.reshape(company_name)))
            c.setFont("Arabic", 12)
            c.drawString(text_x - 40, text_y - 20, get_display(arabic_reshaper.reshape("لاستيراد مواد البناء")))
            
            # عنوان التقرير (الجزء الأيمن)
            c.setFont("Arabic", 14)
            c.drawRightString(width - 50, height - 50, get_display(arabic_reshaper.reshape("تقرير الفواتير")))
            c.setFont("Arabic", 12)
            c.drawRightString(width - 50, height - 70, get_display(arabic_reshaper.reshape(f"للعميل: {customer_name}")))
            
            # خط فاصل
            c.setStrokeColor(colors.grey)
            c.line(50, height - 90, width - 50, height - 90)
            
            # معلومات الفترة
            c.setFont("Arabic-Bold", 12)
            period_text = f"الفترة: من {from_date} إلى {to_date}"
            c.drawString(50, height - 120, get_display(arabic_reshaper.reshape(period_text)))
            
            # جدول البيانات
            table_y = height - 170
            col_widths = [80, 80, 80, 100, 100, 100]  # عرض الأعمدة
            
            # عناوين الأعمدة
            headers = ["الرصيد", "دائن", "مدين", "التاريخ", "العملية", "رقم الفاتورة"]
            c.setFillColor(bg_color)
            c.setFont("Arabic-Bold", 12)
            
            # رسم رؤوس الأعمدة
            for i, header in enumerate(headers):
                x_pos = 50 + sum(col_widths[:i])
                c.rect(x_pos, table_y, col_widths[i], 30, fill=1, stroke=1)
                c.setFillColor(colors.black)
                c.drawCentredString(x_pos + col_widths[i]/2, table_y + 10, get_display(arabic_reshaper.reshape(header)))
                c.setFillColor(bg_color)
            
            # بيانات الجدول
            c.setFont("Arabic", 10)
            for row, transaction in enumerate(transactions):
                y_pos = table_y - 30 - (row * 25)
                
                # رسم خلفية الصف مع الحدود
                for i in range(len(col_widths)):
                    x_pos = 50 + sum(col_widths[:i])
                    c.setFillColor(colors.white)
                    c.rect(x_pos, y_pos, col_widths[i], 25, fill=1, stroke=1)
                    c.setFillColor(colors.black)
                    
                    # كتابة البيانات في كل خلية
                    value = ""
                    if i == 0:  # الرصيد
                        value = f"{transaction['balance']:.2f}"
                    elif i == 1:  # دائن
                        value = f"{transaction['credit']:.2f}" if transaction['credit'] > 0 else "-"
                        c.setFillColor(credit_color)
                    elif i == 2:  # مدين
                        value = f"{transaction['debit']:.2f}" if transaction['debit'] > 0 else "-"
                        c.setFillColor(debit_color)
                    elif i == 3:  # التاريخ
                        value = transaction['date']
                    elif i == 4:  # العملية
                        value = transaction['type']
                    elif i == 5:  # رقم الفاتورة
                        value = str(transaction['id'])
                    
                    c.drawCentredString(x_pos + col_widths[i]/2, y_pos + 5, get_display(arabic_reshaper.reshape(value)))
                    c.setFillColor(colors.black)
            # جدول الإجماليات
            totals_y = table_y - 30 - (len(transactions) * 25) - 40
            totals_col_widths = [100, 100]  # عرض أعمدة جدول الإجماليات
            
            # عناوين جدول الإجماليات
            totals_headers = ["البند", "القيمة"]
            c.setFont("Arabic-Bold", 12)
            
            # رسم رؤوس أعمدة الإجماليات مع الحدود
            for i, header in enumerate(totals_headers):
                c.setFillColor(bg_color)
                x_pos = 50 + sum(totals_col_widths[:i])
                c.rect(x_pos, totals_y, totals_col_widths[i], 30, fill=1, stroke=1)
                c.setFillColor(colors.black)
                c.drawCentredString(x_pos + totals_col_widths[i]/2, totals_y + 10, get_display(arabic_reshaper.reshape(header)))
            
            # بيانات الإجماليات مع الحدود
            totals_data = [
                ("إجمالي مدين", f"{total_debit:.2f}"),
                ("إجمالي دائن", f"{total_credit:.2f}"),
                ("صافي الرصيد", f"{net_balance:.2f}")
            ]
            
            c.setFont("Arabic", 12)
            for row, (label, value) in enumerate(totals_data):
                y_pos = totals_y - 30 - (row * 25)
                
                # رسم خلفية الصف مع الحدود
                for i in range(len(totals_col_widths)):
                    x_pos = 50 + sum(totals_col_widths[:i])
                    c.setFillColor(colors.white)
                    c.rect(x_pos, y_pos, totals_col_widths[i], 25, fill=1, stroke=1)
                    c.setFillColor(colors.black)
                    
                    # كتابة البيانات في كل خلية
                    if i == 0:  # البند
                        c.drawCentredString(x_pos + totals_col_widths[i]/2, y_pos + 5, get_display(arabic_reshaper.reshape(label)))
                    elif i == 1:  # القيمة
                        if row == 0:
                            c.setFillColor(debit_color)
                        elif row == 1:
                            c.setFillColor(credit_color)
                        elif row == 2:
                            if net_balance == 0:
                                c.setFillColor(colors.black)
                            elif net_balance > 0:
                                c.setFillColor(credit_color)
                            else:
                                c.setFillColor(debit_color)

                        c.drawCentredString(x_pos + totals_col_widths[i]/2, y_pos + 5, value)

            
            # حفظ الملف
            c.save()
            
            # فتح الملف باستخدام البرنامج الافتراضي
            webbrowser.open(file_path)
            
        except Exception as e:
            messagebox.showerror("خطأ", f"فشل في إنشاء التقرير: {str(e)}")

    def update_sales_customer_dropdown(self):
        conn = sqlite3.connect('wood_factory.db')
        cursor = conn.cursor()
        cursor.execute("SELECT id, name FROM customers")
        customers = cursor.fetchall()
        conn.close()
        
        customer_names = [c[1] for c in customers]
        self.sales_customer_dropdown['values'] = customer_names
        self.sales_customer_id_map = {c[1]: c[0] for c in customers}
        
        if customer_names:
            self.sales_customer_dropdown.current(0)

    def generate_sales_report(self):
        customer_str = self.sales_customer_var.get()
        from_date = self.from_date_report.get()
        to_date = self.to_date_report.get()
        
        if not customer_str:
            messagebox.showerror("خطأ", "يرجى اختيار عميل")
            return
            
        customer_id = self.sales_customer_id_map.get(customer_str)
        if customer_id is None:
            messagebox.showerror("خطأ", "العميل المحدد غير موجود")
            return
        
        try:
            conn = sqlite3.connect('wood_factory.db')
            cursor = conn.cursor()
            
            # جلب الفواتير للعميل في الفترة المحددة
            cursor.execute('''SELECT id, date, total, paid, payment_method, remaining, notes
                            FROM invoices
                            WHERE customer_id = ? AND date >= ? AND date <= ? And invoice_status <> "ملغي" ''',
                        (customer_id, from_date, to_date))
            invoices = cursor.fetchall()
            
            # جلب جميع المعاملات
            transactions = []
            total_debit = 0.0
            total_credit = 0.0
            balance = 0.0
            
            for invoice in invoices:
                # إعادة تعيين debit و credit لكل فاتورة
                debit = 0.0
                credit = 0.0
                
                if invoice[5] < 0.0:  # remaining < 0
                    credit = abs(invoice[5])
                elif invoice[5] > 0.0:  # remaining > 0
                    debit = invoice[5]
                
                balance += -(invoice[5])
                
                transactions.append({
                    'id': invoice[0],
                    'type': invoice[4],
                    'date': invoice[1],
                    'debit': debit,
                    'credit': credit,
                    'balance': balance,
                    'notes': invoice[6]
                })
                
                total_debit += debit
                total_credit += credit
            
            # تحديث الشجرة
            self.sales_tree.delete(*self.sales_tree.get_children())
            for t in transactions:
                debit_str = f"{t['debit']:.2f}" if t['debit'] > 0 else "-"
                credit_str = f"{t['credit']:.2f}" if t['credit'] > 0 else "-"
                
                self.sales_tree.insert('', 'end', values=(
                    t['notes'],
                    f"{t['balance']:.2f}",
                    credit_str,
                    debit_str,
                    t['date'],
                    t['type'],
                    t['id']
                ))

            # تحديث الإجماليات
            self.total_debit.config(text=f"{total_debit:.2f}")
            self.total_credit.config(text=f"{total_credit:.2f}")
            self.net_balance.config(text=f"{balance:.2f}")

            # تلوين صافي الرصيد
            if balance >= 0:
                self.net_balance.config(fg="green")
            else:
                self.net_balance.config(fg="red")
            
            self.status_bar.config(text=f"تم توليد كشف مبيعات للعميل: {customer_str}")
        except Exception as e:
            messagebox.showerror("خطأ", f"حدث خطأ أثناء توليد التقرير: {str(e)}")
        finally:
            conn.close()

    def get_daily_sales_data(self):
        """جلب بيانات المبيعات اليومية لآخر 7 أيام"""
        conn = sqlite3.connect('wood_factory.db')
        cursor = conn.cursor()
        
        # جلب بيانات آخر 7 أيام
        end_date = datetime.datetime.now().strftime("%Y-%m-%d")
        start_date = (datetime.datetime.now() - datetime.timedelta(days=6)).strftime("%Y-%m-%d")
        
        cursor.execute('''SELECT date(invoices.date) as sale_date, SUM(total) 
                    FROM invoices 
                    WHERE date(invoices.date) BETWEEN ? AND ?
                    GROUP BY sale_date
                    ORDER BY sale_date''', (start_date, end_date))
        
        # إنشاء قاموس لجميع الأيام في الفترة
        daily_sales = {}
        current_date = datetime.datetime.strptime(start_date, "%Y-%m-%d")
        end_date_dt = datetime.datetime.strptime(end_date, "%Y-%m-%d")
        
        while current_date <= end_date_dt:
            daily_sales[current_date.strftime("%Y-%m-%d")] = 0.0
            current_date += datetime.timedelta(days=1)
        
        # تحديث القيم الفعلية
        for row in cursor.fetchall():
            daily_sales[row[0]] = row[1] or 0.0
        
        conn.close()
        
        # تنسيق التواريخ للعرض (يوم-شهر)
        formatted_sales = {}
        for date_str, amount in daily_sales.items():
            date_obj = datetime.datetime.strptime(date_str, "%Y-%m-%d")
            formatted_date = date_obj.strftime("%d-%m")
            formatted_sales[formatted_date] = amount
        
        return formatted_sales

    def update_stats(self):
        conn = sqlite3.connect('wood_factory.db')
        cursor = conn.cursor()
        
        # عدد العملاء
        cursor.execute("SELECT COUNT(*) FROM customers")
        self.customer_count.config(text=cursor.fetchone()[0])
        
        # عدد المنتجات
        cursor.execute("SELECT COUNT(*) FROM products")
        self.product_count.config(text=cursor.fetchone()[0])
        
        # إجمالي المبيعات اليومية (تم التعديل)
        today = datetime.datetime.now().strftime("%Y-%m-%d")
        cursor.execute("SELECT SUM(total) FROM invoices WHERE date(date) = ?", (today,))
        daily_sales = cursor.fetchone()[0]
        self.sales_total.config(text=f"{daily_sales:.2f}" if daily_sales else "0.00")
        
        conn.close()
    
    def update_customer_list(self):
        conn = sqlite3.connect('wood_factory.db')
        cursor = conn.cursor()
        cursor.execute("SELECT address, phone, name, id FROM customers")
        customers = cursor.fetchall()
        conn.close()
        
        # تحديث شجرة العملاء
        self.customer_tree.delete(*self.customer_tree.get_children())
        for customer in customers:
            self.customer_tree.insert('', 'end', values=customer)
        
        # تحديث القائمة المنسدلة للعملاء
        customer_names = [c[2] for c in customers]
        self.customer_dropdown['values'] = customer_names
        # حدِّث الخريطة لضمان إمكانية استخراج الـ id لاحقاً
        self.customer_id_map = {c[2]: c[3] for c in customers}
        if customer_names:
            self.customer_dropdown.current(0)
        
        # تحديث الإحصائيات
        self.update_stats()
    
    def update_invoice_list(self):
        conn = sqlite3.connect('wood_factory.db')
        cursor = conn.cursor()
        cursor.execute('''SELECT invoices.id, invoices.date, customers.name, invoices.total, invoices.invoice_status
                       FROM invoices JOIN customers ON invoices.customer_id = customers.id''')
        invoices = cursor.fetchall()
        conn.close()
        
        # تحديث شجرة الفواتير
        self.invoices_tree.delete(*self.invoices_tree.get_children())
        for inv in invoices:
            self.invoices_tree.insert('', 'end', values=inv)
        
        # تحديث الإحصائيات
        self.update_stats()
    
    def add_customer(self):
        name = self.customer_name.get()
        phone = self.customer_phone.get() if self.customer_phone.get() else 'لا يوجد'
        address = self.customer_address.get() if self.customer_address.get() else 'لا يوجد'
        
        if not name:
            messagebox.showerror("خطأ", "يرجى إدخال اسم العميل")
            return
        
        try:
            conn = sqlite3.connect('wood_factory.db')
            cursor = conn.cursor()
            next_id = self.get_next_customer_number()
            cursor.execute("INSERT INTO customers (id, name, phone, address) VALUES (?, ?, ?, ?)", 
                          (next_id, name, phone, address))
            conn.commit()
            messagebox.showinfo("نجاح", f"تم إضافة العميل {name} بنجاح")
            self.clear_customer_fields()
            self.update_customer_list()
            self.status_bar.config(text=f"تم إضافة العميل: {name}")
        except sqlite3.IntegrityError:
            messagebox.showerror("خطأ", "العميل موجود مسبقاً")
        finally:
            conn.close()
    
    def update_customer(self):
        if not self.editing_customer_id:
            messagebox.showerror("خطأ", "يرجى تحديد عميل لتحديثه")
            return
            
        name = self.customer_name.get()
        phone = self.customer_phone.get() if self.customer_phone.get() else 'لا يوجد'
        address = self.customer_address.get() if self.customer_address.get() else 'لا يوجد'

        if not name:
            messagebox.showerror("خطأ", "يرجى إدخال اسم العميل")
            return
        
        try:
            conn = sqlite3.connect('wood_factory.db')
            cursor = conn.cursor()
            cursor.execute("UPDATE customers SET name=?, phone=?, address=? WHERE id=?", 
                          (name, phone, address, self.editing_customer_id))
            conn.commit()
            messagebox.showinfo("نجاح", f"تم تحديث بيانات العميل {name} بنجاح")
            self.clear_customer_fields()
            self.update_customer_list()
            self.status_bar.config(text=f"تم تحديث العميل: {name}")
        except sqlite3.IntegrityError:
            messagebox.showerror("خطأ", "اسم العميل موجود مسبقاً")
        finally:
            conn.close()
            self.editing_customer_id = None
    
    def delete_customer(self):
        selected = self.customer_tree.selection()
        if not selected:
            messagebox.showerror("خطأ", "يرجى تحديد عميل لحذفه")
            return
            
        customer_id = self.customer_tree.item(selected)['values'][3]
        customer_name = self.customer_tree.item(selected)['values'][2]

        # تأكيد الحذف
        if not messagebox.askyesno("تأكيد الحذف", f"هل أنت متأكد من حذف العميل '{customer_name}'؟"):
            return
        
        try:
            conn = sqlite3.connect('wood_factory.db')
            cursor = conn.cursor()
            
            # التحقق من وجود فواتير مرتبطة بالعميل
            cursor.execute("SELECT COUNT(*) FROM invoices WHERE customer_id = ? AND invoice_status <> 'ملغي'", (customer_id,))
            if cursor.fetchone()[0] > 0:
                messagebox.showerror("خطأ", "لا يمكن حذف العميل لأنه لديه فواتير مرتبطة")
                return
            
            cursor.execute("DELETE FROM customers WHERE id = ?", (customer_id,))
            conn.commit()
            messagebox.showinfo("نجاح", f"تم حذف العميل {customer_name} بنجاح")
            self.update_customer_list()
            self.update_sales_customer_dropdown()
            self.status_bar.config(text=f"تم حذف العميل: {customer_name}")
            cursor.execute("VACUUM")
        except Exception as e:
            messagebox.showerror("خطأ", f"حدث خطأ أثناء حذف العميل: {str(e)}")
        finally:
            conn.close()
    
    def clear_customer_fields(self):
        self.customer_name.delete(0, 'end')
        self.customer_phone.delete(0, 'end')
        self.customer_address.delete(0, 'end')
        self.editing_customer_id = None
        self.status_bar.config(text="تم مسح حقول العميل")


    def add_supplier(self):
        """إضافة مورد جديد"""
        name = self.supplier_name.get()
        phone = self.supplier_phone.get() if self.supplier_phone.get() else 'لا يوجد'
        address = self.supplier_address.get() if self.supplier_address.get() else 'لا يوجد'
        
        if not name:
            messagebox.showerror("خطأ", "يرجى إدخال اسم المورد")
            return
        
        try:
            conn = sqlite3.connect('wood_factory.db')
            cursor = conn.cursor()
            next_id = self.get_next_supplier_number()
            cursor.execute("INSERT INTO suppliers (id, name, phone, address) VALUES (?, ?, ?, ?)", 
                          (next_id, name, phone, address))
            conn.commit()
            messagebox.showinfo("نجاح", f"تم إضافة المورد {name} بنجاح")
            self.clear_supplier_fields()
            self.update_supplier_list()
            self.update_supplier_combobox()  # تحديث قائمة الموردين في منتجات
            self.status_bar.config(text=f"تم إضافة المورد: {name}")
        except sqlite3.IntegrityError:
            messagebox.showerror("خطأ", "المورد موجود مسبقاً")
        finally:
            conn.close()
    
    def update_supplier(self):
        """تحديث بيانات المورد"""
        if not self.editing_supplier_id:
            messagebox.showerror("خطأ", "يرجى تحديد مورد لتحديثه")
            return
            
        name = self.supplier_name.get()
        phone = self.supplier_phone.get() if self.supplier_phone.get() else 'لا يوجد'
        address = self.supplier_address.get() if self.supplier_address.get() else 'لا يوجد'

        if not name:
            messagebox.showerror("خطأ", "يرجى إدخال اسم المورد")
            return
        
        try:
            conn = sqlite3.connect('wood_factory.db')
            cursor = conn.cursor()
            cursor.execute("UPDATE suppliers SET name=?, phone=?, address=? WHERE id=?", 
                          (name, phone, address, self.editing_supplier_id))
            conn.commit()
            messagebox.showinfo("نجاح", f"تم تحديث بيانات المورد {name} بنجاح")
            self.clear_supplier_fields()
            self.update_supplier_list()
            self.update_supplier_combobox()  # تحديث قائمة الموردين في منتجات
            self.status_bar.config(text=f"تم تحديث المورد: {name}")
        except sqlite3.IntegrityError:
            messagebox.showerror("خطأ", "اسم المورد موجود مسبقاً")
        finally:
            conn.close()
            self.editing_supplier_id = None
    
    def delete_supplier(self):
        """حذف المورد المحدد"""
        selected = self.supplier_tree.selection()
        if not selected:
            messagebox.showerror("خطأ", "يرجى تحديد مورد لحذفه")
            return
            
        supplier_id = self.supplier_tree.item(selected)['values'][3]
        supplier_name = self.supplier_tree.item(selected)['values'][2]

        # تأكيد الحذف
        if not messagebox.askyesno("تأكيد الحذف", f"هل أنت متأكد من حذف المورد '{supplier_name}'؟"):
            return
        
        try:
            conn = sqlite3.connect('wood_factory.db')
            cursor = conn.cursor()
            
            # التحقق من وجود المنتجات المرتبطة بالمورد
            cursor.execute("SELECT COUNT(*) FROM products WHERE supplier_id = ?", (supplier_id,))
            if cursor.fetchone()[0] > 0:
                messagebox.showerror("خطأ", "لا يمكن حذف المورد لأنه لديه منتجات مرتبطة")
                return
            
            cursor.execute("DELETE FROM suppliers WHERE id = ?", (supplier_id,))
            conn.commit()
            messagebox.showinfo("نجاح", f"تم حذف المورد {supplier_name} بنجاح")
            self.update_supplier_list()
            self.update_supplier_combobox()  # تحديث قائمة الموردين في منتجات
            self.status_bar.config(text=f"تم حذف المورد: {supplier_name}")
            cursor.execute("VACUUM")
        except Exception as e:
            messagebox.showerror("خطأ", f"حدث خطأ أثناء حذف المورد: {str(e)}")
        finally:
            conn.close()
    
    def clear_supplier_fields(self):
        """مسح حقول المورد"""
        self.supplier_name.delete(0, 'end')
        self.supplier_phone.delete(0, 'end')
        self.supplier_address.delete(0, 'end')
        self.editing_supplier_id = None
        self.status_bar.config(text="تم مسح حقول المورد")
    
    def filter_suppliers(self, event=None):
        """تصفية قائمة الموردين"""
        search_text = self.supplier_search.get().lower()
        conn = sqlite3.connect('wood_factory.db')
        cursor = conn.cursor()
        cursor.execute("SELECT id, name, phone, address FROM suppliers WHERE name LIKE ?", (f'%{search_text}%',))
        all_suppliers = cursor.fetchall()
        conn.close()
        
        self.supplier_tree.delete(*self.supplier_tree.get_children())
        for supplier in all_suppliers:
            self.supplier_tree.insert('', 'end', values=supplier)

    def filter_suppliers_in(self, event=None):
        search_text = self.supplier_in_search.get().lower()
        conn = sqlite3.connect('wood_factory.db')
        cursor = conn.cursor()
        cursor.execute("SELECT products.id, products.name, unit, quantity, available, purchase_price, suppliers.name FROM products JOIN suppliers ON products.supplier_id = suppliers.id WHERE suppliers.name LIKE ?", (f'%{search_text}%',))
        all_products = cursor.fetchall()
        conn.close()
        
        self.product_tree.delete(*self.product_tree.get_children())
        for product in all_products:
            self.product_tree.insert('', 'end', values=product)

    def edit_supplier(self, event):
        """تحرير بيانات المورد"""
        selected = self.supplier_tree.selection()
        if not selected:
            return
            
        supplier_id = self.supplier_tree.item(selected)['values'][3]
        supplier_name = self.supplier_tree.item(selected)['values'][2]
        supplier_phone = self.supplier_tree.item(selected)['values'][1]
        supplier_address = self.supplier_tree.item(selected)['values'][0]
        
        self.supplier_name.delete(0, 'end')
        self.supplier_phone.delete(0, 'end')
        self.supplier_address.delete(0, 'end')
        
        self.supplier_name.insert(0, supplier_name)
        if supplier_phone: self.supplier_phone.insert(0, supplier_phone)
        if supplier_address: self.supplier_address.insert(0, supplier_address)
        
        self.editing_supplier_id = supplier_id
        self.status_bar.config(text=f"تحديث بيانات المورد: {supplier_name}")
    
    def update_supplier_list(self):
        """تحديث قائمة الموردين"""
        conn = sqlite3.connect('wood_factory.db')
        cursor = conn.cursor()
        cursor.execute("SELECT address, phone, name, id FROM suppliers")
        suppliers = cursor.fetchall()
        conn.close()
        
        # تحديث شجرة الموردين
        self.supplier_tree.delete(*self.supplier_tree.get_children())
        for supplier in suppliers:
            self.supplier_tree.insert('', 'end', values=supplier)
    
    def get_next_supplier_number(self):
        """الحصول على رقم المورد التالي"""
        conn = sqlite3.connect('wood_factory.db')
        cursor = conn.cursor()
        cursor.execute("SELECT MAX(id) FROM suppliers")
        last_id = cursor.fetchone()[0]
        conn.close()
        
        if last_id is None:
            return self.STARTING_SUPPLIER_NUMBER
        
        if last_id < self.STARTING_SUPPLIER_NUMBER:
            return self.STARTING_SUPPLIER_NUMBER
        
        return last_id + 1
    
    def add_product(self):
        name = self.product_name.get()
        unit = self.product_unit.get()
        quantity = self.product_quantity.get()
        available = quantity  # الكمية المتوفرة تساوي الكمية الأساسية عند الإضافة
        price = self.product_price.get()
        supplier_name = self.product_supplier.get()
        
        if not name:
            messagebox.showerror("خطأ", "يرجى إدخال اسم الصنف")
            return
        
        try:
            quantity = float(quantity)
            available = float(available)
            price = float(price)
        except ValueError:
            messagebox.showerror("خطأ", "يرجى إدخال أرقام صحيحة للكمية والسعر")
            return
        
        # الحصول على معرف المورد من الاسم
        supplier_id = self.supplier_id_map.get(supplier_name)
        
        try:
            conn = sqlite3.connect('wood_factory.db')
            cursor = conn.cursor()
            next_id = self.get_next_product_number()
            cursor.execute('''INSERT INTO products (id, name, unit, quantity, available, purchase_price, supplier_id)
                              VALUES (?, ?, ?, ?, ?, ?, ?)''', 
                          (next_id, name, unit, quantity, available, price, supplier_id))
            conn.commit()
            messagebox.showinfo("نجاح", f"تم إضافة المنتج {name} بنجاح")
            self.clear_product_fields()
            self.update_product_list()
            self.status_bar.config(text=f"تم إضافة المنتج: {name}")
        except sqlite3.IntegrityError:
            messagebox.showerror("خطأ", "الصنف موجود مسبقاً")
        finally:
            conn.close()

    def update_product(self):
        if not self.editing_product_id:
            messagebox.showerror("خطأ", "يرجى تحديد منتج لتحديثه")
            return
            
        name = self.product_name.get()
        unit = self.product_unit.get()
        quantity = self.product_quantity.get()
        available = self.product_available.get()
        price = self.product_price.get()
        supplier_name = self.product_supplier.get()

        if not name:
            messagebox.showerror("خطأ", "يرجى إدخال اسم الصنف")
            return
        
        try:
            quantity = float(quantity)
            available = float(available)
            price = float(price)
        except ValueError:
            messagebox.showerror("خطأ", "يرجى إدخال أرقام صحيحة للكمية والسعر")
            return
        
        # الحصول على معرف المورد من الاسم
        supplier_id = self.supplier_id_map.get(supplier_name) if supplier_name else None
        
        try:
            conn = sqlite3.connect('wood_factory.db')
            cursor = conn.cursor()
            cursor.execute('''UPDATE products SET name=?, unit=?, quantity=?, available=?, purchase_price=?, supplier_id=?
                              WHERE id=?''',
                          (name, unit, quantity, available, price, supplier_id, self.editing_product_id))
            conn.commit()
            messagebox.showinfo("نجاح", f"تم تحديث المنتج {name} بنجاح")
            self.clear_product_fields()
            self.update_product_list()
            self.status_bar.config(text=f"تم تحديث المنتج: {name}")
        except sqlite3.IntegrityError:
            messagebox.showerror("خطأ", "اسم المنتج موجود مسبقاً")
        finally:
            conn.close()
            self.editing_product_id = None


    def edit_product(self, event):
        selected = self.product_tree.selection()
        if not selected:
            return
            
        product_id = self.product_tree.item(selected)['values'][0]
        product_name = self.product_tree.item(selected)['values'][1]
        product_unit = self.product_tree.item(selected)['values'][2]
        product_quantity = self.product_tree.item(selected)['values'][3]
        product_available = self.product_tree.item(selected)['values'][4]
        product_price = self.product_tree.item(selected)['values'][5]
        product_supplier = self.product_tree.item(selected)['values'][6]
        
        self.product_name.delete(0, 'end')
        self.product_quantity.delete(0, 'end')
        self.product_available.delete(0, 'end')
        self.product_price.delete(0, 'end')
        self.product_supplier.set('')
        
        self.product_name.insert(0, product_name)
        self.product_quantity.insert(0, str(product_quantity))
        self.product_available.insert(0, str(product_available))
        self.product_price.insert(0, str(product_price))
        
        # تعيين وحدة القياس
        if product_unit == "متر مكعب":
            self.product_unit.current(0)
        elif product_unit == "قطعة":
            self.product_unit.current(1)
        
        # تعيين المورد
        if product_supplier:
            self.product_supplier.set(product_supplier)
        
        self.editing_product_id = product_id
        self.status_bar.config(text=f"تحديث بيانات المنتج: {product_name}")

    def update_product_list(self):
        conn = sqlite3.connect('wood_factory.db')
        cursor = conn.cursor()
        cursor.execute('''SELECT p.id, p.name, p.unit, p.quantity, p.available, p.purchase_price, 
                       s.name as supplier
                       FROM products p
                       LEFT JOIN suppliers s ON p.supplier_id = s.id''')
        products = cursor.fetchall()
        conn.close()
        
        # تحديث شجرة المنتجات
        self.product_tree.delete(*self.product_tree.get_children())
        for product in products:
            self.product_tree.insert('', 'end', values=product)
        
        # تحديث القائمة المنسدلة للمنتجات
        product_names = [p[1] for p in products]
        self.product_dropdown['values'] = product_names
        self.product_id_map = {p[1]: p[0] for p in products}
        if product_names:
            self.product_dropdown.current(0)
    
    def delete_product(self):
        selected = self.product_tree.selection()
        if not selected:
            messagebox.showerror("خطأ", "يرجى تحديد منتج لحذفه")
            return
            
        product_id = self.product_tree.item(selected)['values'][0]
        product_name = self.product_tree.item(selected)['values'][1]
        
        # تأكيد الحذف
        if not messagebox.askyesno("تأكيد الحذف", f"هل أنت متأكد من حذف المنتج '{product_name}'؟"):
            return
        
        try:
            conn = sqlite3.connect('wood_factory.db')
            cursor = conn.cursor()
            
            # التحقق من وجود المنتج في فواتير
            cursor.execute("SELECT COUNT(*) FROM invoice_details JOIN invoices ON invoice_details.invoice_id = invoices.id WHERE invoice_details.product_id = ? AND invoices.invoice_status <> 'ملغي'", (product_id,))
            if cursor.fetchone()[0] > 0:
                messagebox.showerror("خطأ", "لا يمكن حذف المنتج لأنه مستخدم في فواتير سابقة")
                return
            
            cursor.execute("DELETE FROM products WHERE id = ?", (product_id,))
            conn.commit()
            messagebox.showinfo("نجاح", f"تم حذف المنتج {product_name} بنجاح")
            self.update_product_list()
            self.status_bar.config(text=f"تم حذف المنتج: {product_name}")
            cursor.execute("VACUUM")
        except Exception as e:
            messagebox.showerror("خطأ", f"حدث خطأ أثناء حذف المنتج: {str(e)}")
        finally:
            conn.close()
    
    def clear_product_fields(self):
        self.product_name.delete(0, 'end')
        self.product_unit.current(0)
        self.product_quantity.delete(0, 'end')
        self.product_price.delete(0, 'end')
        self.product_supplier.delete(0, 'end')
        self.editing_product_id = None
        self.status_bar.config(text="تم مسح حقول المنتج")
    
    def add_to_invoice(self):
        # الحصول على المنتج المحدد
        product_str = self.product_var.get()
        product_id = self.product_id_map.get(product_str)
        if product_id is None:
            messagebox.showerror("خطأ", "الصنف المحدد غير موجود")
            return
        
        # التحقق من وجود المنتج في الفاتورة
        for item in self.invoice_items:
            if item['product_id'] == product_id:
                messagebox.showerror("خطأ", "هذا المنتج مضاف مسبقاً إلى الفاتورة")
                return
        
        # الحصول على كمية المنتج
        try:
            quantity = float(self.quantity_var.get())
            if quantity <= 0:
                raise ValueError
        except ValueError:
            messagebox.showerror("خطأ", "يرجى إدخال كمية صحيحة")
            return
        
        # الحصول على سعر الوحدة
        try:
            unit_price = float(self.unit_price_var.get())
            if unit_price <= 0:
                raise ValueError
        except ValueError:
            messagebox.showerror("خطأ", "يرجى إدخال سعر صحيح")
            return
        
        # الحصول على بيانات المنتج من قاعدة البيانات
        conn = sqlite3.connect('wood_factory.db')
        cursor = conn.cursor()
        cursor.execute("SELECT name, unit, available FROM products WHERE id = ?", (product_id,))
        product = cursor.fetchone()
        conn.close()
        
        if not product:
            messagebox.showerror("خطأ", "المنتج غير موجود")
            return
        
        product_name, unit, available_quantity = product
        
        # التحقق من توفر الكمية
        if quantity > available_quantity:
            messagebox.showerror("خطأ", f"الكمية المتاحة: {available_quantity} فقط")
            return
        
        # حساب الإجمالي
        total = quantity * unit_price
        
        # إضافة المنتج إلى الفاتورة
        self.invoice_items.append({
            'no': self.item_counter,
            'product_id': product_id,
            'product_name': product_name,
            'unit': unit,
            'quantity': quantity,
            'price': unit_price,
            'total': total
        })
        
        # تحديث شجرة الفاتورة
        self.invoice_tree.insert('', 'end', values=(
            product_id,
            f"{total:.2f}",
            f"{unit_price:.2f}",
            quantity,
            unit,
            product_name,
            self.item_counter
        ))
        
        # زيادة العداد
        self.item_counter += 1
        
        # تحديث الإجمالي
        self.total_amount += total
        self.invoice_total.config(text=f"{self.total_amount:.2f}")
        self.update_total_words()
        
        # مسح الحقول
        self.quantity_var.set("")
        self.unit_price_var.set("")
        self.status_bar.config(text=f"تم إضافة {quantity} من {product_name} إلى الفاتورة")
    
    def delete_invoice_item(self):
        selected = self.invoice_tree.selection()
        if not selected:
            messagebox.showerror("خطأ", "يرجى تحديد عنصر لحذفه")
            return
            
        item_id = self.invoice_tree.item(selected)['values'][0]  # معرف المنتج
        item_no = self.invoice_tree.item(selected)['values'][6]  # الرقم التسلسلي
        product_name = self.invoice_tree.item(selected)['values'][5]
        item_total = float(self.invoice_tree.item(selected)['values'][1])

        # إزالة العنصر من قائمة الفاتورة
        for i, item in enumerate(self.invoice_items):
            if item['product_id'] == item_id and item['no'] == item_no:
                del self.invoice_items[i]
                break
        
        # تحديث الإجمالي
        if self.invoice_tree.get_children().__len__() == 1:
            self.total_amount = 0
        else:
            self.total_amount -= item_total
        self.invoice_total.config(text=f"{self.total_amount:.2f}")
        self.update_total_words()
        
        # حذف العنصر من الشجرة
        self.invoice_tree.delete(selected)
        self.update_item_counter()
        self.status_bar.config(text=f"تم حذف {product_name} من الفاتورة")

    def update_item_counter(self):
        """تحديث الأرقام التسلسلية للعناصر في الفاتورة"""
        items = self.invoice_tree.get_children()
        if not items:
            self.item_counter = 1
            return
        
        # تحديث الأرقام التسلسلية في الشجرة
        for index, item in enumerate(items, start=1):
            values = list(self.invoice_tree.item(item, 'values'))
            values[6] = index  # تحديث العمود السادس (رقم التسلسل)
            self.invoice_tree.item(item, values=values)
            self.invoice_items[index - 1]['no'] = index
        # تحديث العداد ليكون الرقم التالي
        self.item_counter = len(items) + 1


    def calculate_remaining(self, event=None):
        try:
            total = self.total_amount
            paid = float(self.paid_var.get() or 0)
            
            remaining = total - paid
            self.remaining_var.set(f"{remaining:.2f}")
        except ValueError:
            self.remaining_var.set("0.00")
    
    def update_total_words(self):
        try:
            total = self.total_amount
            words = self.number_to_arabic_words(total)
            self.total_words_var.set(words)
        except:
            self.total_words_var.set("")

    def wrap_arabic_text(self, text, max_length):
        """تقسيم النص العربي إلى أسطر بناء على طول محدد"""
        if len(text) <= max_length:
            return text
        
        words = text.split()
        lines = []
        current_line = []
        
        for word in words:
            # التحقق إذا كانت إضافة الكلمة التالية ستجتاز الطول المسموح
            test_line = ' '.join(current_line + [word])
            if len(test_line) <= max_length:
                current_line.append(word)
            else:
                if current_line:
                    lines.append(' '.join(current_line))
                current_line = [word]
        
        if current_line:
            lines.append(' '.join(current_line))
        
        return '\n'.join(lines)
    
    def number_to_arabic_words(self, number):
        # دالة متطورة لتحويل الأرقام إلى كلمات عربية
        units = ["", "واحد", "اثنان", "ثلاثة", "أربعة", "خمسة", "ستة", "سبعة", "ثمانية", "تسعة"]
        tens = ["", "عشرة", "عشرون", "ثلاثون", "أربعون", "خمسون", "ستون", "سبعون", "ثمانون", "تسعون"]
        hundreds = ["", "مائة", "مئتان", "ثلاثمائة", "أربعمائة", "خمسمائة", "ستمائة", "سبعمائة", "ثمانمائة", "تسعمائة"]
        thousands = ["", "ألف", "ألفان", "آلاف", "مليون", "مليونان", "ملايين", "مليار", "ملياران", "مليارات"]
        
        def convert_three_digits(n):
            if n == 0:
                return ""
            elif n < 10:
                return units[n]
            elif n < 20:
                return "عشرة" if n == 10 else units[n-10] + " عشر"
            elif n < 100:
                return tens[n//10] if n % 10 == 0 else units[n%10] + " و" + tens[n//10]
            else:
                result = hundreds[n//100]
                if n % 100 != 0:
                    result += " و" + convert_three_digits(n % 100)
                return result
        
        if number == 0:
            return "صفر"
        
        parts = []
        # تحويل الجزء الصحيح
        integer_part = int(number)
        
        # مليارات
        if integer_part >= 1000000000:
            billions = integer_part // 1000000000
            parts.append(convert_three_digits(billions) + " مليار")
            integer_part %= 1000000000
        
        # ملايين
        if integer_part >= 1000000:
            millions = integer_part // 1000000
            parts.append(convert_three_digits(millions) + " مليون")
            integer_part %= 1000000
        
        # آلاف
        if integer_part >= 1000:
            thousands_val = integer_part // 1000
            parts.append(convert_three_digits(thousands_val) + " ألف")
            integer_part %= 1000
        
        # المئات
        if integer_part > 0:
            parts.append(convert_three_digits(integer_part))
        
        # الجزء العشري
        fractional_part = round((number - int(number)) * 100)
        fractional_words = ""
        if fractional_part > 0:
            fractional_words = " و" + convert_three_digits(fractional_part) + " قرشا"
        
        result = " و".join(parts) + " دينار" + fractional_words
        return result
    
    def clear_invoice(self):
        self.invoice_tree.delete(*self.invoice_tree.get_children())
        self.invoice_items = []
        self.total_amount = 0.0
        self.invoice_total.config(text="0.00")
        self.paid_var.set("")
        self.remaining_var.set("0.00")
        self.total_words_var.set("")
        self.item_counter = 1
        self.status_bar.config(text="تم مسح الفاتورة الحالية")
    
    def save_invoice(self):
        # التحقق من وجود عميل
        customer_str = self.customer_var.get()
        customer_id = self.customer_id_map.get(customer_str)
        payment_method = self.payment_method_var.get()
        if customer_id is None:
            messagebox.showerror("خطأ", "العميل المحدد غير موجود")
            return

        # التحقق من وجود منتجات في الفاتورة
        if not self.invoice_items:
            messagebox.showerror("خطأ", "لا توجد منتجات في الفاتورة")
            return
        
        invoice_date = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        
        # الحصول على المدفوع
        try:
            paid = float(self.paid_var.get() or 0)
            remaining = self.total_amount - paid
        except ValueError:
            paid = 0.0
            remaining = self.total_amount
        
        # تحديد حالة الفاتورة بناءً على المبلغ المتبقي
        if remaining == 0:
            invoice_status = 'خالص'
        elif remaining > 0:
            invoice_status = 'غير خالص'
        elif remaining < 0:
            invoice_status = 'دائن'

        note = self.notes_var.get() if self.notes_var.get() else "لا يوجد"

        try:
            conn = sqlite3.connect('wood_factory.db')
            cursor = conn.cursor()
            
            # الحصول على رقم الفاتورة التالي
            next_id = self.get_next_invoice_number()
            
            # إضافة الفاتورة مع تحديد ID يدوياً
            cursor.execute("INSERT INTO invoices (id, customer_id, date, total, paid, remaining, invoice_status, payment_method, notes) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                          (next_id, customer_id, invoice_date, self.total_amount, paid, remaining, invoice_status, payment_method, note))

            invoice_id = cursor.lastrowid
            
            # إضافة تفاصيل الفاتورة وتحديث المخزون
            for item in self.invoice_items:
                cursor.execute('''INSERT INTO invoice_details 
                                (invoice_id, product_id, unit, quantity, price, total)
                                VALUES (?, ?, ?, ?, ?, ?)''',
                            (invoice_id, item['product_id'], item['unit'], item['quantity'], 
                             item['price'], item['total']))
                
                # تحديث الكمية المتوفرة للمنتج (بدلاً من الكمية الأساسية)
                cursor.execute("UPDATE products SET available = available - ? WHERE id = ?", 
                            (item['quantity'], item['product_id']))
            
            conn.commit()
            messagebox.showinfo("نجاح", f"تم حفظ الفاتورة رقم #{invoice_id} بنجاح")
            self.clear_invoice()
            self.update_product_list()
            self.update_invoice_list()
            self.status_bar.config(text=f"تم حفظ الفاتورة رقم #{invoice_id}")
        except Exception as e:
            messagebox.showerror("خطأ", f"حدث خطأ أثناء حفظ الفاتورة: {str(e)}")
        finally:
            conn.close()


    
    def show_invoice_details(self, event):
        # الحصول على الفاتورة المحددة
        selected_item = self.invoices_tree.selection()
        if not selected_item:
            return
        
        item = self.invoices_tree.item(selected_item)
        invoice_id = item['values'][0]
        
        # جلب تفاصيل الفاتورة من قاعدة البيانات
        conn = sqlite3.connect('wood_factory.db')
        cursor = conn.cursor()
        
        # بيانات الفاتورة الأساسية
        cursor.execute('''SELECT invoices.id, invoices.date, customers.name, invoices.total, invoices.paid, invoices.remaining,
                       invoices.invoice_status, invoices.payment_method, invoices.notes
                       FROM invoices JOIN customers ON invoices.customer_id = customers.id
                       WHERE invoices.id = ?''', (invoice_id,))
        invoice_data = cursor.fetchone()
        
        # تفاصيل المنتجات
        cursor.execute('''SELECT products.name, invoice_details.unit, 
                       invoice_details.quantity, invoice_details.price, invoice_details.total 
                       FROM invoice_details 
                       JOIN products ON invoice_details.product_id = products.id
                       WHERE invoice_details.invoice_id = ?''', (invoice_id,))
        items = cursor.fetchall()
        conn.close()
        
        # بناء نص تفاصيل الفاتورة
        details_text = f"فاتورة رقم: {invoice_data[0]}\n"
        details_text += f"التاريخ: {invoice_data[1]}\n"
        details_text += f"العميل: {invoice_data[2]}\n"
        details_text += f"إجمالي الفاتورة: {invoice_data[3]:.2f}\n"
        details_text += f"المدفوع: {invoice_data[4]:.2f}\n"
        details_text += f"الباقي: {invoice_data[5]:.2f}\n"
        details_text += "="*70 + "\n"
        details_text += "الصنف\t\tالوحدة\tالكمية\tالسعر\tالإجمالي\n"
        details_text += "-"*70 + "\n"
        
        for i, item in enumerate(items, 1):
            details_text += f"{i}. {item[0]}\t\t{item[1]}\t{item[2]}\t{item[3]:.2f}\t{item[4]:.2f}\n"
        
        details_text += "="*70 + "\n"
        details_text += f"حالة الفاتورة: {invoice_data[6]}\n"
        details_text += f"طريقة الدفع: {invoice_data[7]}\n"
        details_text += f"ملاحظات: {invoice_data[8]}\n"

        # عرض التفاصيل
        self.invoice_details.config(state='normal')
        self.invoice_details.delete(1.0, 'end')
        self.invoice_details.insert('end', details_text)
        self.invoice_details.config(state='disabled')
        self.status_bar.config(text=f"عرض تفاصيل الفاتورة رقم #{invoice_id}")
    
    def cancel_invoice(self):
        """إلغاء الفاتورة (تغيير حالتها إلى ملغي)"""
        selected = self.invoices_tree.selection()
        if not selected:
            messagebox.showerror("خطأ", "يرجى تحديد فاتورة")
            return
            
        invoice_id = self.invoices_tree.item(selected)['values'][0]
        invoice_date = self.invoices_tree.item(selected)['values'][1]
        
        # تأكيد الإلغاء
        if not messagebox.askyesno("تأكيد الإلغاء", f"هل أنت متأكد من إلغاء الفاتورة رقم #{invoice_id} بتاريخ {invoice_date}؟"):
            return
        
        try:
            conn = sqlite3.connect('wood_factory.db')
            cursor = conn.cursor()

            # استعادة كمية المنتجات أولاً
            cursor.execute("SELECT product_id, quantity FROM invoice_details WHERE invoice_id = ?", (invoice_id,))
            items = cursor.fetchall()
            
            for product_id, quantity in items:
                cursor.execute("UPDATE products SET available = available + ? WHERE id = ?", 
                              (quantity, product_id))
            
            # تغيير حالة الفاتورة إلى "ملغي" 
            cursor.execute("UPDATE invoices SET invoice_status = 'ملغي' WHERE id = ?", (invoice_id,))

            
            conn.commit()
            messagebox.showinfo("نجاح", f"تم إلغاء الفاتورة رقم #{invoice_id} بنجاح")
            self.update_invoice_list()
            self.update_product_list()
            self.invoice_details.config(state='normal')
            self.invoice_details.delete(1.0, 'end')
            self.invoice_details.config(state='disabled')
            self.status_bar.config(text=f"تم إلغاء الفاتورة رقم #{invoice_id}")
        except Exception as e:
            messagebox.showerror("خطأ", f"حدث خطأ أثناء إلغاء الفاتورة: {str(e)}")
        finally:
            conn.close()

    
    def filter_customers(self, event=None):
        search_text = self.customer_search.get().lower()
        conn = sqlite3.connect('wood_factory.db')
        cursor = conn.cursor()
        cursor.execute("SELECT id, name, phone, address FROM customers WHERE name LIKE ?", (f'%{search_text}%',))
        all_customers = cursor.fetchall()
        conn.close()
        
        self.customer_tree.delete(*self.customer_tree.get_children())
        for customer in all_customers:
            self.customer_tree.insert('', 'end', values=customer)
    
    def filter_products(self, event=None):
        search_text = self.product_search.get().lower()
        conn = sqlite3.connect('wood_factory.db')
        cursor = conn.cursor()
        cursor.execute("SELECT products.id, products.name, unit, quantity, available, purchase_price, suppliers.name FROM products JOIN suppliers ON products.supplier_id = suppliers.id WHERE products.name LIKE ?", (f'%{search_text}%',))
        all_products = cursor.fetchall()
        conn.close()
        
        self.product_tree.delete(*self.product_tree.get_children())
        for product in all_products:
            self.product_tree.insert('', 'end', values=product)
    
    def filter_invoices(self, event=None):
        search_text = self.invoice_search.get().strip()
        from_date = self.from_date.get().strip()
        to_date = self.to_date.get().strip()
        invoice_status = self.invoice_status.get() 
        
        conn = sqlite3.connect('wood_factory.db')
        cursor = conn.cursor()
        
        query = '''SELECT invoices.id, invoices.date, customers.name, invoices.total, invoices.invoice_status
                   FROM invoices JOIN customers ON invoices.customer_id = customers.id
                   WHERE 1=1 '''
        params = []
        
        if search_text:
            query += " AND (invoices.id LIKE ? OR customers.name LIKE ?)"
            params.extend([f'%{search_text}%', f'%{search_text}%'])
        
        if from_date:
            query += " AND date(invoices.date) >= date(?)"
            params.append(from_date)
        
        if to_date:
            query += " AND date(invoices.date) <= date(?)"
            params.append(to_date)

        if invoice_status == "غير خالص":
            query += " AND invoices.invoice_status = 'غير خالص'"
        elif invoice_status == "خالص":
            query += " AND invoices.invoice_status = 'خالص'"
        elif invoice_status == "دائن":
            query += " AND invoices.invoice_status = 'دائن'"
        elif invoice_status == "ملغي":
            query += " AND invoices.invoice_status = 'ملغي'"

        query += " ORDER BY invoices.id DESC"
        
        cursor.execute(query, params)
        invoices = cursor.fetchall()
        conn.close()
        
        self.invoices_tree.delete(*self.invoices_tree.get_children())
        for inv in invoices:
            self.invoices_tree.insert('', 'end', values=inv)
    
    def reset_filter(self):
        self.invoice_search.delete(0, 'end')
        today = datetime.datetime.now()
        first_day = today.replace(day=1).strftime("%Y-%m-%d")
        last_day = today.strftime("%Y-%m-%d")
        
        self.from_date.delete(0, 'end')
        self.from_date.insert(0, first_day)
        
        self.to_date.delete(0, 'end')
        self.to_date.insert(0, last_day)
        self.invoice_status.set("لا شيء")
        
        self.filter_invoices()
        self.update_invoice_list()

    
    def edit_customer(self, event):
        selected = self.customer_tree.selection()
        if not selected:
            return
            
        customer_id = self.customer_tree.item(selected)['values'][0]
        customer_name = self.customer_tree.item(selected)['values'][1]
        customer_phone = self.customer_tree.item(selected)['values'][2]
        customer_address = self.customer_tree.item(selected)['values'][3]
        
        self.customer_name.delete(0, 'end')
        self.customer_phone.delete(0, 'end')
        self.customer_address.delete(0, 'end')
        
        self.customer_name.insert(0, customer_name)
        if customer_phone: self.customer_phone.insert(0, customer_phone)
        if customer_address: self.customer_address.insert(0, customer_address)
        
        self.editing_customer_id = customer_id
        self.status_bar.config(text=f"تحديث بيانات العميل: {customer_name}")
    
    
    def export_invoices(self):
        file_path = filedialog.asksaveasfilename(
            defaultextension=".csv",
            filetypes=[("ملفات CSV", "*.csv"), ("جميع الملفات", "*.*")],
            title="حفظ الفواتير كملف CSV"
        )
        
        if not file_path:
            return
        
        conn = sqlite3.connect('wood_factory.db')
        cursor = conn.cursor()
        cursor.execute('''SELECT invoices.id, invoices.date, customers.name, invoices.total 
                       FROM invoices JOIN customers ON invoices.customer_id = customers.id''')
        invoices = cursor.fetchall()
        conn.close()
        
        try:
            with open(file_path, 'w', newline='', encoding='utf-8') as file:
                writer = csv.writer(file)
                writer.writerow(['رقم الفاتورة', 'التاريخ', 'العميل', 'الإجمالي'])
                writer.writerows(invoices)
            
            messagebox.showinfo("نجاح", f"تم تصدير {len(invoices)} فاتورة إلى ملف:\n{file_path}")
        except Exception as e:
            messagebox.showerror("خطأ", f"فشل في التصدير: {str(e)}")
    
    def get_next_invoice_number(self):
        conn = sqlite3.connect('wood_factory.db')
        cursor = conn.cursor()
        cursor.execute("SELECT MAX(id) FROM invoices")
        last_id = cursor.fetchone()[0]
        conn.close()
        
        if last_id is None:
            return self.STARTING_INVOICE_NUMBER
        
        if last_id < self.STARTING_INVOICE_NUMBER:
            return self.STARTING_INVOICE_NUMBER
        
        return last_id + 1

    def get_next_customer_number(self):
        conn = sqlite3.connect('wood_factory.db')
        cursor = conn.cursor()
        cursor.execute("SELECT MAX(id) FROM customers")
        last_id = cursor.fetchone()[0]
        conn.close()
        
        if last_id is None:
            return self.STARTING_CUSTOMER_NUMBER

        if last_id < self.STARTING_CUSTOMER_NUMBER:
            return self.STARTING_CUSTOMER_NUMBER

        return last_id + 1

    def get_next_product_number(self):
        conn = sqlite3.connect('wood_factory.db')
        cursor = conn.cursor()
        cursor.execute("SELECT MAX(id) FROM products")
        last_id = cursor.fetchone()[0]
        conn.close()
        
        if last_id is None:
            return self.STARTING_PRODUCT_NUMBER

        if last_id < self.STARTING_PRODUCT_NUMBER:
            return self.STARTING_PRODUCT_NUMBER

        return last_id + 1
    
    def print_current_invoice(self):
        # التحقق من وجود منتجات في الفاتورة
        if not self.invoice_items:
            messagebox.showerror("خطأ", "لا توجد منتجات في الفاتورة للطباعة")
            return

        # إنشاء نافذة الطباعة
        print_window = tk.Toplevel(self.root)
        print_window.title("طباعة الفاتورة")
        print_window.geometry("800x900")
        print_window.configure(bg="white")

        # إطار الفاتورة
        invoice_frame = tk.Frame(print_window, bg="white", padx=20, pady=20)
        invoice_frame.pack(fill='both', expand=True)

        # رأس الفاتورة الجديد (Header)
        header_frame = tk.Frame(invoice_frame, bg="white")
        header_frame.pack(fill='x', pady=(0, 10))
        
        # إنشاء شبكة ثلاثية الأعمدة
        header_frame.columnconfigure(0, weight=1)  # عمود الهاتف
        header_frame.columnconfigure(1, weight=2)  # عمود الوسط
        header_frame.columnconfigure(2, weight=1)  # عمود الفاتورة

        # الجزء الأيسر: أرقام الهاتف
        left_header = tk.Frame(header_frame, bg="white")
        left_header.grid(row=0, column=0, sticky='nw', padx=10)
        tk.Label(left_header, text="0912118290", font=("Arial", 10), 
                bg="white", fg="black", anchor='w').pack(anchor='w')
        tk.Label(left_header, text="0922118290", font=("Arial", 10), 
                bg="white", fg="black", anchor='w').pack(anchor='w')
        
        # الجزء الأوسط: اسم الشركة والعنوان والشعار
        center_header = tk.Frame(header_frame, bg="white")
        center_header.grid(row=0, column=1, sticky='nsew')
        
        # إطار للشعار واسم الشركة (في نفس السطر)
        logo_name_frame = tk.Frame(center_header, bg="white")
        logo_name_frame.pack(pady=(0, 5))
        
        # الشعار على اليسار
        if self.logo_image:
            logo_label = tk.Label(logo_name_frame, image=self.logo_image, bg="white")
            logo_label.pack(side='right', padx=10)
        
        # اسم الشركة بجانب الشعار
        tk.Label(logo_name_frame, text="شركة السنديان", 
                font=("Arial", 16, "bold"), 
                bg="white", fg="#1a237e").pack(side='top', padx=10)
        
        # العنوان تحت اسم الشركة
        tk.Label(logo_name_frame, text="لاستيراد مواد البناء", 
                font=("Arial", 12, "bold"), 
                bg="white", fg="black").pack(side='bottom', padx=10)

        # الجزء الأيمن: رقم الفاتورة (في الأعلى)
        right_header = tk.Frame(header_frame, bg="white")
        right_header.grid(row=0, column=2, sticky='ne', padx=10)
        tk.Label(right_header, text="رقم الفاتورة:", font=("Arial", 10), 
                bg="white", fg="black", anchor='e').pack(anchor='e')
        tk.Label(right_header, text=str(self.get_next_invoice_number()), 
                font=("Arial", 10, "bold"), bg="white", fg="red", anchor='e').pack(anchor='e')

        separator = tk.Frame(invoice_frame, height=2, bg="#bdbdbd")  # لون رمادي
        separator.pack(fill='x', pady=10)

        # معلومات العميل والتاريخ
        info_frame = tk.Frame(invoice_frame, bg="white")
        info_frame.pack(fill='x', pady=10)
        customer_name = self.customer_var.get()
        tk.Label(info_frame, text=f"اسم الزبون: {customer_name}", 
                font=("Arial", 12, "bold"), bg="white", anchor='w').pack(side='left')

        today = datetime.datetime.now().strftime("%Y/%m/%d")
        tk.Label(info_frame, text=f"التاريخ: {today}", 
                font=("Arial", 12, "bold"), bg="white", anchor='e').pack(side='right')

        # جدول المنتجات
        table_frame = tk.Frame(invoice_frame, bg="white")
        table_frame.pack(fill='x', pady=10)
        
        # رؤوس الجدول (ترتيب من اليمين إلى اليسار: الرقم، الصنف، الكمية، سعر الوحدة، الإجمالي)
        headers = ["الإجمالي", "سعر الوحدة", "الكمية", "الصنف", "الرقم"]
        for col, header in enumerate(headers):
            label = tk.Label(table_frame, text=header, font=("Arial", 12, "bold"), bg="#f3f4f6", 
                            relief="groove", bd=1, padx=10, pady=5)
            label.grid(row=0, column=col, sticky='nsew')
        
        # محتويات الجدول
        for row, item in enumerate(self.invoice_items, 1):

            # العمود 4: الإجمالي
            tk.Label(table_frame, text=f"{item['total']:.3f}", font=("Arial", 12), bg="white", 
                    relief="groove", bd=1, padx=10, pady=5).grid(row=row, column=0, sticky='nsew')
            
            # العمود 3: سعر الوحدة
            tk.Label(table_frame, text=f"{item['price']:.3f}", font=("Arial", 12), bg="white", 
                    relief="groove", bd=1, padx=10, pady=5).grid(row=row, column=1, sticky='nsew')

            # العمود 2: الكمية
            tk.Label(table_frame, text=str(item['quantity']), font=("Arial", 12), bg="white", 
                    relief="groove", bd=1, padx=10, pady=5).grid(row=row, column=2, sticky='nsew')

            # العمود 1: الصنف
            tk.Label(table_frame, text=item['product_name'], font=("Arial", 12), bg="white", 
                    relief="groove", bd=1, padx=10, pady=5).grid(row=row, column=3, sticky='nsew')

            # العمود 0: الرقم (أول عمود من اليمين)
            tk.Label(table_frame, text=str(row), font=("Arial", 12), bg="white", 
                    relief="groove", bd=1, padx=10, pady=5).grid(row=row, column=4, sticky='nsew')
        
        # إضافة صفوف فارغة لملء الجدول (5 صفوف)
        empty_rows = 5
        start_empty = len(self.invoice_items) + 1
        
        # ضبط أوزان الصفوف والأعمدة
        for i in range(start_empty + empty_rows):
            table_frame.grid_rowconfigure(i, weight=1)
        for i in range(5):
            table_frame.grid_columnconfigure(i, weight=1, uniform="col")  # تجعل الأعمدة متساوية

        # إطار الإجماليات (Totals) - أسفل الجدول الرئيسي على اليسار
        totals_frame = tk.Frame(invoice_frame, bg="white")
        totals_frame.pack(fill='x', pady=10)
        
        # خلية المجموع بالحروف على اليسار
        words_frame = tk.Frame(totals_frame, bg="white")
        words_frame.pack(side='right')
        
        # جدول المجموع بالحروف
        words_table = tk.Frame(words_frame, bg="white")
        words_table.pack()
        
        # خلية "المجموع بالحروف"
        tk.Label(words_table, text="المجموع بالحروف", font=("Arial", 12, "bold"), 
                bg="#f3f4f6", fg="black", 
                relief="groove", bd=1, padx=10, pady=5).grid(row=0, column=0, sticky='nsew')
        
        # خلية النص
        total_words = self.number_to_arabic_words(self.total_amount)
        tk.Label(words_table, text=total_words, font=("Arial", 14),  # حجم أصغر ليتسع
                bg="white", fg="black", 
                relief="groove", bd=1, padx=10, pady=5).grid(row=0, column=1, sticky='nsew')
        
        # جعل الأعمدة في words_table قابلة للتوسع
        words_table.columnconfigure(0, weight=1)
        words_table.columnconfigure(1, weight=1)  # العمود الثاني أكبر
        
        # جدول الإجماليات على اليمين
        totals_table_frame = tk.Frame(totals_frame, bg="white")
        totals_table_frame.pack(side='left')

        totals_table = tk.Frame(totals_table_frame, bg="white")
        totals_table.pack()
        
        labels = ["الإجمالي", "المدفوع", "المتبقي"]
        values = [
            f"{self.total_amount:.3f}",
            f"{float(self.paid_var.get() or 0):.3f}",
            f"{float(self.remaining_var.get() or 0):.3f}"
        ]
        
        for row, (label, value) in enumerate(zip(labels, values)):
            # عنوان الصف
            tk.Label(totals_table, text=label, font=("Arial", 12, "bold"), 
                    bg="#f3f4f6", fg="black", 
                    relief="groove", bd=1, padx=10, pady=5).grid(row=row, column=0, sticky='nsew')
            
            # قيمة الصف
            tk.Label(totals_table, text=value, font=("Arial", 12), 
                    bg="white", fg="black", 
                    relief="groove", bd=1, padx=10, pady=5).grid(row=row, column=1, sticky='nsew')

        # التواقيع: على اليمين
        signature_frame = tk.Frame(invoice_frame, bg="white")
        signature_frame.pack(fill='x', anchor='e', pady=10)
        
        sign_inner_frame = tk.Frame(signature_frame, bg="white")
        sign_inner_frame.pack(side='right', padx=50)
        
        tk.Label(sign_inner_frame, text="التوقيع", font=("Arial", 12), 
                bg="white", fg="black").pack(anchor='e')
        
        # خط للتوقيع
        tk.Frame(sign_inner_frame, height=2, bg="black", width=150).pack(anchor='e')

        separator = tk.Frame(invoice_frame, height=2, bg="#bdbdbd")  # لون رمادي
        separator.pack(fill='x', pady=10)

        address_frame = tk.Frame(invoice_frame, bg="white")
        address_frame.pack()
        tk.Label(address_frame, text="العنوان/ تاجوراء - طريق الساحلي مقابل مصرف شمال افريقيا", 
                font=("Arial", 14), 
                bg="white", fg="black").pack()
        # زر الطباعة الفعلية
        print_btn = tk.Button(print_window, text="طباعة الفاتورة", font=("Arial", 14), 
                            bg="#1a237e", fg="white", padx=20, pady=10,
                            command=lambda: self.actual_print(is_current=True))
        print_btn.pack(pady=20)

        
    
    def print_selected_invoice(self):
        selected = self.invoices_tree.selection()
        if not selected:
            messagebox.showerror("خطأ", "يرجى تحديد فاتورة للطباعة")
            return
            
        invoice_id = self.invoices_tree.item(selected)['values'][0]
        
        # جلب بيانات الفاتورة من قاعدة البيانات
        conn = sqlite3.connect('wood_factory.db')
        cursor = conn.cursor()
        
        # بيانات الفاتورة الأساسية
        cursor.execute('''SELECT invoices.id, invoices.date, customers.name, invoices.total, invoices.paid, invoices.remaining 
                       FROM invoices JOIN customers ON invoices.customer_id = customers.id
                       WHERE invoices.id = ?''', (invoice_id,))
        invoice_data = cursor.fetchone()
        
        # تفاصيل المنتجات
        cursor.execute('''SELECT products.name, invoice_details.quantity, 
                       invoice_details.price, invoice_details.total 
                       FROM invoice_details 
                       JOIN products ON invoice_details.product_id = products.id
                       WHERE invoice_details.invoice_id = ?''', (invoice_id,))
        items = cursor.fetchall()
        conn.close()
        
        if not invoice_data or not items:
            messagebox.showerror("خطأ", "لا توجد بيانات كافية للفاتورة المحددة")
            return
        
        # إنشاء نافذة الطباعة
        print_window = tk.Toplevel(self.root)
        print_window.title("طباعة الفاتورة")
        print_window.geometry("800x800")
        print_window.configure(bg="white")

        # إطار الفاتورة
        invoice_frame = tk.Frame(print_window, bg="white", padx=20, pady=20)
        invoice_frame.pack(fill='both', expand=True)

        # رأس الفاتورة الجديد (Header)
        header_frame = tk.Frame(invoice_frame, bg="white")
        header_frame.pack(fill='x', pady=(0, 10))
        
        # إنشاء شبكة ثلاثية الأعمدة
        header_frame.columnconfigure(0, weight=1)  # عمود الهاتف
        header_frame.columnconfigure(1, weight=2)  # عمود الوسط
        header_frame.columnconfigure(2, weight=1)  # عمود الفاتورة

        # الجزء الأيسر: أرقام الهاتف
        left_header = tk.Frame(header_frame, bg="white")
        left_header.grid(row=0, column=0, sticky='nw', padx=10)
        tk.Label(left_header, text="0912118290", font=("Arial", 10), 
                bg="white", fg="black", anchor='w').pack(anchor='w')
        tk.Label(left_header, text="0922118290", font=("Arial", 10), 
                bg="white", fg="black", anchor='w').pack(anchor='w')
        
        # الجزء الأوسط: اسم الشركة والعنوان والشعار
        center_header = tk.Frame(header_frame, bg="white")
        center_header.grid(row=0, column=1, sticky='nsew')
        
        # إطار للشعار واسم الشركة (في نفس السطر)
        logo_name_frame = tk.Frame(center_header, bg="white")
        logo_name_frame.pack(pady=(0, 5))
        
        # الشعار على اليسار
        if self.logo_image:
            logo_label = tk.Label(logo_name_frame, image=self.logo_image, bg="white")
            logo_label.pack(side='right', padx=10)
        
        # اسم الشركة بجانب الشعار
        tk.Label(logo_name_frame, text="شركة السنديان", 
                font=("Arial", 16, "bold"), 
                bg="white", fg="#1a237e").pack(side='top', padx=10)
        
        # العنوان تحت اسم الشركة
        tk.Label(logo_name_frame, text="لاستيراد مواد البناء", 
                font=("Arial", 12, "bold"), 
                bg="white", fg="black").pack(side='bottom', padx=10)

        # الجزء الأيمن: رقم الفاتورة (في الأعلى)
        right_header = tk.Frame(header_frame, bg="white")
        right_header.grid(row=0, column=2, sticky='ne', padx=10)
        tk.Label(right_header, text="رقم الفاتورة:", font=("Arial", 10), 
                bg="white", fg="black", anchor='e').pack(anchor='e')
        tk.Label(right_header, text=str(invoice_data[0]), 
                font=("Arial", 10, "bold"), bg="white", fg="red", anchor='e').pack(anchor='e')
        
        separator = tk.Frame(invoice_frame, height=2, bg="#bdbdbd")  # لون رمادي
        separator.pack(fill='x', pady=10)

        # معلومات العميل والتاريخ
        info_frame = tk.Frame(invoice_frame, bg="white")
        info_frame.pack(fill='x', pady=10)
        tk.Label(info_frame, text=f"اسم الزبون: {invoice_data[2]}", 
                font=("Arial", 12, "bold"), bg="white", anchor='w').pack(side='left')

        tk.Label(info_frame, text=f"التاريخ: {invoice_data[1]}", 
                font=("Arial", 12, "bold"), bg="white", anchor='e').pack(side='right')

        # جدول المنتجات
        table_frame = tk.Frame(invoice_frame, bg="white")
        table_frame.pack(fill='x', pady=10)
        
        # رؤوس الجدول (ترتيب من اليمين إلى اليسار: الرقم، الصنف، الكمية، سعر الوحدة، الإجمالي)
        headers = ["الإجمالي", "سعر الوحدة", "الكمية", "الصنف", "الرقم"]
        for col, header in enumerate(headers):
            label = tk.Label(table_frame, text=header, font=("Arial", 12, "bold"), bg="#f3f4f6", 
                            relief="groove", bd=1, padx=10, pady=5)
            label.grid(row=0, column=col, sticky='nsew')
        
        # محتويات الجدول
        for row, item in enumerate(items, 1):

            # العمود 4: الإجمالي
            tk.Label(table_frame, text=f"{item[3]:.3f}", font=("Arial", 12), bg="white", 
                    relief="groove", bd=1, padx=10, pady=5).grid(row=row, column=0, sticky='nsew')
            
            # العمود 3: سعر الوحدة
            tk.Label(table_frame, text=f"{item[2]:.3f}", font=("Arial", 12), bg="white", 
                    relief="groove", bd=1, padx=10, pady=5).grid(row=row, column=1, sticky='nsew')

            # العمود 2: الكمية
            tk.Label(table_frame, text=str(item[1]), font=("Arial", 12), bg="white", 
                    relief="groove", bd=1, padx=10, pady=5).grid(row=row, column=2, sticky='nsew')

            # العمود 1: الصنف
            tk.Label(table_frame, text=item[0], font=("Arial", 12), bg="white", 
                    relief="groove", bd=1, padx=10, pady=5).grid(row=row, column=3, sticky='nsew')

            # العمود 0: الرقم (أول عمود من اليمين)
            tk.Label(table_frame, text=str(row), font=("Arial", 12), bg="white", 
                    relief="groove", bd=1, padx=10, pady=5).grid(row=row, column=4, sticky='nsew')
        
        # إضافة صفوف فارغة لملء الجدول (5 صفوف)
        empty_rows = 5
        start_empty = len(items) + 1
        
        # ضبط أوزان الصفوف والأعمدة
        for i in range(start_empty + empty_rows):
            table_frame.grid_rowconfigure(i, weight=1)
        for i in range(5):
            table_frame.grid_columnconfigure(i, weight=1, uniform="col")  # تجعل الأعمدة متساوية

        # إطار الإجماليات (Totals) - أسفل الجدول الرئيسي على اليسار
        totals_frame = tk.Frame(invoice_frame, bg="white")
        totals_frame.pack(fill='x', pady=10)
        
        # خلية المجموع بالحروف على اليسار
        words_frame = tk.Frame(totals_frame, bg="white")
        words_frame.pack(side='right')
        
        # جدول المجموع بالحروف
        words_table = tk.Frame(words_frame, bg="white")
        words_table.pack()
        
        # خلية "المجموع بالحروف"
        tk.Label(words_table, text="المجموع بالحروف", font=("Arial", 12, "bold"), 
                bg="#f3f4f6", fg="black", 
                relief="groove", bd=1, padx=10, pady=5).grid(row=0, column=0, sticky='nsew')
        
        # خلية النص
        total_words = self.number_to_arabic_words(invoice_data[3])
        tk.Label(words_table, text=total_words, font=("Arial", 14),  # حجم أصغر ليتسع
                bg="white", fg="black", 
                relief="groove", bd=1, padx=10, pady=5).grid(row=0, column=1, sticky='nsew')
        
        # جعل الأعمدة في words_table قابلة للتوسع
        words_table.columnconfigure(0, weight=1)
        words_table.columnconfigure(1, weight=1)  # العمود الثاني أكبر
        
        # جدول الإجماليات على اليمين
        totals_table_frame = tk.Frame(totals_frame, bg="white")
        totals_table_frame.pack(side='left')

        totals_table = tk.Frame(totals_table_frame, bg="white")
        totals_table.pack()
        
        labels = ["الإجمالي", "المدفوع", "المتبقي"]
        values = [
            f"{invoice_data[3]:.3f}",
            f"{invoice_data[4]:.3f}",
            f"{invoice_data[5]:.3f}"
        ]
        
        for row, (label, value) in enumerate(zip(labels, values)):
            # عنوان الصف
            tk.Label(totals_table, text=label, font=("Arial", 12, "bold"), 
                    bg="#f3f4f6", fg="black", 
                    relief="groove", bd=1, padx=10, pady=5).grid(row=row, column=0, sticky='nsew')
            
            # قيمة الصف
            tk.Label(totals_table, text=value, font=("Arial", 12), 
                    bg="white", fg="black", 
                    relief="groove", bd=1, padx=10, pady=5).grid(row=row, column=1, sticky='nsew')

        # التواقيع: على اليمين
        signature_frame = tk.Frame(invoice_frame, bg="white")
        signature_frame.pack(fill='x', anchor='e', pady=10)
        
        sign_inner_frame = tk.Frame(signature_frame, bg="white")
        sign_inner_frame.pack(side='right', padx=50)
        
        tk.Label(sign_inner_frame, text="التوقيع", font=("Arial", 12), 
                bg="white", fg="black").pack(anchor='e')
        
        # خط للتوقيع
        tk.Frame(sign_inner_frame, height=2, bg="black", width=150).pack(anchor='e')

        separator = tk.Frame(invoice_frame, height=2, bg="#bdbdbd")  # لون رمادي
        separator.pack(fill='x', pady=10)

        address_frame = tk.Frame(invoice_frame, bg="white")
        address_frame.pack()
        tk.Label(address_frame, text="العنوان/ تاجوراء - طريق الساحلي مقابل مصرف شمال افريقيا", 
                font=("Arial", 14), 
                bg="white", fg="black").pack()
        # زر الطباعة الفعلية
        print_btn = tk.Button(print_window, text="طباعة الفاتورة", font=("Arial", 14), 
                            bg="#1a237e", fg="white", padx=20, pady=10,
                            command=lambda: self.actual_print(invoice_id=invoice_id))
        print_btn.pack(pady=20)

    def generate_invoice_pdf(self, file_path, invoice_data, items, is_current=False):
        """إنشاء ملف PDF للفاتورة بنفس تنسيق الواجهة"""
        try:
            # إنشاء مستند PDF
            c = canvas.Canvas(file_path, pagesize=letter)
            width, height = letter
            
            # إعداد الخطوط العربية
            try:
                pdfmetrics.registerFont(TTFont('Arabic', 'arial.ttf'))
                c.setFont("Arabic", 12)
            except:
                c.setFont("Helvetica", 12)
            
            # إعداد الألوان
            header_color = "#1a237e"
            bg_color = "#f3f4f6"
            
            # رأس الفاتورة (Header)
            c.setFillColor(header_color)
            c.setFont("Arabic-Bold", 16)
            
            # أرقام الهاتف (الجزء الأيسر)
            c.drawString(50, height - 50, get_display(arabic_reshaper.reshape("0912118290")))
            c.drawString(50, height - 70, get_display(arabic_reshaper.reshape("0922118290")))
            
             
            logo_x = width - 150  # الموضع الأفقي من اليمين
            logo_y = height - 70  # الموضع الرأسي من الأعلى
            logo_width = 40       # حجم أصغر للعرض
            logo_height = 40      # حجم أصغر للارتفاع
            
            # إضافة شعار الشركة
            if os.path.exists(self.logo_path):
                c.drawImage(self.logo_path, logo_x - 110, logo_y - 10, 
                          width=logo_width, height=logo_height + 10, 
                          preserveAspectRatio=True)
            
            # اسم الشركة بجانب الشعار
            c.setFont("Arabic-Bold", 16)
            company_name = "شركة السنديان"
            # حساب موقع النص بجوار الشعار
            text_x = logo_x - 150  # 150 بكسل يسار الشعار
            text_y = logo_y + 20   # أسفل قليلاً من الشعار
            c.drawString(text_x - 40, text_y, get_display(arabic_reshaper.reshape(company_name)))
            c.setFont("Arabic", 12)
            c.drawString(text_x - 40, text_y - 20, get_display(arabic_reshaper.reshape("لاستيراد مواد البناء")))

            # رقم الفاتورة (الجزء الأيمن)
            c.setFont("Arabic", 14)
            c.drawRightString(width - 50, height - 50, get_display(arabic_reshaper.reshape("رقم الفاتورة:")))
            c.setFont("Arabic-Bold", 14)
            c.setFillColor(colors.red)
            c.drawRightString(width - 50, height - 70, str(invoice_data['id']))
            c.setFillColor(colors.black)
            
            # خط فاصل
            c.setStrokeColor(colors.grey)
            c.line(50, height - 90, width - 50, height - 90)
            
            # معلومات العميل والتاريخ
            c.setFont("Arabic-Bold", 12)
            c.drawString(50, height - 120, get_display(arabic_reshaper.reshape(f"اسم الزبون: {invoice_data['customer']}")))
            c.drawRightString(width - 50, height - 120, get_display(arabic_reshaper.reshape(f"التاريخ: {invoice_data['date']}")))
            
            # جدول المنتجات
            table_y = height - 170
            col_widths = [100, 80, 60, 255, 40]  # تم تعديل عرض الأعمدة
            
            # عناوين الأعمدة
            headers = ["الإجمالي", "سعر الوحدة", "الكمية", "الصنف", "الرقم"]
            c.setFillColor(bg_color)
            c.setFont("Arabic-Bold", 12)
            
            # رسم رؤوس الأعمدة
            for i, header in enumerate(headers):
                x_pos = 50 + sum(col_widths[:i])
                if i == len(headers) - 1:
                    c.setFillColor(colors.white)
                else:
                    c.setFillColor(bg_color)
                c.rect(x_pos, table_y, col_widths[i], 30, fill=1, stroke=1)
                c.setFillColor(colors.black)
                c.drawCentredString(x_pos + col_widths[i]/2, table_y + 10, get_display(arabic_reshaper.reshape(header)))
                c.setFillColor(bg_color)
            
            # بيانات المنتجات
            c.setFont("Arabic", 12)
            for row, item in enumerate(items):
                y_pos = table_y - 30 - (row * 30)
                
                # خلفية الصف
                c.setFillColor(colors.white)
                c.rect(50, y_pos, sum(col_widths), 30, fill=1, stroke=1)
                c.setFillColor(colors.black)
                
                # بيانات الخلايا
                c.drawCentredString(50 + col_widths[0]/2, y_pos + 10, 
                                f"{item['total']:.3f}")
                c.drawCentredString(50 + col_widths[0] + col_widths[1]/2, y_pos + 10, 
                                f"{item['price']:.3f}")
                c.drawCentredString(50 + col_widths[0] + col_widths[1] + col_widths[2]/2, y_pos + 10, 
                                str(item['quantity']))
                c.drawCentredString(50 + col_widths[0] + col_widths[1] + col_widths[2] + col_widths[3]/2, y_pos + 10, 
                                get_display(arabic_reshaper.reshape(item['product_name'])))                
                c.drawCentredString(50 + col_widths[0] + col_widths[1] + col_widths[2] + col_widths[3] + col_widths[4]/2, y_pos + 10, str(row + 1))
                x = 50
                for w in col_widths[:-1]:
                    x += w
                    c.setStrokeColor(colors.grey)
                    c.line(x, y_pos, x, y_pos + 30)
            
            # حساب موضع الإجماليات (أسفل الجدول الرئيسي مع مسافة كافية)
            totals_start_y = table_y - 30 - (len(items)) * 30 - 20
            
            # جدول الإجماليات (الجزء الأيسر)
            totals_table_y = totals_start_y
            labels = ["الإجمالي", "المدفوع", "المتبقي"]
            values = [
                f"{invoice_data['total']:.3f}",
                f"{invoice_data['paid']:.3f}",
                f"{invoice_data['remaining']:.3f}"
            ]

            c.setFont("Arabic-Bold", 12)
            for i, (label, value) in enumerate(zip(labels, values)):
                y_pos = totals_table_y - (i * 30)
                # القيمة على اليسار
                c.setFillColor(colors.white)
                c.rect(50, y_pos, 100, 30, fill=1, stroke=1)
                c.setFillColor(colors.black)
                c.drawString(60, y_pos + 10, value)
                # النص على اليمين
                c.setFillColor(bg_color)
                c.rect(150, y_pos, 100, 30, fill=1, stroke=1)
                c.setFillColor(colors.black)
                c.drawRightString(240, y_pos + 10, get_display(arabic_reshaper.reshape(label)))

            # المجموع بالحروف (الجزء الأيمن)
            words_label = "المجموع بالحروف"
            total_words = invoice_data['total_words']

            c.setFillColor(bg_color)
            c.rect(width - 200, totals_start_y - 15, 190, 45, fill=1, stroke=1)
            c.setFillColor(colors.black)
            c.setFont("Arabic-Bold", 12)
            c.drawRightString(width - 11, totals_start_y + 10, get_display(arabic_reshaper.reshape(words_label)))

            c.setFillColor(colors.white)
            c.rect(50 + 230, totals_start_y - 15, width - 250 - 113, 45, fill=1, stroke=1)
            c.setFillColor(colors.black)
            c.setFont("Arabic", 12)
            if len(total_words) > 52:
                lines = self.wrap_arabic_text(total_words, 52).split('\n')
                for line in lines:
                    c.drawRightString(width - 85 - 2, totals_start_y + 10, get_display(arabic_reshaper.reshape(line)))
                    totals_start_y -= 15
            else:
                c.drawRightString(width - 85 - 2, totals_start_y + 10, get_display(arabic_reshaper.reshape(total_words)))

            # التوقيع
            c.setFont("Arabic", 12)
            c.drawRightString(width - 100, totals_table_y - 120, get_display(arabic_reshaper.reshape("التوقيع:")))
            c.setStrokeColor(colors.black)
            c.line(width - 150, totals_table_y - 140, width - 50, totals_table_y - 140)
            
            # خط فاصل سفلي
            c.setStrokeColor(colors.grey)
            c.line(50, totals_table_y - 170, width - 50, totals_table_y - 170)
            
            # إضافة العنوان تحت الخط السفلي
            c.setFont("Arabic-Bold", 14)
            c.setFillColor(header_color)
            c.drawCentredString(width / 2, totals_table_y - 190, get_display(arabic_reshaper.reshape("العنوان / تاجوراء - طريق الساحلي مقابل مصرف شمال افريقيا")))
            
            # حفظ الملف
            c.save()
            return True
        except Exception as e:
            messagebox.showerror("خطأ", f"فشل في إنشاء الفاتورة: {str(e)}")
            return False

    def actual_print(self, invoice_id=None, is_current=False):
        """طباعة الفاتورة إلى ملف PDF ثم فتحه"""
        try:
            # جمع بيانات الفاتورة
            if is_current:
                # فاتورة قيد الإنشاء
                customer_str = self.customer_var.get()
                if not customer_str:
                    messagebox.showerror("خطأ", "يرجى اختيار عميل")
                    return
                
                invoice_data = {
                    'id': self.get_next_invoice_number(),
                    'date': datetime.datetime.now().strftime("%Y-%m-%d"),
                    'customer': customer_str,
                    'total': self.total_amount,
                    'paid': float(self.paid_var.get() or 0),
                    'remaining': float(self.remaining_var.get() or 0),
                    'total_words': self.total_words_var.get()
                }
                items = self.invoice_items
            else:
                # فاتورة محفوظة
                conn = sqlite3.connect('wood_factory.db')
                cursor = conn.cursor()
                cursor.execute('''SELECT invoices.id, invoices.date, customers.name, 
                                invoices.total, invoices.paid, invoices.remaining 
                                FROM invoices JOIN customers ON invoices.customer_id = customers.id
                                WHERE invoices.id = ?''', (invoice_id,))
                inv_data = cursor.fetchone()
                
                cursor.execute('''SELECT products.name, invoice_details.quantity, 
                                invoice_details.price, invoice_details.total 
                                FROM invoice_details 
                                JOIN products ON invoice_details.product_id = products.id
                                WHERE invoice_details.invoice_id = ?''', (invoice_id,))
                db_items = cursor.fetchall()
                conn.close()
                
                if not inv_data or not db_items:
                    messagebox.showerror("خطأ", "لا توجد بيانات كافية للفاتورة المحددة")
                    return
                
                invoice_data = {
                    'id': inv_data[0],
                    'date': inv_data[1],
                    'customer': inv_data[2],
                    'total': inv_data[3],
                    'paid': inv_data[4],
                    'remaining': inv_data[5],
                    'total_words': self.number_to_arabic_words(inv_data[3])
                }
                
                items = [{
                    'product_name': item[0],
                    'quantity': item[1],
                    'price': item[2],
                    'total': item[3]
                } for item in db_items]
            
            # إنشاء ملف PDF مؤقت
            temp_dir = tempfile.gettempdir()
            file_path = os.path.join(temp_dir, f"invoice_{invoice_data['id']}.pdf")
            
            # إنشاء الفاتورة
            if self.generate_invoice_pdf(file_path, invoice_data, items, is_current):
                # فتح الملف باستخدام البرنامج الافتراضي
                webbrowser.open(file_path)
                self.status_bar.config(text=f"تم إنشاء الفاتورة: {file_path}")
        except Exception as e:
            messagebox.showerror("خطأ", f"فشل في الطباعة: {str(e)}")

# تشغيل التطبيق
if __name__ == "__main__":
    root = tk.Tk()
    app = AdvancedWoodFactoryApp(root)
    root.mainloop()