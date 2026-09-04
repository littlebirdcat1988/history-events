-- 创建数据库
CREATE DATABASE IF NOT EXISTS history_events
  DEFAULT CHARACTER SET utf8mb4
  DEFAULT COLLATE utf8mb4_unicode_ci;

USE history_events;

-- 信息图表表
CREATE TABLE IF NOT EXISTS infographics (
  id INT AUTO_INCREMENT PRIMARY KEY,
  title VARCHAR(255) NOT NULL COMMENT '标题',
  summary TEXT COMMENT '摘要（概览页展示）',
  content LONGTEXT COMMENT '正文（富文本）',
  original_image VARCHAR(500) COMMENT '原图路径',
  watermarked_image VARCHAR(500) COMMENT '带水印图路径',
  thumbnail VARCHAR(500) COMMENT '缩略图路径',
  view_count INT DEFAULT 0 COMMENT '浏览次数',
  sort_order INT DEFAULT 0 COMMENT '排序权重',
  is_published TINYINT DEFAULT 1 COMMENT '是否发布 1=发布 0=草稿',
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  INDEX idx_published (is_published),
  INDEX idx_sort (sort_order, created_at DESC)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='信息图表表';
