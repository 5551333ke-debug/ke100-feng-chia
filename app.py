from app import create_app

app = create_app()

if __name__ == '__main__':
    # 預設在本機 5000 端口運行
    app.run(debug=True)
