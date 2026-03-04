from flask import Flask, request, send_file, jsonify
from flask_cors import CORS
from flask_sqlalchemy import SQLAlchemy
from docxtpl import DocxTemplate
import os
import datetime
import json

app = Flask(__name__)
CORS(app)

# ================= 数据库配置 =================
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///contracts.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
db = SQLAlchemy(app)


class ContractHistory(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    template_name = db.Column(db.String(100))  # 记录使用了哪个模板
    record_name = db.Column(db.String(200))  # 这条记录的自定义名称（如: 张三的合同）
    data_json = db.Column(db.Text)  # 核心：用 JSON 文本存储所有动态填写的字段
    created_at = db.Column(db.DateTime, default=datetime.datetime.now)


with app.app_context():
    db.create_all()


# ================= 业务逻辑 =================

# 1. 动态获取所有模板及它们内部需要的变量字段
@app.route('/api/templates', methods=['GET'])
def get_templates():
    template_dir = 'templates'
    if not os.path.exists(template_dir):
        os.makedirs(template_dir)

    templates_info = []
    for f in os.listdir(template_dir):
        if f.endswith('.docx'):
            doc_path = os.path.join(template_dir, f)
            try:
                doc = DocxTemplate(doc_path)
                # 自动提取 Word 里的所有 {{ 占位符 }}
                fields = list(doc.get_undeclared_template_variables())
                templates_info.append({
                    "name": f,
                    "fields": fields
                })
            except Exception as e:
                print(f"解析模板 {f} 失败: {e}")

    return jsonify(templates_info)


# 2. 获取历史填写记录
@app.route('/api/history', methods=['GET'])
def get_history():
    records = ContractHistory.query.order_by(ContractHistory.created_at.desc()).all()
    history_list = []
    for r in records:
        history_list.append({
            'id': r.id,
            'template_name': r.template_name,
            'record_name': r.record_name,
            # 将存入时的文本重新解析成字典给前端
            'dynamic_data': json.loads(r.data_json) if r.data_json else {},
            'date': r.created_at.strftime('%Y-%m-%d %H:%M')
        })
    return jsonify(history_list)


# 3. 生成合同并保存数据
@app.route('/api/generate', methods=['POST'])
def generate_contract():
    data = request.json
    selected_template = data.get('template_name')
    record_name = data.get('record_name', '未命名记录')
    dynamic_data = data.get('dynamic_data', {})  # 所有动态填写的字段数据

    if not selected_template:
        return "未选择模板", 400

    # 1. 存入数据库
    save_to_db = data.get('save_to_db', True)
    if save_to_db:
        new_record = ContractHistory(
            template_name=selected_template,
            record_name=record_name,
            data_json=json.dumps(dynamic_data, ensure_ascii=False)
        )
        db.session.add(new_record)
        db.session.commit()

    # 2. 生成 Word 文档
    template_path = os.path.join('templates', selected_template)
    if not os.path.exists(template_path):
        return "模板文件不存在", 404

    doc = DocxTemplate(template_path)
    # 动态渲染：没填写的字段默认为空，完全兼容
    doc.render(dynamic_data)

    # 3. 导出文档
    output_dir = 'outputs'
    if not os.path.exists(output_dir):
        os.makedirs(output_dir)

    timestamp = datetime.datetime.now().strftime('%Y%m%d%H%M%S')
    output_filename = f"{record_name}_{timestamp}.docx"
    output_path = os.path.join(output_dir, output_filename)
    doc.save(output_path)

    return send_file(output_path, as_attachment=True)


if __name__ == '__main__':
    app.run(debug=True, port=5000)