from datetime import datetime
from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()


class Infographic(db.Model):
    """信息图表模型"""
    __tablename__ = 'infographics'

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(255), nullable=False)
    summary = db.Column(db.Text, nullable=True)
    content = db.Column(db.Text, nullable=True)
    # 保留旧字段用于兼容（旧数据的封面图）
    original_image = db.Column(db.String(500), nullable=True)
    watermarked_image = db.Column(db.String(500), nullable=True)
    thumbnail = db.Column(db.String(500), nullable=True)
    view_count = db.Column(db.Integer, default=0)
    sort_order = db.Column(db.Integer, default=0)
    is_published = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # 关联图片（一对多）
    images = db.relationship(
        'InfographicImage',
        backref='infographic',
        order_by='InfographicImage.sort_order.asc()',
        cascade='all, delete-orphan'
    )

    @property
    def cover_thumbnail(self):
        """获取封面缩略图：优先用第一张关联图，否则用旧字段"""
        if self.images:
            return self.images[0].thumbnail
        return self.thumbnail

    @property
    def cover_watermarked(self):
        """获取封面水印图"""
        if self.images:
            return self.images[0].watermarked_image
        return self.watermarked_image

    def get_all_images(self):
        """获取所有展示图片（新表 + 旧字段兼容）"""
        if self.images:
            return [
                {
                    'id': img.id,
                    'thumbnail': img.thumbnail,
                    'watermarked_image': img.watermarked_image,
                    'original_image': img.original_image,
                }
                for img in self.images
            ]
        # 兼容旧数据
        if self.watermarked_image:
            return [{
                'id': 0,
                'thumbnail': self.thumbnail,
                'watermarked_image': self.watermarked_image,
                'original_image': self.original_image,
            }]
        return []

    def to_dict(self):
        return {
            'id': self.id,
            'title': self.title,
            'summary': self.summary,
            'content': self.content,
            'cover_thumbnail': self.cover_thumbnail,
            'cover_watermarked': self.cover_watermarked,
            'images_count': len(self.images) if self.images else (1 if self.thumbnail else 0),
            'view_count': self.view_count,
            'created_at': self.created_at.strftime('%Y-%m-%d %H:%M:%S') if self.created_at else '',
            'updated_at': self.updated_at.strftime('%Y-%m-%d %H:%M:%S') if self.updated_at else '',
        }


class InfographicImage(db.Model):
    """信息图图片表（支持多图）"""
    __tablename__ = 'infographic_images'

    id = db.Column(db.Integer, primary_key=True)
    infographic_id = db.Column(
        db.Integer,
        db.ForeignKey('infographics.id', ondelete='CASCADE'),
        nullable=False
    )
    original_image = db.Column(db.String(500), nullable=False)
    watermarked_image = db.Column(db.String(500), nullable=False)
    thumbnail = db.Column(db.String(500), nullable=False)
    sort_order = db.Column(db.Integer, default=0)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
