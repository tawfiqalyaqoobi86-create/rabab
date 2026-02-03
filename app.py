import streamlit as st
import pandas as pd
import json
import os
import hashlib
from datetime import datetime
import io

# إعدادات الصفحة
st.set_page_config(
    page_title="نظام رباب للمتابعة الإدارية",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded"
)

# الثوابت
DATA_DIR = "البيانات"
PASSWORD_FILE = os.path.join(DATA_DIR, ".password")
MONITORING_FILE = os.path.join(DATA_DIR, "المتابعة_اليومية.json")
VISITS_FILE = os.path.join(DATA_DIR, "جدول_الزيارات_الاشرافية.json")
SUBJECTS_FILE = os.path.join(DATA_DIR, "كشاف_المواد_والمجالات.json")

# التأكد من وجود مجلد البيانات
if not os.path.exists(DATA_DIR):
    os.makedirs(DATA_DIR)

# دالات مساعدة
def load_json_data(file_path, default=[]):
    if os.path.exists(file_path):
        try:
            with open(file_path, "r", encoding="utf-8") as f:
                data = json.load(f)
                return data.get("البيانات", data) if isinstance(data, dict) else data
        except: return default
    return default

def save_json_data(file_path, data_list):
    payload = {
        "المدرسة": st.session_state.get("school_name", ""),
        "مديرة_المدرسة": st.session_state.get("principal_name", ""),
        "آخر_تحديث": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "البيانات": data_list
    }
    with open(file_path, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)

def hash_password(password):
    return hashlib.sha256(password.encode()).hexdigest()

# التحقق من كلمة المرور
def check_password():
    if "authenticated" not in st.session_state:
        st.session_state.authenticated = False

    if not st.session_state.authenticated:
        st.title("🔐 تسجيل الدخول - نظام رباب")
        with st.form("login_form"):
            p_name = st.text_input("اسم مديرة المدرسة", value="رباب العجمية")
            s_name = st.text_input("اسم المدرسة", value="مدرسة الحزم للتعليم الأساسي (1-4)")
            pw = st.text_input("كلمة المرور", type="password")
            if st.form_submit_button("دخول"):
                stored_hash = ""
                if os.path.exists(PASSWORD_FILE):
                    with open(PASSWORD_FILE, "r") as f: stored_hash = f.read().strip()
                else: stored_hash = hash_password("رباب2025")
                
                if hash_password(pw) == stored_hash:
                    st.session_state.authenticated = True
                    st.session_state.principal_name = p_name
                    st.session_state.school_name = s_name
                    st.rerun()
                else: st.error("كلمة المرور غير صحيحة")
        return False
    return True

# القائمة الجانبية
def show_sidebar():
    st.sidebar.title("📊 نظام رباب أونلاين")
    menu = ["الرئيسية", "المتابعة اليومية", "جدول الزيارات", "كشاف المواد", "تصدير وتحميل البيانات"]
    choice = st.sidebar.radio("التنقل", menu)
    if st.sidebar.button("خروج"):
        st.session_state.authenticated = False
        st.rerun()
    return choice

# صفحة المتابعة اليومية
def show_daily():
    st.header("📅 المتابعة اليومية")
    date = st.date_input("التاريخ", datetime.now()).strftime("%Y-%m-%d")
    all_data = load_json_data(MONITORING_FILE)
    entry = next((i for i in all_data if i.get("التاريخ") == date), None)
    
    with st.form("daily"):
        items = ["الحضور والغياب", "البريد الإلكتروني", "المراسلات", "المداولة", "المناوبة", "الحافلات", "النظافة"]
        checked = []
        for i in items:
            if st.checkbox(i, value=(entry and i in entry.get("البنود_المنجزة", []))): checked.append(i)
        
        not_done = st.text_area("لم ينجز", value=entry.get("ما_لم_يتم_انجازه", "") if entry else "")
        notes = st.text_area("ملاحظات", value=entry.get("الملاحظات", "") if entry else "")
        
        if st.form_submit_button("حفظ"):
            new_e = {"التاريخ": date, "البنود_المنجزة": checked, "ما_لم_يتم_انجازه": not_done, "الملاحظات": notes}
            all_data = [i for i in all_data if i.get("التاريخ") != date] + [new_e]
            save_json_data(MONITORING_FILE, all_data)
            st.success("تم الحفظ")

# صفحة جدول الزيارات
def show_visits():
    st.header("📝 جدول الزيارات")
    df = pd.DataFrame(load_json_data(VISITS_FILE, [{"اسم المعلمة": "", "المجال": "", "التاريخ": "", "الملاحظات": ""}]))
    edited = st.data_editor(df, num_rows="dynamic")
    if st.button("حفظ الجدول"):
        save_json_data(VISITS_FILE, edited.to_dict('records'))
        st.success("تم الحفظ")

# صفحة كشاف المواد
def show_subjects():
    st.header("📚 كشاف المواد")
    df = pd.DataFrame(load_json_data(SUBJECTS_FILE, [{"المادة": "لغة عربية", "المجال": "الأول"}]))
    edited = st.data_editor(df, num_rows="dynamic")
    if st.button("حفظ الكشاف"):
        save_json_data(SUBJECTS_FILE, edited.to_dict('records'))
        st.success("تم الحفظ")

# صفحة التصدير
def show_export():
    st.header("💾 إدارة البيانات")
    
    st.subheader("1. استيراد بيانات سابقة")
    uploaded_file = st.file_uploader("ارفع ملف JSON لتحديث البيانات", type="json")
    if uploaded_file:
        data = json.load(uploaded_file)
        # تحديد الملف المناسب بناءً على المحتوى (تبسيط)
        save_json_data(os.path.join(DATA_DIR, uploaded_file.name), data.get("البيانات", data))
        st.success(f"تم تحديث {uploaded_file.name}")

    st.subheader("2. تصدير التقارير")
    if st.button("توليد ملف Excel الموحد"):
        output = io.BytesIO()
        with pd.ExcelWriter(output, engine='xlsxwriter') as writer:
            pd.DataFrame(load_json_data(MONITORING_FILE)).to_excel(writer, sheet_name='المتابعة اليومية')
            pd.DataFrame(load_json_data(VISITS_FILE)).to_excel(writer, sheet_name='جدول الزيارات')
            pd.DataFrame(load_json_data(SUBJECTS_FILE)).to_excel(writer, sheet_name='كشاف المواد')
        
        st.download_button(
            label="⬇️ تحميل ملف Excel الموحد",
            data=output.getvalue(),
            file_name=f"تقرير_رباب_{datetime.now().strftime('%Y%m%d')}.xlsx",
            mime="application/vnd.ms-excel"
        )

def main():
    if check_password():
        choice = show_sidebar()
        if choice == "الرئيسية": st.title("مرحباً بك في نظام رباب أونلاين")
        elif choice == "المتابعة اليومية": show_daily()
        elif choice == "جدول الزيارات": show_visits()
        elif choice == "كشاف المواد": show_subjects()
        elif choice == "تصدير وتحميل البيانات": show_export()

if __name__ == "__main__":
    main()
