from flask import Blueprint, jsonify, session, request
from app.models.notification import Notification

notifications_bp = Blueprint('notifications', __name__, url_prefix='/notifications')

@notifications_bp.route('/poll', methods=['GET'])
def poll():
    """
    非同步輪詢 API。
    由前端 JS 每隔數秒定時請求，回傳該登入使用者最新的未讀通知列表。
    """
    if 'user_id' not in session:
        return jsonify({'status': 'unauthorized', 'unread_count': 0, 'notifications': []}), 401

    user_id = session['user_id']
    unread_list = Notification.get_unread_by_user(user_id)
    
    # 格式化輸出
    notifications_data = []
    for item in unread_list:
        notifications_data.append({
            'id': item['id'],
            'message': item['message'],
            'created_at': item['created_at']
        })

    return jsonify({
        'status': 'success',
        'unread_count': len(notifications_data),
        'notifications': notifications_data
    })

@notifications_bp.route('/<int:notification_id>/read', methods=['POST'])
def mark_read(notification_id):
    """
    將指定通知標記為已讀。
    """
    if 'user_id' not in session:
        return jsonify({'status': 'unauthorized'}), 401

    success = Notification.mark_as_read(notification_id)
    if success:
        return jsonify({'status': 'success'})
    else:
        return jsonify({'status': 'failed'}), 400

@notifications_bp.route('/read-all', methods=['POST'])
def read_all():
    """
    將當前使用者的所有通知標記為已讀。
    """
    if 'user_id' not in session:
        return jsonify({'status': 'unauthorized'}), 401

    user_id = session['user_id']
    success = Notification.mark_all_as_read(user_id)
    if success:
        return jsonify({'status': 'success'})
    else:
        return jsonify({'status': 'failed'}), 400
