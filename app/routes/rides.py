from datetime import datetime
from flask import Blueprint, render_template, request, redirect, url_for, flash, session
from app.models.ride import Ride
from app.models.match import Match
from app.models.notification import Notification
from app.models.user import User

rides_bp = Blueprint('rides', __name__)

@rides_bp.route('/')
def index():
    """
    共乘大廳 (Dashboard)。
    列出所有開放的行程，並提供條件篩選。
    """
    if 'user_id' not in session:
        return redirect(url_for('auth.login'))

    user_id = session['user_id']
    
    # 獲取篩選條件
    filters = {
        'type': request.args.get('type'),
        'start_point': request.args.get('start_point'),
        'destination': request.args.get('destination'),
        'date': request.args.get('date'),
        'status': 'open',
        'exclude_user_id': user_id  # 排除自己發布的，供使用者瀏覽與申請
    }
    
    # 清理空值的 filters
    filters = {k: v for k, v in filters.items() if v}
    if 'status' not in filters:
        filters['status'] = 'open'
    filters['exclude_user_id'] = user_id

    all_rides = Ride.get_all(filters)
    
    # 獲取使用者自己發布的行程列表
    my_rides = Ride.get_all({'user_id': user_id, 'status': 'open'}) # 可擴展為看自己所有的
    # 獲取自己所有狀態的行程，方便管理
    try:
        from app.models import get_db_connection
        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "SELECT * FROM rides WHERE user_id = ? ORDER BY departure_time DESC",
                (user_id,)
            )
            my_all_rides = cursor.fetchall()
    except Exception:
        my_all_rides = []

    # 獲取自己相關的共乘匹配
    my_matches = Match.get_user_matches(user_id)

    return render_template(
        'rides/index.html',
        rides=all_rides,
        my_rides=my_all_rides,
        my_matches=my_matches,
        filters=request.args
    )

@rides_bp.route('/rides/new', methods=['GET', 'POST'])
def create():
    """
    發布行程。
    包含前端/後端時間防呆與空位數防呆。
    """
    if 'user_id' not in session:
        flash('請先登入！', 'warning')
        return redirect(url_for('auth.login'))

    user_id = session['user_id']

    if request.method == 'POST':
        ride_type = request.form.get('type')
        start_point = request.form.get('start_point', '').strip()
        destination = request.form.get('destination', '').strip()
        departure_time = request.form.get('departure_time', '').strip()
        seats = request.form.get('seats', '').strip()

        if not (ride_type and start_point and destination and departure_time and seats):
            flash('所有欄位皆為必填！', 'danger')
            return render_template('rides/create.html')

        # 防呆驗證：空位或人數必須大於 0
        try:
            seats_val = int(seats)
            if seats_val <= 0:
                raise ValueError
        except ValueError:
            flash('人數或空位必須是大於 0 的整數！', 'danger')
            return render_template('rides/create.html')

        # 防呆驗證：出發時間不能是過去的時間
        try:
            dep_datetime = datetime.strptime(departure_time.replace('T', ' '), '%Y-%m-%d %H:%M')
            if dep_datetime < datetime.now():
                flash('出發時間不能是過去的時間！', 'danger')
                return render_template('rides/create.html')
        except ValueError:
            # 有些瀏覽器秒數格式可能不一致，嘗試處理帶有秒數的格式
            try:
                dep_datetime = datetime.strptime(departure_time.replace('T', ' '), '%Y-%m-%d %H:%M:%S')
                if dep_datetime < datetime.now():
                    flash('出發時間不能是過去的時間！', 'danger')
                    return render_template('rides/create.html')
            except ValueError:
                flash('時間格式不正確！', 'danger')
                return render_template('rides/create.html')

        # 寫入資料庫
        ride_id = Ride.create(user_id, ride_type, start_point, destination, departure_time, seats_val)
        if ride_id:
            flash('行程發布成功！', 'success')
            return redirect(url_for('rides.index'))
        else:
            flash('行程發布失敗，請稍後再試。', 'danger')

    return render_template('rides/create.html')

@rides_bp.route('/rides/<int:ride_id>/edit', methods=['GET', 'POST'])
def edit(ride_id):
    """
    修改行程。
    """
    if 'user_id' not in session:
        flash('請先登入！', 'warning')
        return redirect(url_for('auth.login'))

    user_id = session['user_id']
    ride = Ride.get_by_id(ride_id)

    if not ride:
        flash('找不到該行程！', 'danger')
        return redirect(url_for('rides.index'))

    if ride['user_id'] != user_id:
        flash('您沒有權限修改此行程！', 'danger')
        return redirect(url_for('rides.index'))

    if ride['status'] != 'open':
        flash('行程已媒合或已完成，無法編輯！', 'warning')
        return redirect(url_for('rides.index'))

    if request.method == 'POST':
        start_point = request.form.get('start_point', '').strip()
        destination = request.form.get('destination', '').strip()
        departure_time = request.form.get('departure_time', '').strip()
        seats = request.form.get('seats', '').strip()

        if not (start_point and destination and departure_time and seats):
            flash('所有欄位皆為必填！', 'danger')
            return render_template('rides/create.html', ride=ride)

        try:
            seats_val = int(seats)
            if seats_val <= 0:
                raise ValueError
        except ValueError:
            flash('人數或空位必須是大於 0 的整數！', 'danger')
            return render_template('rides/create.html', ride=ride)

        try:
            dep_datetime = datetime.strptime(departure_time.replace('T', ' '), '%Y-%m-%d %H:%M')
            if dep_datetime < datetime.now():
                flash('出發時間不能是過去的時間！', 'danger')
                return render_template('rides/create.html', ride=ride)
        except ValueError:
            try:
                dep_datetime = datetime.strptime(departure_time.replace('T', ' '), '%Y-%m-%d %H:%M:%S')
                if dep_datetime < datetime.now():
                    flash('出發時間不能是過去的時間！', 'danger')
                    return render_template('rides/create.html', ride=ride)
            except ValueError:
                flash('時間格式不正確！', 'danger')
                return render_template('rides/create.html', ride=ride)

        success = Ride.update(ride_id, {
            'start_point': start_point,
            'destination': destination,
            'departure_time': departure_time,
            'seats': seats_val
        })

        if success:
            flash('行程修改成功！', 'success')
            return redirect(url_for('rides.index'))
        else:
            flash('行程修改失敗，請稍後再試。', 'danger')

    # 將資料庫中的 ISO 時間格式轉換為 HTML datetime-local 能接受的格式 YYYY-MM-DDTHH:MM
    ride_dict = dict(ride)
    if 'departure_time' in ride_dict and ride_dict['departure_time']:
        ride_dict['departure_time'] = ride_dict['departure_time'].replace(' ', 'T')[:16]

    return render_template('rides/create.html', ride=ride_dict)

@rides_bp.route('/rides/<int:ride_id>/delete', methods=['POST'])
def delete(ride_id):
    """
    取消行程。
    """
    if 'user_id' not in session:
        flash('請先登入！', 'warning')
        return redirect(url_for('auth.login'))

    user_id = session['user_id']
    ride = Ride.get_by_id(ride_id)

    if not ride:
        flash('找不到該行程！', 'danger')
        return redirect(url_for('rides.index'))

    if ride['user_id'] != user_id:
        flash('您沒有權限取消此行程！', 'danger')
        return redirect(url_for('rides.index'))

    success = Ride.delete(ride_id)
    if success:
        flash('行程已成功取消。', 'success')
    else:
        flash('行程取消失敗。', 'danger')

    return redirect(url_for('rides.index'))

@rides_bp.route('/rides/<int:ride_id>')
def detail(ride_id):
    """
    行程詳情。
    司機或乘客瀏覽行程細節。如果是自己發布的，會顯示收到的共乘申請；
    如果是一般使用者，會顯示此行程對應的匹配狀態，若已匹配且完成，則顯示評分功能。
    """
    if 'user_id' not in session:
        flash('請先登入！', 'warning')
        return redirect(url_for('auth.login'))

    user_id = session['user_id']
    ride = Ride.get_by_id(ride_id)

    if not ride:
        flash('找不到該行程！', 'danger')
        return redirect(url_for('rides.index'))

    # 查詢與此行程相關的所有 match 申請
    my_open_opposite_rides = []
    try:
        from app.models import get_db_connection
        with get_db_connection() as conn:
            cursor = conn.cursor()
            
            # 獲取我自己可以用來與之匹配的、狀態為 open 且類型相反的行程
            opposite_type = 'request' if ride['type'] == 'offer' else 'offer'
            cursor.execute(
                "SELECT * FROM rides WHERE user_id = ? AND type = ? AND status = 'open'",
                (user_id, opposite_type)
            )
            my_open_opposite_rides = cursor.fetchall()

            if ride['user_id'] == user_id:
                # 這是我的行程，撈取別人向我申請的 match 列表
                cursor.execute(
                    """SELECT m.*, r.start_point, r.destination, r.departure_time, u.name as applicant_name, u.phone as applicant_phone, u.id as applicant_user_id
                       FROM matches m
                       JOIN rides r ON (m.driver_ride_id = r.id OR m.passenger_ride_id = r.id)
                       JOIN users u ON r.user_id = u.id
                       WHERE (m.driver_ride_id = ? OR m.passenger_ride_id = ?) AND r.user_id != ?""",
                    (ride_id, ride_id, user_id)
                )
                pending_matches = cursor.fetchall()
            else:
                pending_matches = []
            
            # 獲取我自己有沒有針對此行程發送過申請
            cursor.execute(
                """SELECT m.*, dr.user_id as driver_uid, pr.user_id as passenger_uid
                   FROM matches m
                   JOIN rides dr ON m.driver_ride_id = dr.id
                   JOIN rides pr ON m.passenger_ride_id = pr.id
                   WHERE (m.driver_ride_id = ? OR m.passenger_ride_id = ?)
                     AND (dr.user_id = ? OR pr.user_id = ?)""",
                (ride_id, ride_id, user_id, user_id)
            )
            my_match_to_this = cursor.fetchone()
    except Exception as e:
        print(f"Error fetching detail matches: {e}")
        pending_matches = []
        my_match_to_this = None

    # 檢查是否已填過評價
    has_rated = False
    if my_match_to_this and my_match_to_this['status'] == 'completed':
        from app.models.rating import Rating
        has_rated = Rating.has_user_rated(my_match_to_this['id'], user_id)

    return render_template(
        'rides/detail.html',
        ride=ride,
        pending_matches=pending_matches,
        my_match_to_this=my_match_to_this,
        my_opposite_rides=my_open_opposite_rides,
        has_rated=has_rated
    )

@rides_bp.route('/rides/<int:ride_id>/matches')
def matches(ride_id):
    """
    智慧匹配推薦列表。
    展示同路線且出發時間相差正負 2 小時內的行程。
    """
    if 'user_id' not in session:
        flash('請先登入！', 'warning')
        return redirect(url_for('auth.login'))

    user_id = session['user_id']
    ride = Ride.get_by_id(ride_id)

    if not ride:
        flash('找不到該行程！', 'danger')
        return redirect(url_for('rides.index'))

    if ride['user_id'] != user_id:
        flash('您無權查看此行程的匹配資訊！', 'danger')
        return redirect(url_for('rides.index'))

    recommended_matches = Ride.get_matches(ride_id)

    return render_template(
        'rides/matches.html',
        ride=ride,
        matches=recommended_matches
    )

@rides_bp.route('/rides/<int:my_ride_id>/apply/<int:target_ride_id>', methods=['POST'])
def apply_match(my_ride_id, target_ride_id):
    """
    發送共乘申請。將我的行程（A）與對方的行程（B）進行匹配連結。
    """
    if 'user_id' not in session:
        flash('請先登入！', 'warning')
        return redirect(url_for('auth.login'))

    user_id = session['user_id']
    my_ride = Ride.get_by_id(my_ride_id)
    target_ride = Ride.get_by_id(target_ride_id)

    if not my_ride or not target_ride:
        flash('找不到行程！', 'danger')
        return redirect(url_for('rides.index'))

    if my_ride['user_id'] != user_id:
        flash('權限錯誤！', 'danger')
        return redirect(url_for('rides.index'))

    # 分辨哪個是司機、哪個是乘客以正確寫入 Match 表
    if my_ride['type'] == 'offer' and target_ride['type'] == 'request':
        driver_ride_id = my_ride_id
        passenger_ride_id = target_ride_id
    elif my_ride['type'] == 'request' and target_ride['type'] == 'offer':
        driver_ride_id = target_ride_id
        passenger_ride_id = my_ride_id
    else:
        flash('行程類型不匹配，無法共乘！', 'danger')
        return redirect(url_for('rides.detail', ride_id=my_ride_id))

    match_id = Match.create(driver_ride_id, passenger_ride_id)
    if match_id:
        # 發送通知給對方
        msg = f"同學 {session['user_name']} 申請與您的行程匹配（{my_ride['start_point']} ➔ {my_ride['destination']}，時間：{my_ride['departure_time']}）。"
        Notification.send(target_ride['user_id'], msg)
        flash('共乘申請已發送！請靜候對方確認。', 'success')
    else:
        flash('申請發送失敗，或已申請過。', 'warning')

    return redirect(url_for('rides.detail', ride_id=my_ride_id))

@rides_bp.route('/rides/matches/<int:match_id>/accept', methods=['POST'])
def accept_match(match_id):
    """
    接受共乘匹配申請。
    更新匹配狀態為 accepted，且更新行程為 matched。
    """
    if 'user_id' not in session:
        flash('請先登入！', 'warning')
        return redirect(url_for('auth.login'))

    user_id = session['user_id']
    match = Match.get_by_id(match_id)

    if not match:
        flash('找不到此共乘申請！', 'danger')
        return redirect(url_for('rides.index'))

    # 檢查當前登入者是否為此共乘中其中一個行程的發布者，且他必須是被申請人
    # 如果是 driver 且申請人是 passenger，被申請人就是 driver (即 user_id == driver_user_id)
    # 反之亦然。
    if user_id != match['driver_user_id'] and user_id != match['passenger_user_id']:
        flash('您無權處理此共乘申請！', 'danger')
        return redirect(url_for('rides.index'))

    # 誰是發起人，誰是被審核人？
    # 在我們的邏輯中，收到通知點進去的人是接受/拒絕者。
    success = Match.update_status(match_id, 'accepted')
    if success:
        # 決定通知的接收者（不是自己）
        applicant_id = match['passenger_user_id'] if user_id == match['driver_user_id'] else match['driver_user_id']
        msg = f"您的共乘申請已獲 {session['user_name']} 同意！匹配成功（{match['start_point']} ➔ {match['destination']}，時間：{match['departure_time']}）。聯絡電話：{session['user_name']} ({User.get_by_id(user_id)['phone']})"
        Notification.send(applicant_id, msg)
        flash('已接受共乘申請，匹配成功！', 'success')
    else:
        flash('處理失敗！', 'danger')

    return redirect(url_for('rides.index'))

@rides_bp.route('/rides/matches/<int:match_id>/reject', methods=['POST'])
def reject_match(match_id):
    """
    拒絕共乘匹配申請。
    更新匹配狀態為 rejected。
    """
    if 'user_id' not in session:
        flash('請先登入！', 'warning')
        return redirect(url_for('auth.login'))

    user_id = session['user_id']
    match = Match.get_by_id(match_id)

    if not match:
        flash('找不到此共乘申請！', 'danger')
        return redirect(url_for('rides.index'))

    if user_id != match['driver_user_id'] and user_id != match['passenger_user_id']:
        flash('您無權處理此共乘申請！', 'danger')
        return redirect(url_for('rides.index'))

    success = Match.update_status(match_id, 'rejected')
    if success:
        applicant_id = match['passenger_user_id'] if user_id == match['driver_user_id'] else match['driver_user_id']
        msg = f"很遺憾，您的共乘申請（{match['start_point']} ➔ {match['destination']}）被 {session['user_name']} 婉拒了。"
        Notification.send(applicant_id, msg)
        flash('已婉拒該共乘申請。', 'info')
    else:
        flash('處理失敗！', 'danger')

    return redirect(url_for('rides.index'))

@rides_bp.route('/rides/<int:ride_id>/complete', methods=['POST'])
def complete_ride(ride_id):
    """
    標記共乘行程已完成。
    更新為 completed。
    """
    if 'user_id' not in session:
        flash('請先登入！', 'warning')
        return redirect(url_for('auth.login'))

    user_id = session['user_id']
    ride = Ride.get_by_id(ride_id)

    if not ride:
        flash('找不到行程！', 'danger')
        return redirect(url_for('rides.index'))

    if ride['user_id'] != user_id:
        flash('權限錯誤！', 'danger')
        return redirect(url_for('rides.index'))

    # 找出對應的 match
    try:
        from app.models import get_db_connection
        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "SELECT id FROM matches WHERE (driver_ride_id = ? OR passenger_ride_id = ?) AND status = 'accepted'",
                (ride_id, ride_id)
            )
            match_row = cursor.fetchone()
            
            if match_row:
                match_id = match_row['id']
                # 更新整個匹配和行程為 completed
                Match.update_status(match_id, 'completed')
                
                # 發通知通知共乘夥伴前來評價
                match_detail = Match.get_by_id(match_id)
                partner_id = match_detail['passenger_user_id'] if user_id == match_detail['driver_user_id'] else match_detail['driver_user_id']
                msg = f"您的共乘行程（{ride['start_point']} ➔ {ride['destination']}）已結束。請前往對方的個人檔案或行程詳情留下評價吧！"
                Notification.send(partner_id, msg)
                
                flash('共乘行程已標記完成！趕快去給夥伴一個評價吧。', 'success')
            else:
                flash('查無已匹配成功的共乘紀錄，無法標記完成。', 'warning')
    except Exception as e:
        print(f"Error completing ride: {e}")
        flash('標記完成失敗。', 'danger')

    return redirect(url_for('rides.detail', ride_id=ride_id))
