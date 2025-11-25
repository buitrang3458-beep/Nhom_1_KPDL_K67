from flask import Flask, render_template, request
from ultralytics import YOLO
from flask_sqlalchemy import SQLAlchemy
from datetime import datetime
import os, cv2, uuid, requests

# ===================================
# 1️⃣ KHỞI TẠO FLASK APP
# ===================================
app = Flask(__name__)

UPLOAD_FOLDER = 'static/uploads'
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER

# ===================================
# 2️⃣ CẤU HÌNH SQL SERVER
# ===================================
app.config['SQLALCHEMY_DATABASE_URI'] = (
    "mssql+pyodbc://localhost/YOLO_APP?driver=ODBC+Driver+17+for+SQL+Server"
)
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)

# ===================================
# 3️⃣ ĐỊNH NGHĨA MODEL SQLALCHEMY
# ===================================
class HinhAnh(db.Model):
    __tablename__ = 'HinhAnh'
    MaAnh = db.Column(db.Integer, primary_key=True, autoincrement=True)
    TenFile = db.Column(db.String(255), nullable=False)
    DuongDan = db.Column(db.String(500), nullable=False)
    MaRau = db.Column(db.Integer, nullable=True)
    MaNguoiDung = db.Column(db.Integer, nullable=True)
    Nguon = db.Column(db.String(50), default='Người dùng')
    ThoiGian = db.Column(db.DateTime, server_default=db.func.getdate())

class LoaiRau(db.Model):
    __tablename__ = 'LoaiRau'
    MaRau = db.Column(db.Integer, primary_key=True, autoincrement=False)  # <-- KHÔNG dùng IDENTITY
    TenRau = db.Column(db.String(255), nullable=False)

class DuDoan(db.Model):
    __tablename__ = 'DuDoan'
    MaDuDoan = db.Column(db.Integer, primary_key=True, autoincrement=True)
    MaAnh = db.Column(db.Integer, db.ForeignKey('HinhAnh.MaAnh'))
    MaRauDuDoan = db.Column(db.Integer, db.ForeignKey('LoaiRau.MaRau'))
    MaMH = db.Column(db.Integer)
    DoTinCay = db.Column(db.Float)

# ===================================
# 4️⃣ NẠP MÔ HÌNH YOLO
# ===================================
model = YOLO("D:/yolo_web_copy/best.pt")  # Thay đường dẫn model của bạn

# ===================================
# 5️⃣ ROUTE TRANG CHÍNH
# ===================================
@app.route('/')
def index():
    return render_template('index.html')

# ===================================
# 6️⃣ ROUTE DỰ ĐOÁN
# ===================================
@app.route('/detect', methods=['POST'])
def detect():
    file = request.files.get('image')
    image_url = request.form.get('image_url')

    filename = str(uuid.uuid4()) + '.jpg'
    filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)

    # Upload từ máy
    if file and file.filename:
        file.save(filepath)

    # Upload từ URL
    elif image_url:
        try:
            response = requests.get(image_url, timeout=5)
            if response.status_code != 200:
                return f"Lỗi tải ảnh từ URL: status {response.status_code}", 400
            img_data = response.content
            if not img_data:
                return "Ảnh tải về rỗng!", 400
            with open(filepath, 'wb') as f:
                f.write(img_data)

            # Kiểm tra cv2 có đọc được ảnh không
            test_img = cv2.imread(filepath)
            if test_img is None:
                return "Ảnh tải về không hợp lệ hoặc không đọc được!", 400

        except Exception as e:
            return f"Lỗi tải ảnh từ URL: {str(e)}", 400
    else:
        return "Vui lòng chọn ảnh hoặc nhập URL hợp lệ!", 400

    # YOLO nhận dạng
    results = model(filepath)[0]
    image = cv2.imread(filepath)
    if image is None:
        return "Không đọc được ảnh để xử lý YOLO!", 400
    predictions = []

    # Lưu ảnh gốc vào DB
    new_image = HinhAnh(
        TenFile=filename,
        DuongDan=filepath,
        MaRau=None,
        MaNguoiDung=1,
        Nguon='Người dùng'
    )
    db.session.add(new_image)
    db.session.flush()  # flush trước để MaAnh có giá trị
    ma_anh = new_image.MaAnh

    # Xử lý từng object
    for r in results.boxes:
        x1, y1, x2, y2 = map(int, r.xyxy[0])
        cls = int(r.cls[0])
        conf = float(r.conf[0])

        label_name = model.names[cls]
        label = f"{label_name} {conf:.2f}"
        predictions.append(label)

        color = (0, 255, 0)
        cv2.rectangle(image, (x1, y1), (x2, y2), color, 2)

        # Text box
        (w, h), _ = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.6, 1)
        cv2.rectangle(image, (x1, y1 - 25), (x1 + w + 5, y1), color, -1)
        cv2.putText(image, label, (x1 + 3, y1 - 7),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 0), 2)

        ma_rau = cls + 1

        # Lưu loại rau nếu chưa tồn tại
        loai_rau = LoaiRau.query.filter_by(MaRau=ma_rau).first()
        if not loai_rau:
            loai_rau = LoaiRau(MaRau=ma_rau, TenRau=label_name)
            db.session.add(loai_rau)
            db.session.flush()  # flush trước khi insert DuDoan

        # Lưu kết quả dự đoán
        du_doan = DuDoan(
            MaAnh=ma_anh,
            MaRauDuDoan=ma_rau,
            MaMH=1,
            DoTinCay=conf
        )
        db.session.add(du_doan)

    db.session.commit()  # commit cuối cùng

    # Lưu ảnh kết quả
    result_path = os.path.join(app.config['UPLOAD_FOLDER'], 'result_' + filename)
    cv2.imwrite(result_path, image)

    return render_template(
        "index.html",
        result_image='uploads/' + 'result_' + filename,
        predictions=predictions
    )

# ===================================
# 7️⃣ CHẠY ỨNG DỤNG
# ===================================
if __name__ == "__main__":
    app.run(debug=True)
