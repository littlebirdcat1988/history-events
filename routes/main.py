from flask import Blueprint, render_template, request, redirect, url_for, flash, session
from models import db, Infographic
from config import Config

main_bp = Blueprint('main', __name__)


@main_bp.route('/')
def index():
    """概览页 - 信息图列表"""
    page = request.args.get('page', 1, type=int)
    per_page = 12

    pagination = (
        Infographic.query
        .filter_by(is_published=True)
        .order_by(Infographic.sort_order.asc(), Infographic.created_at.desc())
        .paginate(page=page, per_page=per_page, error_out=False)
    )

    items = pagination.items

    # 统计总浏览量
    from sqlalchemy import func
    total_views = db.session.query(
        func.coalesce(func.sum(Infographic.view_count), 0)
    ).filter_by(is_published=True).scalar()

    return render_template('index.html',
                           items=items,
                           pagination=pagination,
                           total_views=total_views)


@main_bp.route('/detail/<int:item_id>')
def detail(item_id):
    """详情页"""
    item = Infographic.query.get_or_404(item_id)

    # 增加浏览量
    item.view_count = (item.view_count or 0) + 1
    db.session.commit()

    # 上下篇
    prev_item = (
        Infographic.query
        .filter(Infographic.id < item_id, Infographic.is_published == True)
        .order_by(Infographic.id.desc())
        .first()
    )
    next_item = (
        Infographic.query
        .filter(Infographic.id > item_id, Infographic.is_published == True)
        .order_by(Infographic.id.asc())
        .first()
    )

    return render_template('detail.html',
                           item=item,
                           prev_item=prev_item,
                           next_item=next_item)
