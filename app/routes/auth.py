import re
import os
from flask import Blueprint, render_template, request, redirect, url_for, flash, session
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
from app.models.user import User
from app.models.rating import Rating

auth_bp = Blueprint('auth', __name__, url_prefix='/auth')

@auth_bp.route('/register', methods=['GET', 'POST'])
def register():
    """
    使用者註冊。
    驗證逢甲信箱格式、密碼長度與電話，並防範重複註冊。
    """
    if 'user_id' in session:
        return redirect(url_for('rides.index'))

    if request.method == 'POST':
        student_id = request.form.get('student_id', '').strip()
        email = request.form.get('email', '').strip().lower()
        password = request.form.get('password', '')
        name = request.form.get('name', '').strip()
        phone = request.form.get('phone', '').strip()

        # 欄位必填驗證
        if not (student_id and email and password and name and phone):
            flash('所有欄位皆為必填！', 'danger')
            return render_template('auth/register.html')

        # 驗證學號格式
        if not re.match(r'^[a-zA-Z]\d{7,9}$', student_id):
            flash('學號格式不正確，應為開頭字母加7至9位數字！', 'danger')
            return render_template('auth/register.html')

        # 驗證逢甲信箱格式
        if not (email.endswith('@fcu.edu.tw') or email.endswith('@mail.fcu.edu.tw')):
            flash('必須使用逢甲大學信箱註冊 (@fcu.edu.tw 或 @mail.fcu.edu.tw)！', 'danger')
            return render_template('auth/register.html')

        # 驗證密碼長度
        if len(password) < 6:
            flash('密碼長度不能小於 6 位數！', 'danger')
            return render_template('auth/register.html')

        # 檢查學號或信箱是否已註冊過
        if User.get_by_student_id(student_id):
            flash('該學號已註冊過！', 'danger')
            return render_template('auth/register.html')
        if User.get_by_email(email):
            flash('該信箱已註冊過！', 'danger')
            return render_template('auth/register.html')

        # 學生證檔案處理
        student_card_file = request.files.get('student_card')
        student_card_url = ""
        
        if not student_card_file or student_card_file.filename == '':
            flash('必須上傳學生證照片以進行身分驗證！', 'danger')
            return render_template('auth/register.html')
            
        try:
            filename = secure_filename(student_card_file.filename)
            # 以學號做為檔名前綴，防止檔名重複覆蓋
            filename = f"{student_id}_{filename}"
            
            # 定義上傳目錄
            upload_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'static', 'uploads', 'student_cards')
            os.makedirs(upload_dir, exist_ok=True)
            
            save_path = os.path.join(upload_dir, filename)
            student_card_file.save(save_path)
            student_card_url = f"/static/uploads/student_cards/{filename}"
        except Exception as e:
            print(f"Error uploading student card: {e}")
            flash('上傳學生證照片失敗，請重試！', 'danger')
            return render_template('auth/register.html')

        # 加密密碼並寫入資料庫
        password_hash = generate_password_hash(password)
        user_id = User.create(student_id, email, password_hash, name, phone, student_card_url)

        if user_id:
            flash('註冊成功！請登入。', 'success')
            return redirect(url_for('auth.login'))
        else:
            flash('註冊失敗，請重試！', 'danger')

    return render_template('auth/register.html')

@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    """
    使用者登入。
    比對學號與密碼。
    """
    if 'user_id' in session:
        return redirect(url_for('rides.index'))

    if request.method == 'POST':
        student_id = request.form.get('student_id', '').strip()
        password = request.form.get('password', '')

        if not (student_id and password):
            flash('請填寫學號與密碼！', 'danger')
            return render_template('auth/login.html')

        user = User.get_by_student_id(student_id)
        if user and check_password_hash(user['password_hash'], password):
            session['user_id'] = user['id']
            session['user_name'] = user['name']
            session['student_id'] = user['student_id']
            flash(f'歡迎回來，{user["name"]}！', 'success')
            return redirect(url_for('rides.index'))
        else:
            flash('學號或密碼錯誤！', 'danger')

    return render_template('auth/login.html')

@auth_bp.route('/logout', methods=['POST'])
def logout():
    """
    使用者登出。
    """
    session.clear()
    flash('您已成功登出。', 'success')
    return redirect(url_for('auth.login'))

@auth_bp.route('/profile')
def profile():
    """
    個人檔案頁面。
    顯示基本資料、平均星等、總評分次數，以及收到的詳細評語列表。
    """
    if 'user_id' not in session:
        flash('請先登入！', 'warning')
        return redirect(url_for('auth.login'))

    user_id = session['user_id']
    user = User.get_by_id(user_id)
    rating_info = User.get_rating_info(user_id)
    received_ratings = Rating.get_by_evaluatee_id(user_id)

    return render_template(
        'auth/profile.html',
        user=user,
        rating_info=rating_info,
        received_ratings=received_ratings
    )
