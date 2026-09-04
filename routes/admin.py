import os
from functools import wraps
from flask import (
    Blueprint, render_template, request, redirect, url_for,
    flash, session, current_app, jsonify
)
from werkzeug.utils import secure_filename
from models import db, Infographic, InfographicImage
from utils import (
    generate_unique_filename, allowed_file,
    add_watermark, create_thumbnail, create_detail_image
)

admin_bp = Blueprint('admin', __name__)

MAX_IMAGES = 5  # 最多上传 5 张图


def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not session.get('is_admin'):
            return redirect(url_for('admin.login'))
        return f(*args, **kwargs)
    return decorated_function


def process_image_file(file, upload_folder, watermark_text):
    """处理单张图片：保存原图 + 生成水印图 + 生成缩略图"""
    filename = generate_unique_filename(file.filename)
    base_filename = os.path.splitext(filename)[0] + '.jpg'

    # 保存原图
    original_dir = os.path.join(upload_folder, 'original')
    original_full_path = os.path.join(original_dir, filename)
    file.save(original_full_path)
    original_path = f"uploads/original/{filename}"

    # 生成带水印的图
    watermarked_dir = os.path.join(upload_folder, 'watermarked')
    watermarked_full_path = os.path.join(watermarked_dir, base_filename)
    add_watermark(original_full_path, watermarked_full_path, watermark_text)
    watermarked_path = f"uploads/watermarked/{base_filename}"

    # 生成缩略图
    thumb_dir = os.path.join(upload_folder, 'thumbnails')
    thumb_full_path = os.path.join(thumb_dir, base_filename)
    create_thumbnail(watermarked_full_path, thumb_full_path, max_size=600)
    thumbnail_path = f"uploads/thumbnails/{base_filename}"

    return {
        'original': original_path,
        'watermarked': watermarked_path,
        'thumbnail': thumbnail_path,
    }


def delete_image_files(image_paths, upload_folder):
    """删除一组图片文件"""
    for path_key in ['original', 'watermarked', 'thumbnail']:
        path = image_paths.get(path_key)
        if path:
            full_path = os.path.join(upload_folder, path.replace('uploads/', ''))
            if os.path.exists(full_path):
                try:
                    os.remove(full_path)
                except OSError:
                    pass


@admin_bp.route('/login', methods=['GET', 'POST'])
def login():
    """管理员登录"""
    if request.method == 'POST':
        username = request.form.get('username', '')
        password = request.form.get('password', '')

        config = current_app.config
        if (username == config['ADMIN_USERNAME'] and
                password == config['ADMIN_PASSWORD']):
            session['is_admin'] = True
            session['admin_user'] = username
            return redirect(url_for('admin.dashboard'))
        else:
            flash('用户名或密码错误', 'error')

    return render_template('admin/login.html')


@admin_bp.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('main.index'))


@admin_bp.route('/')
@login_required
def dashboard():
    """后台管理面板"""
    page = request.args.get('page', 1, type=int)
    per_page = 20

    pagination = (
        Infographic.query
        .order_by(Infographic.created_at.desc())
        .paginate(page=page, per_page=per_page, error_out=False)
    )

    return render_template('admin/dashboard.html',
                           items=pagination.items,
                           pagination=pagination)


@admin_bp.route('/upload', methods=['GET', 'POST'])
@login_required
def upload():
    """上传新的信息图（支持最多 5 张图片）"""
    if request.method == 'POST':
        title = request.form.get('title', '').strip()
        summary = request.form.get('summary', '').strip()
        content = request.form.get('content', '')
        sort_order = request.form.get('sort_order', 0, type=int)
        is_published = request.form.get('is_published') == 'on'

        if not title:
            flash('请填写标题', 'error')
            return render_template('admin/upload.html', max_images=MAX_IMAGES)

        # 保存到数据库
        item = Infographic(
            title=title,
            summary=summary,
            content=content,
            sort_order=sort_order,
            is_published=is_published,
        )
        db.session.add(item)
        db.session.flush()  # 获取 id

        # 处理多张图片上传
        files = request.files.getlist('images')
        upload_folder = current_app.config['UPLOAD_FOLDER']
        watermark_text = current_app.config['WATERMARK_TEXT']
        uploaded_count = 0

        for file in files:
            if not file or not file.filename:
                continue

            if uploaded_count >= MAX_IMAGES:
                break

            if not allowed_file(file.filename, current_app.config['ALLOWED_EXTENSIONS']):
                flash(f'不支持的图片格式：{file.filename}', 'error')
                continue

            try:
                img_paths = process_image_file(file, upload_folder, watermark_text)
                img_record = InfographicImage(
                    infographic_id=item.id,
                    original_image=img_paths['original'],
                    watermarked_image=img_paths['watermarked'],
                    thumbnail=img_paths['thumbnail'],
                    sort_order=uploaded_count,
                )
                db.session.add(img_record)
                uploaded_count += 1
            except Exception as e:
                flash(f'图片处理失败：{file.filename}', 'error')

        # 兼容旧字段（第一张作为封面）
        if uploaded_count > 0:
            first_img = item.images[0]
            item.original_image = first_img.original_image
            item.watermarked_image = first_img.watermarked_image
            item.thumbnail = first_img.thumbnail

        db.session.commit()

        if uploaded_count == 0:
            flash('上传成功（未上传图片）', 'success')
        else:
            flash(f'上传成功！共添加 {uploaded_count} 张图片', 'success')
        return redirect(url_for('admin.dashboard'))

    return render_template('admin/upload.html', max_images=MAX_IMAGES)


@admin_bp.route('/edit/<int:item_id>', methods=['GET', 'POST'])
@login_required
def edit(item_id):
    """编辑信息图"""
    item = Infographic.query.get_or_404(item_id)

    if request.method == 'POST':
        item.title = request.form.get('title', '').strip()
        item.summary = request.form.get('summary', '').strip()
        item.content = request.form.get('content', '')
        item.sort_order = request.form.get('sort_order', 0, type=int)
        item.is_published = request.form.get('is_published') == 'on'

        # 处理新增图片
        files = request.files.getlist('images')
        upload_folder = current_app.config['UPLOAD_FOLDER']
        watermark_text = current_app.config['WATERMARK_TEXT']
        current_count = len(item.images)
        added_count = 0

        for file in files:
            if not file or not file.filename:
                continue

            if current_count + added_count >= MAX_IMAGES:
                flash(f'最多只能上传 {MAX_IMAGES} 张图片', 'error')
                break

            if not allowed_file(file.filename, current_app.config['ALLOWED_EXTENSIONS']):
                flash(f'不支持的图片格式：{file.filename}', 'error')
                continue

            try:
                img_paths = process_image_file(file, upload_folder, watermark_text)
                sort_idx = current_count + added_count
                img_record = InfographicImage(
                    infographic_id=item.id,
                    original_image=img_paths['original'],
                    watermarked_image=img_paths['watermarked'],
                    thumbnail=img_paths['thumbnail'],
                    sort_order=sort_idx,
                )
                db.session.add(img_record)
                added_count += 1
            except Exception as e:
                flash(f'图片处理失败：{file.filename}', 'error')

        # 更新封面（第一张）
        if item.images:
            first_img = sorted(item.images, key=lambda x: x.sort_order)[0]
            item.original_image = first_img.original_image
            item.watermarked_image = first_img.watermarked_image
            item.thumbnail = first_img.thumbnail

        db.session.commit()
        flash('更新成功！', 'success')
        return redirect(url_for('admin.dashboard'))

    return render_template('admin/upload.html',
                           item=item,
                           images=item.images,
                           max_images=MAX_IMAGES)


@admin_bp.route('/image/<int:image_id>/delete', methods=['POST'])
@login_required
def delete_image(image_id):
    """删除单张图片"""
    img = InfographicImage.query.get_or_404(image_id)
    item_id = img.infographic_id

    upload_folder = current_app.config['UPLOAD_FOLDER']
    delete_image_files(
        {
            'original': img.original_image,
            'watermarked': img.watermarked_image,
            'thumbnail': img.thumbnail,
        },
        upload_folder
    )

    db.session.delete(img)
    db.session.commit()

    # 重新排序
    item = Infographic.query.get(item_id)
    for idx, img in enumerate(item.images):
        img.sort_order = idx

    # 更新封面
    if item.images:
        first = item.images[0]
        item.original_image = first.original_image
        item.watermarked_image = first.watermarked_image
        item.thumbnail = first.thumbnail
    else:
        item.original_image = None
        item.watermarked_image = None
        item.thumbnail = None

    db.session.commit()

    return jsonify({'success': True})


@admin_bp.route('/image/<int:image_id>/move', methods=['POST'])
@login_required
def move_image(image_id):
    """移动图片排序（direction: up/down）"""
    img = InfographicImage.query.get_or_404(image_id)
    direction = request.json.get('direction', 'up') if request.is_json else request.form.get('direction', 'up')

    item_images = sorted(
        InfographicImage.query.filter_by(infographic_id=img.infographic_id).all(),
        key=lambda x: x.sort_order
    )
    idx = next(i for i, im in enumerate(item_images) if im.id == image_id)

    if direction == 'up' and idx > 0:
        # 和前一张交换
        item_images[idx].sort_order, item_images[idx - 1].sort_order = \
            item_images[idx - 1].sort_order, item_images[idx].sort_order
    elif direction == 'down' and idx < len(item_images) - 1:
        # 和后一张交换
        item_images[idx].sort_order, item_images[idx + 1].sort_order = \
            item_images[idx + 1].sort_order, item_images[idx].sort_order

    db.session.commit()

    # 更新封面
    item = Infographic.query.get(img.infographic_id)
    if item.images:
        first = item.images[0]
        item.original_image = first.original_image
        item.watermarked_image = first.watermarked_image
        item.thumbnail = first.thumbnail
        db.session.commit()

    return jsonify({'success': True})


@admin_bp.route('/delete/<int:item_id>', methods=['POST'])
@login_required
def delete(item_id):
    """删除信息图"""
    item = Infographic.query.get_or_404(item_id)

    # 删除所有图片文件
    upload_folder = current_app.config['UPLOAD_FOLDER']
    for img in item.images:
        delete_image_files(
            {
                'original': img.original_image,
                'watermarked': img.watermarked_image,
                'thumbnail': img.thumbnail,
            },
            upload_folder
        )

    # 兼容旧字段
    if item.thumbnail and not item.images:
        delete_image_files(
            {
                'original': item.original_image,
                'watermarked': item.watermarked_image,
                'thumbnail': item.thumbnail,
            },
            upload_folder
        )

    db.session.delete(item)
    db.session.commit()

    flash('已删除', 'success')
    return redirect(url_for('admin.dashboard'))


@admin_bp.route('/toggle/<int:item_id>', methods=['POST'])
@login_required
def toggle_publish(item_id):
    """切换发布状态"""
    item = Infographic.query.get_or_404(item_id)
    item.is_published = not item.is_published
    db.session.commit()
    return jsonify({'success': True, 'is_published': item.is_published})
