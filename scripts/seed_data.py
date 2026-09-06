"""
初始化数据库并填充示例数据
运行方式：python3 scripts/seed_data.py
"""
import os
import sys

# 确保项目根目录在路径中
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app import create_app
from models import db, Infographic
from utils import add_watermark, create_thumbnail
from PIL import Image, ImageDraw, ImageFont
import random


def create_sample_image(title, color_bg, color_accent, output_path, size=(800, 600)):
    """生成示例信息图"""
    img = Image.new('RGB', size, color=color_bg)
    draw = ImageDraw.Draw(img)

    # 尝试加载字体（跨平台：macOS / Linux CJK）
    def _font(size):
        for p in [
            "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
            "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc",
            "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
            "/usr/share/fonts/truetype/noto/NotoSansCJK-Regular.ttc",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        ]:
            try:
                return ImageFont.truetype(p, size)
            except (OSError, IOError):
                continue
        return ImageFont.load_default()

    title_font = _font(36)
    subtitle_font = _font(18)

    w, h = size

    # 装饰性几何图形
    for i in range(8):
        x = random.randint(50, w - 100)
        y = random.randint(80, h - 100)
        r = random.randint(20, 60)
        shape = random.choice(['circle', 'rect', 'line'])
        alpha_color = tuple(
            min(255, c + random.randint(-30, 30)) for c in color_accent
        )

        if shape == 'circle':
            draw.ellipse([x, y, x + r, y + r], fill=alpha_color)
        elif shape == 'rect':
            draw.rectangle([x, y, x + r, y + r * 0.6], fill=alpha_color)
        else:
            draw.line([x, y, x + r * 2, y + r], fill=alpha_color, width=3)

    # 底部大色块装饰
    draw.rectangle([0, h - 120, w, h], fill=color_accent)

    # 标题文字
    bbox = draw.textbbox((0, 0), title, font=title_font)
    tw = bbox[2] - bbox[0]
    draw.text(((w - tw) / 2, 60), title, fill=(255, 255, 255), font=title_font)

    # 副标题
    subtitle = "Historical Infographic · 历史信息图"
    bbox2 = draw.textbbox((0, 0), subtitle, font=subtitle_font)
    sw = bbox2[2] - bbox2[0]
    draw.text(((w - sw) / 2, 110), subtitle, fill=(255, 255, 255, 180), font=subtitle_font)

    # 模拟图表元素
    chart_y = h - 200
    bar_colors = [(255, 255, 255, 200), (255, 255, 255, 150), (255, 255, 255, 100)]
    for i in range(5):
        bar_h = random.randint(40, 100)
        bar_x = 100 + i * 140
        bar_w = 60
        draw.rectangle(
            [bar_x, chart_y - bar_h, bar_x + bar_w, chart_y],
            fill=bar_colors[i % 3]
        )

    img.save(output_path, 'JPEG', quality=92)
    return output_path


def main():
    app = create_app()

    with app.app_context():
        # 检查表是否已有数据
        count = Infographic.query.count()
        if count > 0:
            print(f"数据库中已有 {count} 条数据，跳过初始化。")
            print("如需重新初始化，请删除 instance/history_events.db 文件后再运行。")
            return

        print("正在生成示例图片...")

        upload_folder = app.config['UPLOAD_FOLDER']
        watermark_text = app.config['WATERMARK_TEXT']

        # 示例数据
        samples = [
            {
                'title': '唐宋八大家的文学地图',
                'summary': '一张图读懂唐宋八大家的生平轨迹、代表作品与文学成就，俯瞰中国古文运动的黄金时代。',
                'content': '''
<h2>唐宋八大家概览</h2>
<p>唐宋八大家，又称唐宋古文八大家，是中国唐代韩愈、柳宗元和宋代苏轼、苏洵、苏辙、王安石、曾巩、欧阳修八位散文家的合称。</p>
<blockquote>文起八代之衰，而道济天下之溺。——苏轼评韩愈</blockquote>
<h3>唐代二家</h3>
<ul>
<li><strong>韩愈</strong>（768—824）：字退之，河南河阳人，世称韩昌黎。古文运动的倡导者，被后人尊为"唐宋八大家"之首。</li>
<li><strong>柳宗元</strong>（773—819）：字子厚，河东人，世称柳河东。与韩愈共同倡导唐代古文运动，并称"韩柳"。</li>
</ul>
<h3>宋代六家</h3>
<ul>
<li><strong>欧阳修</strong>（1007—1072）：字永叔，号醉翁，晚号六一居士。北宋文坛领袖。</li>
<li><strong>苏洵</strong>（1009—1066）：字明允，号老泉。苏轼、苏辙之父，合称"三苏"。</li>
<li><strong>苏轼</strong>（1037—1101）：字子瞻，号东坡居士。北宋中期文坛领袖，诗词文书画皆精。</li>
<li><strong>苏辙</strong>（1039—1112）：字子由，号颍滨遗老。苏轼之弟，与父兄并称"三苏"。</li>
<li><strong>王安石</strong>（1021—1086）：字介甫，号半山。北宋政治家、文学家，主持熙宁变法。</li>
<li><strong>曾巩</strong>（1019—1083）：字子固，世称南丰先生。欧阳修弟子，以散文著称。</li>
</ul>
<p>这八位大家的散文创作，代表了唐宋古文运动的最高成就，对中国古代文学发展产生了深远影响。</p>
                ''',
                'bg': (44, 62, 80),
                'accent': (192, 57, 43),
                'size': (800, 600),
            },
            {
                'title': '丝绸之路的千年变迁',
                'summary': '从张骞出使西域到一带一路，丝绸之路跨越两千年的兴衰脉络，一张图读懂东西方文明的交汇之路。',
                'content': '''
<h2>丝绸之路的起源</h2>
<p>丝绸之路始于汉代，公元前138年，张骞出使西域，开辟了以长安为起点，经甘肃、新疆，到中亚、西亚，并连接地中海各国的陆上通道。</p>
<h3>主要路线</h3>
<ol>
<li><strong>沙漠丝绸之路</strong>：从长安出发，经河西走廊，出玉门关、阳关，沿塔里木盆地南北缘西行</li>
<li><strong>草原丝绸之路</strong>：沿阴山、天山以北的草原地带西行</li>
<li><strong>海上丝绸之路</strong>：从广州、泉州等港口出发，经南海、印度洋到达阿拉伯和非洲</li>
</ol>
<h3>重要节点城市</h3>
<ul>
<li>长安（今西安）：起点</li>
<li>敦煌：咽喉要道，东西文化交汇</li>
<li>撒马尔罕：中亚重镇</li>
<li>君士坦丁堡：东西方贸易枢纽</li>
<li>罗马：终点</li>
</ul>
<blockquote>丝绸之路不仅是商品贸易之路，更是文化交流、宗教传播、民族融合之路。</blockquote>
<p>2013年，中国提出"一带一路"倡议，古老的丝绸之路在新时代焕发新的生机。</p>
                ''',
                'bg': (211, 84, 0),
                'accent': (243, 156, 18),
                'size': (700, 900),
            },
            {
                'title': '中国古代科举制度演变史',
                'summary': '从隋炀帝设进士科到清末废除，科举制度存续1300年，深刻塑造了中国的社会结构与文化心理。',
                'content': '''
<h2>科举制度的诞生</h2>
<p>隋朝统一全国后，隋文帝废除九品中正制，开始采用分科考试的方式选拔官员。隋炀帝大业元年（605年）设进士科，标志着科举制度正式诞生。</p>
<h3>发展历程</h3>
<ol>
<li><strong>隋唐</strong>：创立与初步发展，科目繁多，以明经、进士两科最受重视</li>
<li><strong>宋代</strong>：完善与兴盛，殿试成为定制，实行糊名、誊录制</li>
<li><strong>明清</strong>：鼎盛与僵化，八股取士，考试内容局限于四书五经</li>
<li><strong>清末</strong>：废除（1905年），推行新式教育</li>
</ol>
<h3>考试层级（明清）</h3>
<ul>
<li>院试 → 秀才（生员）</li>
<li>乡试 → 举人（第一名称解元）</li>
<li>会试 → 贡士（第一名称会元）</li>
<li>殿试 → 进士（第一甲三名：状元、榜眼、探花）</li>
</ul>
<blockquote>十年寒窗无人问，一举成名天下知。</blockquote>
<p>科举制度是世界上延续时间最长的人才选拔制度，对西方文官制度的建立也产生了重要影响。</p>
                ''',
                'bg': (39, 174, 96),
                'accent': (30, 130, 76),
                'size': (800, 500),
            },
            {
                'title': '四大发明的传播路径',
                'summary': '造纸术、印刷术、火药、指南针——改变世界的四大发明，是如何从中国走向全球的？',
                'content': '''
<h2>造纸术</h2>
<p>东汉蔡伦改进造纸术（105年），使纸张成为主要书写材料。</p>
<ul>
<li>传播路径：中国 → 朝鲜（384年）→ 日本（610年）→ 中亚（751年怛罗斯之战后）→ 阿拉伯 → 欧洲（12世纪）</li>
</ul>
<h2>印刷术</h2>
<p>唐代雕版印刷，北宋毕昇发明活字印刷术（约1041-1048年）。</p>
<ul>
<li>传播路径：中国 → 朝鲜 → 日本 → 波斯 → 埃及 → 欧洲（15世纪古腾堡金属活字）</li>
</ul>
<h2>火药</h2>
<p>唐代炼丹家发明，唐末开始用于军事。</p>
<ul>
<li>传播路径：中国 → 阿拉伯（13世纪）→ 欧洲（14世纪）</li>
</ul>
<h2>指南针</h2>
<p>战国时期出现司南，北宋时期指南针用于航海。</p>
<ul>
<li>传播路径：中国 → 阿拉伯（12世纪末）→ 欧洲（13世纪初）</li>
</ul>
<blockquote>英国哲学家弗朗西斯·培根曾说，印刷术、火药、指南针这三种发明已经在世界范围内把事物的全部面貌和情况都改变了。</blockquote>
<p>四大发明是中国对世界文明的伟大贡献，深刻影响了人类历史的进程。</p>
                ''',
                'bg': (52, 73, 94),
                'accent': (230, 126, 34),
                'size': (900, 700),
            },
            {
                'title': '中国古代建筑艺术',
                'summary': '从斗拱到飞檐，从宫殿到园林，一图看懂中国古建筑的结构之美与哲学智慧。',
                'content': '''
<h2>中国古建筑的特点</h2>
<p>中国古代建筑以木材为主要建筑材料，以斗拱为结构核心，形成了独特的建筑体系。</p>
<h3>主要结构元素</h3>
<ul>
<li><strong>台基</strong>：建筑的基座，具有防潮、承重、等级象征的作用</li>
<li><strong>木构架</strong>：立柱、横梁、顺檩等构件构成的框架体系</li>
<li><strong>斗拱</strong>：中国古建筑特有的构件，承上启下，传递荷载</li>
<li><strong>屋顶</strong>：庑殿顶、歇山顶、悬山顶、硬山顶、攒尖顶等多种形式</li>
</ul>
<h3>建筑类型</h3>
<ol>
<li><strong>宫殿建筑</strong>：故宫、大明宫等，体现皇权至上</li>
<li><strong>寺庙建筑</strong>：佛光寺、南禅寺等，融合宗教与世俗</li>
<li><strong>园林建筑</strong>：苏州园林、颐和园等，追求天人合一</li>
<li><strong>民居建筑</strong>：北京四合院、福建土楼、陕北窑洞等，因地制宜</li>
</ol>
<blockquote>虽由人作，宛自天开。——《园冶》</blockquote>
<p>中国古建筑不仅是工程技术的结晶，更是中国传统文化的物质载体，蕴含着丰富的哲学思想与审美追求。</p>
                ''',
                'bg': (142, 68, 173),
                'accent': (155, 89, 182),
                'size': (600, 800),
            },
            {
                'title': '万里长城的修建史',
                'summary': '从春秋战国到明代，长城的修建跨越两千余年。它不是一道墙，而是一部用砖石写就的边疆史。',
                'content': '''
<h2>长城的起源</h2>
<p>长城始建于春秋战国时期，当时各国为防御北方游牧民族和邻国而修筑边墙。</p>
<h3>各时期修建</h3>
<ol>
<li><strong>春秋战国</strong>：楚国方城、齐国长城、燕国长城、赵国长城、秦国长城等</li>
<li><strong>秦代</strong>：秦始皇统一六国后，将各国长城连接起来，"万里长城"之名由此而来</li>
<li><strong>汉代</strong>：汉武帝时期大规模修筑，向西延伸至河西走廊，保护丝绸之路</li>
<li><strong>北魏、北齐、北周</strong>：北方政权继续修筑，防御柔然、突厥</li>
<li><strong>隋代</strong>：隋文帝、炀帝都曾修筑长城</li>
<li><strong>明代</strong>：长城修建的巅峰时期，今天我们看到的长城主要是明长城</li>
</ol>
<h3>明长城重要关隘</h3>
<ul>
<li>山海关："天下第一关"</li>
<li>居庸关：北京西北门户</li>
<li>雁门关："九塞尊崇第一关"</li>
<li>嘉峪关：明长城西起点</li>
</ul>
<blockquote>不到长城非好汉，屈指行程二万。——毛泽东</blockquote>
<p>1987年，长城被列入世界文化遗产名录，成为中华民族的象征和人类建筑史上的奇迹。</p>
                ''',
                'bg': (183, 149, 111),
                'accent': (101, 67, 33),
                'size': (800, 550),
            },
        ]

        for i, sample in enumerate(samples, 1):
            print(f"  生成第 {i}/{len(samples)} 张：{sample['title']}")

            # 生成示例原图
            filename = f"sample_{i}.jpg"
            base_filename = f"sample_{i}.jpg"

            original_dir = os.path.join(upload_folder, 'original')
            original_path = os.path.join(original_dir, filename)
            create_sample_image(
                sample['title'], sample['bg'], sample['accent'],
                original_path, sample['size']
            )

            # 生成带水印图
            watermarked_dir = os.path.join(upload_folder, 'watermarked')
            watermarked_path = os.path.join(watermarked_dir, base_filename)
            add_watermark(original_path, watermarked_path, watermark_text)

            # 生成缩略图
            thumb_dir = os.path.join(upload_folder, 'thumbnails')
            thumb_path = os.path.join(thumb_dir, base_filename)
            create_thumbnail(watermarked_path, thumb_path, max_size=600)

            # 保存到数据库
            item = Infographic(
                title=sample['title'],
                summary=sample['summary'],
                content=sample['content'].strip(),
                original_image=f"uploads/original/{filename}",
                watermarked_image=f"uploads/watermarked/{base_filename}",
                thumbnail=f"uploads/thumbnails/{base_filename}",
                sort_order=i,
                is_published=True,
                view_count=random.randint(50, 500),
            )
            db.session.add(item)

        db.session.commit()

        print(f"\n✅ 完成！已生成 {len(samples)} 条示例数据。")
        print(f"   访问 http://localhost:5000 查看效果")
        print(f"   后台管理：http://localhost:5000/admin/login")
        print(f"   管理员账号：admin / admin123")


if __name__ == '__main__':
    main()
