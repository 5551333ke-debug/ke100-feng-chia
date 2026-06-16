from flask import Blueprint, request, redirect, url_for, flash, session
from app.models.rating import Rating
from app.models.match import Match
from app.models.notification import Notification

ratings_bp = Blueprint('ratings', __name__, url_prefix='/ratings')

@ratings_bp.route('/submit', methods=['POST'])
def submit():
    """
    提交星等評分與評論。
    """
    if 'user_id' not in session:
        flash('請先登入！', 'warning')
        return redirect(url_for('auth.login'))

    user_id = session['user_id']
    match_id = request.form.get('match_id')
    stars = request.form.get('stars')
    comment = request.form.get('comment', '').strip()

    if not (match_id and stars):
        flash('評分資訊不完整！', 'danger')
        return redirect(url_for('rides.index'))

    try:
        match_id_val = int(match_id)
        stars_val = int(stars)
        if stars_val < 1 or stars_val > 5:
            raise ValueError
    except ValueError:
        flash('評分星等必須在 1 至 5 顆星之間！', 'danger')
        return redirect(url_for('rides.index'))

    # 取得匹配詳情
    match = Match.get_by_id(match_id_val)
    if not match:
        flash('找不到該次共乘紀錄！', 'danger')
        return redirect(url_for('rides.index'))

    # 確認使用者是該次共乘的人，並判斷受評者是誰
    if user_id == match['driver_user_id']:
        evaluatee_id = match['passenger_user_id']
    elif user_id == match['passenger_user_id']:
        evaluatee_id = match['driver_user_id']
    else:
        flash('您無權評價此行程！', 'danger')
        return redirect(url_for('rides.index'))

    # 檢查是否已評價過
    if Rating.has_user_rated(match_id_val, user_id):
        flash('您已經針對此行程填過評價囉！', 'warning')
        return redirect(url_for('auth.profile'))

    # 建立評價
    rating_id = Rating.create(match_id_val, user_id, evaluatee_id, stars_val, comment)
    if rating_id:
        # 發通知給受評人
        msg = f"同學 {session['user_name']} 給予了您一份新的 {stars_val} 星評價！"
        Notification.send(evaluatee_id, msg)
        flash('感謝您的評分，評價已成功送出！', 'success')
    else:
        flash('評價送出失敗，請重試。', 'danger')

    return redirect(url_for('auth.profile'))
