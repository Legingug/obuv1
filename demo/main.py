import sqlite3
import os
import shutil
from datetime import datetime

DB_NAME = "shoe_store.db"

def init_db():
    """Создаёт все таблицы. Запускать один раз в начале."""
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    
    # Роли пользователей
    c.execute('''CREATE TABLE IF NOT EXISTS roles (
        id INTEGER PRIMARY KEY,
        name TEXT UNIQUE NOT NULL
    )''')
    
    # Пользователи
    c.execute('''CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        login TEXT UNIQUE NOT NULL,
        password TEXT NOT NULL,
        full_name TEXT NOT NULL,
        role_id INTEGER NOT NULL,
        FOREIGN KEY (role_id) REFERENCES roles(id)
    )''')
    
    # Категории
    c.execute('''CREATE TABLE IF NOT EXISTS categories (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL
    )''')
    
    # Производители
    c.execute('''CREATE TABLE IF NOT EXISTS manufacturers (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL
    )''')
    
    # Поставщики
    c.execute('''CREATE TABLE IF NOT EXISTS suppliers (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL
    )''')
    
    # Товары
    c.execute('''CREATE TABLE IF NOT EXISTS products (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        category_id INTEGER,
        description TEXT,
        manufacturer_id INTEGER,
        supplier_id INTEGER,
        price REAL NOT NULL,
        unit TEXT,
        stock_quantity INTEGER DEFAULT 0,
        discount REAL DEFAULT 0,
        image_path TEXT,
        FOREIGN KEY (category_id) REFERENCES categories(id),
        FOREIGN KEY (manufacturer_id) REFERENCES manufacturers(id),
        FOREIGN KEY (supplier_id) REFERENCES suppliers(id)
    )''')
    
    # Статусы заказов
    c.execute('''CREATE TABLE IF NOT EXISTS order_statuses (
        id INTEGER PRIMARY KEY,
        name TEXT UNIQUE NOT NULL
    )''')
    
    # Заказы
    c.execute('''CREATE TABLE IF NOT EXISTS orders (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        article TEXT UNIQUE NOT NULL,
        status_id INTEGER NOT NULL,
        pickup_address TEXT,
        order_date TEXT,
        delivery_date TEXT,
        FOREIGN KEY (status_id) REFERENCES order_statuses(id)
    )''')
    
    # Позиции заказа
    c.execute('''CREATE TABLE IF NOT EXISTS order_items (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        order_id INTEGER NOT NULL,
        product_id INTEGER NOT NULL,
        quantity INTEGER NOT NULL,
        FOREIGN KEY (order_id) REFERENCES orders(id) ON DELETE CASCADE,
        FOREIGN KEY (product_id) REFERENCES products(id)
    )''')
    
    # Заполняем справочники
    c.execute("INSERT OR IGNORE INTO roles VALUES (1,'Гость'), (2,'Клиент'), (3,'Менеджер'), (4,'Администратор')")
    c.execute("INSERT OR IGNORE INTO order_statuses VALUES (1,'Новый'), (2,'В обработке'), (3,'В доставке'), (4,'Выполнен'), (5,'Отменен')")
    
    # Тестовые данные (для демо)
    c.execute("INSERT OR IGNORE INTO users (login, password, full_name, role_id) VALUES ('admin','admin','Иванов И.И.',4)")
    c.execute("INSERT OR IGNORE INTO users (login, password, full_name, role_id) VALUES ('manager','manager','Петров П.П.',3)")
    c.execute("INSERT OR IGNORE INTO users (login, password, full_name, role_id) VALUES ('client','client','Сидоров С.С.',2)")
    
    # Тестовые товары
    c.execute("INSERT OR IGNORE INTO categories (id, name) VALUES (1,'Кроссовки'), (2,'Ботинки'), (3,'Туфли')")
    c.execute("INSERT OR IGNORE INTO manufacturers (id, name) VALUES (1,'Nike'), (2,'Adidas'), (3,'Timberland')")
    c.execute("INSERT OR IGNORE INTO suppliers (id, name) VALUES (1,'ООО Спорт'), (2,'ООО Мода')")
    
    c.execute('''INSERT OR IGNORE INTO products 
        (id, name, category_id, description, manufacturer_id, supplier_id, price, unit, stock_quantity, discount, image_path)
        VALUES 
        (1,'Air Max',1,'Спортивные кроссовки',1,1,9990.00,'пар',15,20,'assets/picture.png'),
        (2,'Superstar',1,'Классические кроссовки',2,1,7990.00,'пар',0,10,'assets/picture.png'),
        (3,'Classic Boot',2,'Зимние ботинки',3,2,12990.00,'пар',8,0,'assets/picture.png')''')
    
    conn.commit()
    conn.close()

def get_connection():
    return sqlite3.connect(DB_NAME)

# ===== ПОЛЬЗОВАТЕЛИ =====
def auth_user(login, password):
    conn = get_connection()
    c = conn.cursor()
    c.execute("""SELECT u.id, u.login, u.full_name, r.name as role 
                 FROM users u JOIN roles r ON u.role_id = r.id 
                 WHERE u.login=? AND u.password=?""", (login, password))
    user = c.fetchone()
    conn.close()
    return user  # (id, login, full_name, role) или None

# ===== ТОВАРЫ =====
def get_products(search="", supplier_id=None, sort_by=None, sort_order="ASC"):
    conn = get_connection()
    c = conn.cursor()
    
    query = """SELECT p.id, p.name, c.name as category, p.description, 
                      m.name as manufacturer, s.name as supplier,
                      p.price, p.unit, p.stock_quantity, p.discount, p.image_path
               FROM products p
               LEFT JOIN categories c ON p.category_id = c.id
               LEFT JOIN manufacturers m ON p.manufacturer_id = m.id
               LEFT JOIN suppliers s ON p.supplier_id = s.id
               WHERE 1=1"""
    params = []
    
    if search:
        query += """ AND (p.name LIKE ? OR p.description LIKE ? OR c.name LIKE ? 
                         OR m.name LIKE ? OR s.name LIKE ?)"""
        like = f"%{search}%"
        params.extend([like]*5)
    
    if supplier_id:
        query += " AND p.supplier_id=?"
        params.append(supplier_id)
    
    if sort_by:
        query += f" ORDER BY p.{sort_by} {sort_order}"
    
    c.execute(query, params)
    rows = c.fetchall()
    conn.close()
    return rows

def get_product_by_id(product_id):
    conn = get_connection()
    c = conn.cursor()
    c.execute("SELECT * FROM products WHERE id=?", (product_id,))
    row = c.fetchone()
    conn.close()
    return row

def add_product(data):
    """data = (name, category_id, description, manufacturer_id, supplier_id, 
               price, unit, stock_quantity, discount, image_path)"""
    conn = get_connection()
    c = conn.cursor()
    c.execute("""INSERT INTO products 
        (name, category_id, description, manufacturer_id, supplier_id, 
         price, unit, stock_quantity, discount, image_path)
        VALUES (?,?,?,?,?,?,?,?,?,?)""", data)
    conn.commit()
    conn.close()

def update_product(product_id, data):
    conn = get_connection()
    c = conn.cursor()
    c.execute("""UPDATE products SET 
        name=?, category_id=?, description=?, manufacturer_id=?, supplier_id=?,
        price=?, unit=?, stock_quantity=?, discount=?, image_path=?
        WHERE id=?""", (*data, product_id))
    conn.commit()
    conn.close()

def delete_product(product_id):
    conn = get_connection()
    c = conn.cursor()
    # Проверяем, есть ли товар в заказах
    c.execute("SELECT COUNT(*) FROM order_items WHERE product_id=?", (product_id,))
    if c.fetchone()[0] > 0:
        conn.close()
        return False  # Нельзя удалить
    c.execute("DELETE FROM products WHERE id=?", (product_id,))
    conn.commit()
    conn.close()
    return True

def get_categories():
    conn = get_connection()
    c = conn.cursor()
    c.execute("SELECT id, name FROM categories")
    rows = c.fetchall()
    conn.close()
    return rows

def get_manufacturers():
    conn = get_connection()
    c = conn.cursor()
    c.execute("SELECT id, name FROM manufacturers")
    rows = c.fetchall()
    conn.close()
    return rows

def get_suppliers():
    conn = get_connection()
    c = conn.cursor()
    c.execute("SELECT id, name FROM suppliers")
    rows = c.fetchall()
    conn.close()
    return rows

# ===== ЗАКАЗЫ =====
def get_orders():
    conn = get_connection()
    c = conn.cursor()
    c.execute("""SELECT o.id, o.article, os.name as status, o.pickup_address, 
                        o.order_date, o.delivery_date
                 FROM orders o
                 JOIN order_statuses os ON o.status_id = os.id
                 ORDER BY o.id DESC""")
    rows = c.fetchall()
    conn.close()
    return rows

def add_order(data):
    """data = (article, status_id, pickup_address, order_date, delivery_date)"""
    conn = get_connection()
    c = conn.cursor()
    c.execute("""INSERT INTO orders (article, status_id, pickup_address, order_date, delivery_date)
                 VALUES (?,?,?,?,?)""", data)
    conn.commit()
    conn.close()

def update_order(order_id, data):
    conn = get_connection()
    c = conn.cursor()
    c.execute("""UPDATE orders SET article=?, status_id=?, pickup_address=?, 
                 order_date=?, delivery_date=? WHERE id=?""", (*data, order_id))
    conn.commit()
    conn.close()

def delete_order(order_id):
    conn = get_connection()
    c = conn.cursor()
    c.execute("DELETE FROM orders WHERE id=?", (order_id,))
    conn.commit()
    conn.close()

def get_order_statuses():
    conn = get_connection()
    c = conn.cursor()
    c.execute("SELECT id, name FROM order_statuses")
    rows = c.fetchall()
    conn.close()
    return rows
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from PIL import Image, ImageTk
import os
import shutil


# Глобальные переменные
current_user = None  # (id, login, full_name, role)
current_role = "Гость"
current_sort = None
current_sort_order = "ASC"

# Цвета
COLOR_HIGH_DISCOUNT = "#2E8B57"  # Скидка > 15%
COLOR_NO_STOCK = "#87CEEB"       # Нет на складе

def init_app():
    init_db()
    os.makedirs("images", exist_ok=True)
    show_login_window()

# ========== ОКНО ВХОДА ==========
def show_login_window():
    global login_window
    login_window = tk.Tk()
    login_window.title("Обувной магазин — Вход")
    login_window.geometry("400x300")
    login_window.resizable(False, False)
    
    tk.Label(login_window, text="Обувной магазин", font=("Arial", 18, "bold")).pack(pady=20)
    
    frame = tk.Frame(login_window)
    frame.pack(pady=10)
    
    tk.Label(frame, text="Логин:").grid(row=0, column=0, padx=5, pady=5)
    entry_login = tk.Entry(frame)
    entry_login.grid(row=0, column=1, padx=5, pady=5)
    
    tk.Label(frame, text="Пароль:").grid(row=1, column=0, padx=5, pady=5)
    entry_pass = tk.Entry(frame, show="*")
    entry_pass.grid(row=1, column=1, padx=5, pady=5)
    
    def do_login():
        global current_user, current_role
        user = auth_user(entry_login.get(), entry_pass.get())
        if user:
            current_user = user
            current_role = user[3]
            login_window.destroy()
            show_main_window()
        else:
            messagebox.showerror("Ошибка", "Неверный логин или пароль")
    
    tk.Button(frame, text="Войти", command=do_login, width=15).grid(row=2, column=0, columnspan=2, pady=15)
    tk.Button(frame, text="Войти как гость", command=lambda: [login_window.destroy(), show_main_window()], 
              width=15).grid(row=3, column=0, columnspan=2, pady=5)
    
    login_window.mainloop()

# ========== ГЛАВНОЕ ОКНО ==========
def show_main_window():
    global main_window
    main_window = tk.Tk()
    main_window.title(f"Обувной магазин — {current_role}")
    main_window.geometry("1000x700")
    
    # Верхняя панель
    top_frame = tk.Frame(main_window)
    top_frame.pack(fill="x", padx=10, pady=5)
    
    # ФИО и роль
    if current_user:
        tk.Label(top_frame, text=f"{current_user[2]} ({current_role})", font=("Arial", 10)).pack(side="left")
    else:
        tk.Label(top_frame, text="Гость", font=("Arial", 10)).pack(side="left")
    
    # Кнопки навигации
    btn_frame = tk.Frame(top_frame)
    btn_frame.pack(side="right")
    
    if current_role in ["Менеджер", "Администратор"]:
        tk.Button(btn_frame, text="Товары", command=show_products_tab).pack(side="left", padx=2)
        tk.Button(btn_frame, text="Заказы", command=show_orders_tab).pack(side="left", padx=2)
    else:
        tk.Button(btn_frame, text="Товары", command=show_products_tab).pack(side="left", padx=2)
    
    tk.Button(btn_frame, text="Выход", command=logout).pack(side="left", padx=2)
    
    # Контент
    global content_frame
    content_frame = tk.Frame(main_window)
    content_frame.pack(fill="both", expand=True, padx=10, pady=5)
    
    show_products_tab()
    main_window.mainloop()

def logout():
    global current_user, current_role
    current_user = None
    current_role = "Гость"
    main_window.destroy()
    show_login_window()

# ========== ВКЛАДКА ТОВАРОВ ==========
def show_products_tab():
    clear_content()
    
    # Панель управления
    ctrl_frame = tk.Frame(content_frame)
    ctrl_frame.pack(fill="x", pady=5)
    
    # Поиск
    tk.Label(ctrl_frame, text="Поиск:").pack(side="left")
    global search_entry
    search_entry = tk.Entry(ctrl_frame, width=30)
    search_entry.pack(side="left", padx=5)
    search_entry.bind("<KeyRelease>", lambda e: refresh_products())
    
    # Фильтр по поставщику
    if current_role in ["Менеджер", "Администратор"]:
        tk.Label(ctrl_frame, text="Поставщик:").pack(side="left", padx=(20,0))
        global supplier_var
        supplier_var = tk.StringVar(value="0")
        suppliers = get_suppliers()
        supplier_combo = ttk.Combobox(ctrl_frame, textvariable=supplier_var, width=20, state="readonly")
        supplier_combo["values"] = ["Все поставщики"] + [s[1] for s in suppliers]
        supplier_combo.current(0)
        supplier_combo.pack(side="left", padx=5)
        supplier_combo.bind("<<ComboboxSelected>>", lambda e: refresh_products())
        
        # Сортировка
        tk.Label(ctrl_frame, text="Сортировка:").pack(side="left", padx=(20,0))
        global sort_var
        sort_var = tk.StringVar(value="none")
        sort_combo = ttk.Combobox(ctrl_frame, textvariable=sort_var, width=15, state="readonly")
        sort_combo["values"] = ["Без сортировки", "Количество ↑", "Количество ↓"]
        sort_combo.current(0)
        sort_combo.pack(side="left", padx=5)
        sort_combo.bind("<<ComboboxSelected>>", on_sort_change)
    
    # Кнопки админа
    if current_role == "Администратор":
        tk.Button(ctrl_frame, text="Добавить товар", command=show_product_form).pack(side="right", padx=5)
    
    # Список товаров
    global products_canvas
    products_frame = tk.Frame(content_frame)
    products_frame.pack(fill="both", expand=True)
    
    products_canvas = tk.Canvas(products_frame)
    scrollbar = ttk.Scrollbar(products_frame, orient="vertical", command=products_canvas.yview)
    scrollable_frame = tk.Frame(products_canvas)
    
    scrollable_frame.bind("<Configure>", lambda e: products_canvas.configure(scrollregion=products_canvas.bbox("all")))
    products_canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
    products_canvas.configure(yscrollcommand=scrollbar.set)
    
    products_canvas.pack(side="left", fill="both", expand=True)
    scrollbar.pack(side="right", fill="y")
    
    global products_container
    products_container = scrollable_frame
    
    refresh_products()

def on_sort_change(event):
    global current_sort, current_sort_order
    val = sort_var.get()
    if val == "Количество ↑":
        current_sort = "stock_quantity"
        current_sort_order = "ASC"
    elif val == "Количество ↓":
        current_sort = "stock_quantity"
        current_sort_order = "DESC"
    else:
        current_sort = None
    refresh_products()

def refresh_products():
    # Очистка
    for widget in products_container.winfo_children():
        widget.destroy()
    
    # Параметры
    search = search_entry.get() if search_entry.get() else ""
    supplier_id = None
    if current_role in ["Менеджер", "Администратор"]:
        idx = supplier_var.get()
        suppliers = get_suppliers()
        # Находим ID по имени
        sup_name = None
        try:
            combo = [w for w in content_frame.winfo_children()[0].winfo_children() if isinstance(w, ttk.Combobox)][0]
            sup_name = combo.get()
        except:
            pass
        if sup_name and sup_name != "Все поставщики":
            for s in suppliers:
                if s[1] == sup_name:
                    supplier_id = s[0]
                    break
    
    products = get_products(search, supplier_id, current_sort, current_sort_order)
    
    for prod in products:
        create_product_card(prod)

def create_product_card(prod):
    """prod = (id, name, category, description, manufacturer, supplier, 
               price, unit, stock, discount, image_path)"""
    id, name, category, desc, manufacturer, supplier, price, unit, stock, discount, image_path = prod
    
    # Определяем цвет фона
    bg_color = "white"
    if stock == 0:
        bg_color = COLOR_NO_STOCK
    elif discount > 15:
        bg_color = COLOR_HIGH_DISCOUNT
    
    card = tk.Frame(products_container, bg=bg_color, bd=2, relief="groove")
    card.pack(fill="x", pady=5, padx=5)
    
    # Фото
    img_frame = tk.Frame(card, bg=bg_color, width=120, height=100)
    img_frame.pack(side="left", padx=10, pady=5)
    img_frame.pack_propagate(False)
    
    try:
        img = Image.open(image_path if image_path and os.path.exists(image_path) else "assets/picture.png")
        img = img.resize((100, 80), Image.Resampling.LANCZOS)
        photo = ImageTk.PhotoImage(img)
        lbl = tk.Label(img_frame, image=photo, bg=bg_color)
        lbl.image = photo  # Сохраняем ссылку
        lbl.pack(expand=True)
    except:
        tk.Label(img_frame, text="Фото", bg=bg_color).pack(expand=True)
    
    # Информация
    info_frame = tk.Frame(card, bg=bg_color)
    info_frame.pack(side="left", fill="both", expand=True, padx=10, pady=5)
    
    header = f"{category} | {name}"
    tk.Label(info_frame, text=header, font=("Arial", 12, "bold"), bg=bg_color).pack(anchor="w")
    
    details = [
        f"Описание: {desc or '-'}",
        f"Производитель: {manufacturer or '-'}",
        f"Поставщик: {supplier or '-'}",
    ]
    for d in details:
        tk.Label(info_frame, text=d, bg=bg_color).pack(anchor="w")
    
    # Цена со скидкой
    price_frame = tk.Frame(info_frame, bg=bg_color)
    price_frame.pack(anchor="w")
    
    final_price = price * (1 - discount/100) if discount else price
    
    if discount > 0:
        tk.Label(price_frame, text=f"{price:.2f}", fg="red", font=("Arial", 10, "overstrike"), bg=bg_color).pack(side="left")
        tk.Label(price_frame, text=f" {final_price:.2f} руб.", fg="black", font=("Arial", 10, "bold"), bg=bg_color).pack(side="left")
    else:
        tk.Label(price_frame, text=f"{price:.2f} руб.", bg=bg_color).pack(side="left")
    
    tk.Label(info_frame, text=f"Единица: {unit or '-'} | На складе: {stock}", bg=bg_color).pack(anchor="w")
    
    # Скидка
    discount_frame = tk.Frame(card, bg=bg_color, width=100)
    discount_frame.pack(side="right", padx=10, pady=5)
    discount_frame.pack_propagate(False)
    tk.Label(discount_frame, text=f"Скидка\n{discount}%", font=("Arial", 11), bg=bg_color).pack(expand=True)
    
    # Кнопки админа
    if current_role == "Администратор":
        btn_frame = tk.Frame(card, bg=bg_color)
        btn_frame.pack(side="right", padx=5)
        tk.Button(btn_frame, text="Изменить", command=lambda i=id: show_product_form(i)).pack(pady=2)
        tk.Button(btn_frame, text="Удалить", command=lambda i=id: delete_product_confirm(i)).pack(pady=2)

def delete_product_confirm(product_id):
    if messagebox.askyesno("Подтверждение", "Удалить товар?"):
        if delete_product(product_id):
            messagebox.showinfo("Успех", "Товар удалён")
            refresh_products()
        else:
            messagebox.showerror("Ошибка", "Товар присутствует в заказе, удаление невозможно")

# ========== ФОРМА ТОВАРА (Добавление/Редактирование) ==========
product_form_window = None

def show_product_form(product_id=None):
    global product_form_window
    if product_form_window and product_form_window.winfo_exists():
        messagebox.showwarning("Внимание", "Закройте текущее окно редактирования")
        return
    
    product_form_window = tk.Toplevel(main_window)
    product_form_window.title("Добавить товар" if product_id is None else "Редактировать товар")
    product_form_window.geometry("500x600")
    product_form_window.transient(main_window)
    product_form_window.grab_set()
    
    # Загружаем данные если редактирование
    product = None
    if product_id:
        product = get_product_by_id(product_id)
    
    # Поля
    fields = {}
    
    tk.Label(product_form_window, text="Наименование:").pack(anchor="w", padx=10, pady=(10,0))
    fields['name'] = tk.Entry(product_form_window, width=50)
    fields['name'].pack(padx=10, fill="x")
    
    tk.Label(product_form_window, text="Категория:").pack(anchor="w", padx=10, pady=(10,0))
    fields['category'] = ttk.Combobox(product_form_window, state="readonly", width=47)
    cats = get_categories()
    fields['category']['values'] = [c[1] for c in cats]
    fields['category'].pack(padx=10)
    fields['category_ids'] = {c[1]: c[0] for c in cats}
    
    tk.Label(product_form_window, text="Описание:").pack(anchor="w", padx=10, pady=(10,0))
    fields['description'] = tk.Text(product_form_window, width=50, height=3)
    fields['description'].pack(padx=10)
    
    tk.Label(product_form_window, text="Производитель:").pack(anchor="w", padx=10, pady=(10,0))
    fields['manufacturer'] = ttk.Combobox(product_form_window, state="readonly", width=47)
    mans = get_manufacturers()
    fields['manufacturer']['values'] = [m[1] for m in mans]
    fields['manufacturer'].pack(padx=10)
    fields['manufacturer_ids'] = {m[1]: m[0] for m in mans}
    
    tk.Label(product_form_window, text="Поставщик:").pack(anchor="w", padx=10, pady=(10,0))
    fields['supplier'] = ttk.Combobox(product_form_window, state="readonly", width=47)
    sups = get_suppliers()
    fields['supplier']['values'] = [s[1] for s in sups]
    fields['supplier'].pack(padx=10)
    fields['supplier_ids'] = {s[1]: s[0] for s in sups}
    
    tk.Label(product_form_window, text="Цена:").pack(anchor="w", padx=10, pady=(10,0))
    fields['price'] = tk.Entry(product_form_window, width=50)
    fields['price'].pack(padx=10)
    
    tk.Label(product_form_window, text="Единица измерения:").pack(anchor="w", padx=10, pady=(10,0))
    fields['unit'] = tk.Entry(product_form_window, width=50)
    fields['unit'].insert(0, "пар")
    fields['unit'].pack(padx=10)
    
    tk.Label(product_form_window, text="Количество на складе:").pack(anchor="w", padx=10, pady=(10,0))
    fields['stock'] = tk.Entry(product_form_window, width=50)
    fields['stock'].insert(0, "0")
    fields['stock'].pack(padx=10)
    
    tk.Label(product_form_window, text="Скидка (%):").pack(anchor="w", padx=10, pady=(10,0))
    fields['discount'] = tk.Entry(product_form_window, width=50)
    fields['discount'].insert(0, "0")
    fields['discount'].pack(padx=10)
    
    # Фото
    tk.Label(product_form_window, text="Фото:").pack(anchor="w", padx=10, pady=(10,0))
    photo_frame = tk.Frame(product_form_window)
    photo_frame.pack(padx=10, fill="x")
    
    fields['image_path'] = tk.Entry(photo_frame, width=40)
    fields['image_path'].pack(side="left")
    
    def choose_photo():
        path = filedialog.askopenfilename(filetypes=[("Images", "*.png *.jpg *.jpeg")])
        if path:
            # Копируем в images/
            filename = os.path.basename(path)
            dest = os.path.join("images", filename)
            # Уменьшаем до 300x200
            img = Image.open(path)
            img = img.resize((300, 200), Image.Resampling.LANCZOS)
            img.save(dest)
            fields['image_path'].delete(0, tk.END)
            fields['image_path'].insert(0, dest)
    
    tk.Button(photo_frame, text="Выбрать", command=choose_photo).pack(side="left", padx=5)
    
    # Заполняем если редактирование
    if product:
        # product = (id, name, category_id, description, manufacturer_id, supplier_id, 
        #            price, unit, stock, discount, image_path)
        fields['name'].insert(0, product[1])
        # category_id -> name
        for name, cid in fields['category_ids'].items():
            if cid == product[2]:
                fields['category'].set(name)
                break
        fields['description'].insert("1.0", product[3] or "")
        for name, mid in fields['manufacturer_ids'].items():
            if mid == product[4]:
                fields['manufacturer'].set(name)
                break
        for name, sid in fields['supplier_ids'].items():
            if sid == product[5]:
                fields['supplier'].set(name)
                break
        fields['price'].insert(0, str(product[6]))
        fields['unit'].delete(0, tk.END)
        fields['unit'].insert(0, product[7] or "пар")
        fields['stock'].delete(0, tk.END)
        fields['stock'].insert(0, str(product[8]))
        fields['discount'].delete(0, tk.END)
        fields['discount'].insert(0, str(product[9]))
        if product[10]:
            fields['image_path'].insert(0, product[10])
    
    def save():
        try:
            name = fields['name'].get().strip()
            if not name:
                raise ValueError("Введите наименование")
            
            cat_name = fields['category'].get()
            cat_id = fields['category_ids'].get(cat_name)
            
            desc = fields['description'].get("1.0", tk.END).strip()
            
            man_name = fields['manufacturer'].get()
            man_id = fields['manufacturer_ids'].get(man_name)
            
            sup_name = fields['supplier'].get()
            sup_id = fields['supplier_ids'].get(sup_name)
            
            price = float(fields['price'].get())
            if price < 0:
                raise ValueError("Цена не может быть отрицательной")
            
            unit = fields['unit'].get().strip()
            stock = int(fields['stock'].get())
            if stock < 0:
                raise ValueError("Количество не может быть отрицательным")
            
            discount = float(fields['discount'].get())
            image = fields['image_path'].get()
            
            data = (name, cat_id, desc, man_id, sup_id, price, unit, stock, discount, image)
            
            if product_id:
                update_product(product_id, data)
                messagebox.showinfo("Успех", "Товар обновлён")
            else:
                add_product(data)
                messagebox.showinfo("Успех", "Товар добавлен")
            
            product_form_window.destroy()
            refresh_products()
            
        except ValueError as e:
            messagebox.showerror("Ошибка", str(e))
        except Exception as e:
            messagebox.showerror("Ошибка", f"Некорректные данные: {e}")
    
    tk.Button(product_form_window, text="Сохранить", command=save, width=20).pack(pady=20)

# ========== ВКЛАДКА ЗАКАЗОВ ==========
def show_orders_tab():
    clear_content()
    
    ctrl_frame = tk.Frame(content_frame)
    ctrl_frame.pack(fill="x", pady=5)
    
    tk.Label(ctrl_frame, text="Заказы", font=("Arial", 14, "bold")).pack(side="left")
    
    if current_role in ["Менеджер", "Администратор"]:
        tk.Button(ctrl_frame, text="Добавить заказ", command=show_order_form).pack(side="right", padx=5)
    
    # Список заказов
    global orders_container
    orders_container = tk.Frame(content_frame)
    orders_container.pack(fill="both", expand=True)
    
    refresh_orders()

def refresh_orders():
    for widget in orders_container.winfo_children():
        widget.destroy()
    
    orders = get_orders()
    
    for order in orders:
        id, article, status, address, order_date, delivery_date = order
        
        card = tk.Frame(orders_container, bd=2, relief="groove", bg="white")
        card.pack(fill="x", pady=5, padx=5)
        
        info = tk.Frame(card, bg="white")
        info.pack(side="left", fill="both", expand=True, padx=10, pady=5)
        
        tk.Label(info, text=f"Артикул: {article}", font=("Arial", 11, "bold"), bg="white").pack(anchor="w")
        tk.Label(info, text=f"Статус: {status}", bg="white").pack(anchor="w")
        tk.Label(info, text=f"Адрес: {address or '-'}", bg="white").pack(anchor="w")
        tk.Label(info, text=f"Дата заказа: {order_date or '-'}", bg="white").pack(anchor="w")
        
        date_frame = tk.Frame(card, bg="white", width=150)
        date_frame.pack(side="right", padx=10, pady=5)
        date_frame.pack_propagate(False)
        tk.Label(date_frame, text=f"Дата доставки:\n{delivery_date or '-'}", bg="white").pack(expand=True)
        
        if current_role == "Администратор":
            btn_frame = tk.Frame(card, bg="white")
            btn_frame.pack(side="right", padx=5)
            tk.Button(btn_frame, text="Изменить", command=lambda i=id: show_order_form(i)).pack(pady=2)
            tk.Button(btn_frame, text="Удалить", command=lambda i=id: delete_order_confirm(i)).pack(pady=2)

def delete_order_confirm(order_id):
    if messagebox.askyesno("Подтверждение", "Удалить заказ?"):
        delete_order(order_id)
        messagebox.showinfo("Успех", "Заказ удалён")
        refresh_orders()

# ========== ФОРМА ЗАКАЗА ==========
def show_order_form(order_id=None):
    form = tk.Toplevel(main_window)
    form.title("Добавить заказ" if order_id is None else "Редактировать заказ")
    form.geometry("400x400")
    form.transient(main_window)
    form.grab_set()
    
    order = None
    if order_id:
        conn = get_connection()
        c = conn.cursor()
        c.execute("SELECT * FROM orders WHERE id=?", (order_id,))
        order = c.fetchone()
        conn.close()
    
    tk.Label(form, text="Артикул:").pack(anchor="w", padx=10, pady=(10,0))
    entry_article = tk.Entry(form, width=50)
    entry_article.pack(padx=10)
    
    tk.Label(form, text="Статус:").pack(anchor="w", padx=10, pady=(10,0))
    combo_status = ttk.Combobox(form, state="readonly", width=47)
    statuses = get_order_statuses()
    combo_status['values'] = [s[1] for s in statuses]
    combo_status.pack(padx=10)
    status_ids = {s[1]: s[0] for s in statuses}
    
    tk.Label(form, text="Адрес пункта выдачи:").pack(anchor="w", padx=10, pady=(10,0))
    entry_address = tk.Entry(form, width=50)
    entry_address.pack(padx=10)
    
    tk.Label(form, text="Дата заказа (ГГГГ-ММ-ДД):").pack(anchor="w", padx=10, pady=(10,0))
    entry_order_date = tk.Entry(form, width=50)
    entry_order_date.pack(padx=10)
    
    tk.Label(form, text="Дата доставки (ГГГГ-ММ-ДД):").pack(anchor="w", padx=10, pady=(10,0))
    entry_delivery_date = tk.Entry(form, width=50)
    entry_delivery_date.pack(padx=10)
    
    if order:
        entry_article.insert(0, order[1])
        for name, sid in status_ids.items():
            if sid == order[2]:
                combo_status.set(name)
                break
        entry_address.insert(0, order[3] or "")
        entry_order_date.insert(0, order[4] or "")
        entry_delivery_date.insert(0, order[5] or "")
    
    def save():
        try:
            article = entry_article.get().strip()
            if not article:
                raise ValueError("Введите артикул")
            
            status_name = combo_status.get()
            status_id = status_ids.get(status_name)
            if not status_id:
                raise ValueError("Выберите статус")
            
            address = entry_address.get().strip()
            order_date = entry_order_date.get().strip()
            delivery_date = entry_delivery_date.get().strip()
            
            data = (article, status_id, address, order_date, delivery_date)
            
            if order_id:
                update_order(order_id, data)
                messagebox.showinfo("Успех", "Заказ обновлён")
            else:
                add_order(data)
                messagebox.showinfo("Успех", "Заказ добавлен")
            
            form.destroy()
            refresh_orders()
            
        except ValueError as e:
            messagebox.showerror("Ошибка", str(e))
    
    tk.Button(form, text="Сохранить", command=save, width=20).pack(pady=20)

# ========== УТИЛИТЫ ==========
def clear_content():
    for widget in content_frame.winfo_children():
        widget.destroy()

# ========== ЗАПУСК ==========
if __name__ == "__main__":
    init_app()