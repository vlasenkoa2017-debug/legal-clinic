import streamlit as st
import sqlite3
import pandas as pd
from datetime import datetime

# --- ІНІЦІАЛІЗАЦІЯ БАЗИ ДАНИХ ---
def init_db():
    conn = sqlite3.connect('legal_clinic_v2.db')
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS cases 
                 (id INTEGER PRIMARY KEY AUTOINCREMENT, 
                  client_name TEXT, birth_date DATE, contacts TEXT, 
                  address TEXT, issue TEXT, clinician_name TEXT, timestamp DATETIME)''')
    c.execute('''CREATE TABLE IF NOT EXISTS users 
                 (username TEXT PRIMARY KEY, password TEXT, role TEXT)''')
    c.execute("INSERT OR IGNORE INTO users VALUES ('admin', 'admin123', 'admin')")
    conn.commit()
    conn.close()

# --- СЛОВНИК ДЛЯ ПЕРЕКЛАДУ СТОВПЦІВ ---
UKR_COLUMNS = {
    'id': 'ID / №',
    'client_name': 'ПІБ Клієнта',
    'birth_date': 'Дата народження',
    'contacts': 'Контакти / Зв\'язок',
    'address': 'Адреса проживання',
    'issue': 'Суть питання',
    'clinician_name': 'Прийняв(ла)',
    'timestamp': 'Дата та час запису'
}

# --- ФУНКЦІЇ ---
def add_case(name, bday, contacts, addr, issue, clinician):
    conn = sqlite3.connect('legal_clinic_v2.db')
    c = conn.cursor()
    c.execute("INSERT INTO cases (client_name, birth_date, contacts, address, issue, clinician_name, timestamp) VALUES (?,?,?,?,?,?,?)",
              (name, bday, contacts, addr, issue, clinician, datetime.now()))
    conn.commit()
    conn.close()

# --- ІНТЕРФЕЙС ---
init_db()
st.set_page_config(page_title="Юридична клініка", layout="wide")

if 'logged_in' not in st.session_state:
    st.session_state['logged_in'] = False
    st.session_state['user_role'] = None
    st.session_state['username'] = None

if not st.session_state['logged_in']:
    st.title("🔐 Вхід у систему")
    with st.form("login_form"):
        user = st.text_input("Логін")
        pw = st.text_input("Пароль", type="password")
        if st.form_submit_button("Увійти"):
            conn = sqlite3.connect('legal_clinic_v2.db')
            c = conn.cursor()
            c.execute("SELECT role FROM users WHERE username=? AND password=?", (user, pw))
            result = c.fetchone()
            if result:
                st.session_state['logged_in'] = True
                st.session_state['user_role'] = result[0]
                st.session_state['username'] = user
                st.rerun()
            else:
                st.error("Невірний логін або пароль")
            conn.close()
else:
    # --- БОКОВЕ МЕНЮ ---
    st.sidebar.title(f"👤 {st.session_state['username']}")
    st.sidebar.write(f"Роль: {st.session_state['user_role']}")
    
    menu = ["📝 Реєстрація", "📂 Мої справи", "📊 Загальна база", "👥 Керування доступом"]
    # Обмежуємо меню для звичайних клініцистів
    if st.session_state['user_role'] != 'admin':
        menu = ["📝 Реєстрація", "📂 Мої справи"]
        
    choice = st.sidebar.radio("Навігація", menu)
    
    if st.sidebar.button("Вийти"):
        st.session_state['logged_in'] = False
        st.rerun()

    # СТОРІНКА 1: РЕЄСТРАЦІЯ
    if choice == "📝 Реєстрація":
        st.header("📝 Форма реєстрації нового клієнта")
        with st.form("new_case"):
            col1, col2 = st.columns(2)
            with col1:
                name = st.text_input("ПІБ Клієнта")
                bday = st.date_input("Дата народження", min_value=datetime(1930, 1, 1))
                contacts = st.text_input("Контакти (Телефон/Email)")
            with col2:
                addr = st.text_input("Адреса проживання")
                clinician = st.text_input("Хто прийняв (Клініцист)", value=st.session_state['username'], disabled=True)
            
            issue = st.text_area("Суть питання")
            
            if st.form_submit_button("Зберегти"):
                if name and issue:
                    add_case(name, bday, contacts, addr, issue, st.session_state['username'])
                    st.success("Дані успішно збережено!")
                else:
                    st.error("Заповніть обов'язкові поля!")

    # СТОРІНКА 2: МОЇ СПРАВИ
    elif choice == "📂 Мої справи":
        st.header("📂 Мої справи")
        conn = sqlite3.connect('legal_clinic_v2.db')
        df = pd.read_sql_query("SELECT * FROM cases WHERE clinician_name = ?", conn, params=(st.session_state['username'],))
        if not df.empty:
            df = df.rename(columns=UKR_COLUMNS)
            st.dataframe(df, use_container_width=True)
        else:
            st.info("У вас поки немає записів.")
        conn.close()

    # СТОРІНКА 3: ЗАГАЛЬНА БАЗА
    elif choice == "📊 Загальна база":
        st.header("📊 Загальна база звернень")
        conn = sqlite3.connect('legal_clinic_v2.db')
        df = pd.read_sql_query("SELECT * FROM cases", conn)
        if not df.empty:
            # Перейменовуємо для відображення
            df_display = df.rename(columns=UKR_COLUMNS)
            st.write("Тут ви можете переглядати та редагувати всі записи клініки:")
            edited_df = st.data_editor(df_display, num_rows="dynamic")
            
            csv = df_display.to_csv(index=False).encode('utf-8-sig')
            st.download_button("📥 Завантажити звіт (Excel/CSV)", data=csv, file_name="clinic_total.csv")
        conn.close()

    # СТОРІНКА 4: КЕРУВАННЯ ДОСТУПОМ
    elif choice == "👥 Керування доступом":
        st.header("👥 Керування доступом")
        st.subheader("Додати нового користувача")
        with st.form("add_user"):
            new_u = st.text_input("Логін")
            new_p = st.text_input("Пароль", type="password")
            new_r = st.selectbox("Роль", ["clinician", "admin"])
            if st.form_submit_button("Створити"):
                conn = sqlite3.connect('legal_clinic_v2.db')
                c = conn.cursor()
                try:
                    c.execute("INSERT INTO users VALUES (?,?,?)", (new_u, new_p, new_r))
                    conn.commit()
                    st.success(f"Користувача {new_u} додано!")
                except:
                    st.error("Цей логін вже існує.")
                conn.close()