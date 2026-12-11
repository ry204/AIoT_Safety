from flask import Flask, jsonify, render_template_string, send_file, abort
from pathlib import Path
from datetime import datetime, date, timedelta
import sqlite3

app = Flask(__name__)
BASE = Path(__file__).resolve().parent
DB = BASE / 'antoan_laodong.db'
IMAGES = BASE / 'images'

HTML = r'''<!doctype html>
<html lang="vi"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>AIoT | Giám sát an toàn lao động</title>
<style>
:root{color-scheme:dark;--bg:#0b1220;--card:#151f31;--line:#28354b;--text:#e9f0fc;--muted:#98a9c2;--blue:#59a8ff;--red:#ff6d7a;--yellow:#ffcd72;--green:#5cdaa7}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--text);font:15px system-ui,-apple-system,'Segoe UI',sans-serif}
.wrap{max-width:1240px;margin:auto;padding:30px 22px}header{display:flex;justify-content:space-between;align-items:center;gap:15px;flex-wrap:wrap;margin-bottom:26px}
h1{margin:0 0 6px;font-size:26px;letter-spacing:-.6px}.sub,.muted{color:var(--muted)}.status{border:1px solid #2a705c;background:#14372e;color:var(--green);padding:9px 14px;border-radius:99px;font-size:13px}
.cards{display:grid;grid-template-columns:repeat(5,minmax(0,1fr));gap:14px}.card,.panel{background:var(--card);border:1px solid var(--line);border-radius:15px;padding:20px}
.card .label{font-size:13px;color:var(--muted)}.card .value{font-size:31px;font-weight:750;margin-top:10px}.card:nth-child(2) .value{color:var(--blue)}.card:nth-child(3) .value{color:var(--yellow)}.card:nth-child(4) .value{color:var(--red)}.card:nth-child(5) .value{color:var(--red)}
.two{display:grid;grid-template-columns:1.2fr 1fr;gap:15px;margin-top:16px}.panel h2{font-size:17px;margin:0 0 19px}.barrow{display:grid;grid-template-columns:85px 1fr 35px;gap:12px;align-items:center;margin:14px 0;font-size:13px}.track{height:13px;background:#263348;border-radius:20px;overflow:hidden}.fill{height:100%;background:linear-gradient(90deg,#347bdf,#6dbaff);border-radius:20px;min-width:0}.barrow:nth-child(3) .fill{background:linear-gradient(90deg,#c47c40,#ffcf78)}.barrow:nth-child(4) .fill{background:linear-gradient(90deg,#b64e67,#ff7e91)}
.daily{display:flex;align-items:end;gap:10px;height:165px;border-bottom:1px solid var(--line);padding-top:10px}.day{flex:1;display:flex;flex-direction:column;align-items:center;justify-content:end;height:100%;gap:7px;min-width:0}.day .column{width:min(40px,75%);background:linear-gradient(#6ab6ff,#377ad5);border-radius:5px 5px 0 0;min-height:2px}.day small{color:var(--muted);font-size:11px;white-space:nowrap}.day .count{font-size:12px}
.history{margin-top:16px}.tablewrap{overflow-x:auto}table{width:100%;border-collapse:collapse;white-space:nowrap;text-align:left}th,td{padding:13px 12px;border-bottom:1px solid var(--line);font-size:13px}th{color:var(--muted);font-weight:550}td{max-width:360px;overflow:hidden;text-overflow:ellipsis}.tag{display:inline-block;background:#48272e;color:#ff929d;border:1px solid #7b3e49;border-radius:99px;padding:4px 9px;font-size:12px}.link{color:#82c2ff;text-decoration:none}.link:hover{text-decoration:underline}.empty{text-align:center;color:var(--muted);padding:28px}.footer{color:var(--muted);font-size:12px;margin-top:18px;text-align:right}
@media(max-width:1000px){.cards{grid-template-columns:repeat(3,1fr)}.two{grid-template-columns:1fr}}@media(max-width:600px){.wrap{padding:18px 12px}.cards{grid-template-columns:repeat(2,1fr)}.card,.panel{padding:14px}.card .value{font-size:26px}h1{font-size:21px}}
</style></head><body><div class="wrap">
<header><div><h1>Giám sát an toàn lao động</h1><div class="sub">AIoT Dashboard · Raspberry Pi · YOLOv8 · SQLite</div></div><div class="status" id="status">● Đang kết nối dữ liệu</div></header>
<section class="cards"><div class="card"><div class="label">Tổng lượt ghi nhận</div><div class="value" id="total">–</div></div><div class="card"><div class="label">Vi phạm hôm nay</div><div class="value" id="today">–</div></div><div class="card"><div class="label">Thiếu mũ</div><div class="value" id="helmet">–</div></div><div class="card"><div class="label">Thiếu áo</div><div class="value" id="vest">–</div></div><div class="card"><div class="label">Vào vùng cấm</div><div class="value" id="zone">–</div></div></section>
<section class="two"><div class="panel"><h2>Vi phạm trong 7 ngày gần nhất</h2><div id="daily" class="daily"></div></div><div class="panel"><h2>Phân loại vi phạm</h2><div id="types"></div><p class="muted" style="font-size:12px;margin-top:24px">Một bản ghi có thể chứa nhiều loại vi phạm.</p></div></section>
<section class="panel history"><h2>Lịch sử vi phạm gần đây</h2><div class="tablewrap"><table><thead><tr><th>ID</th><th>Thời gian</th><th>Loại vi phạm</th><th>Trạng thái</th><th>Ảnh minh chứng</th></tr></thead><tbody id="rows"><tr><td colspan="5" class="empty">Đang tải dữ liệu...</td></tr></tbody></table></div></section>
<div class="footer">Dữ liệu làm mới mỗi 5 giây · <span id="updated">Chưa cập nhật</span></div>
</div><script>
function escapeHTML(x){return String(x??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));}
async function refresh(){try{const r=await fetch('/api/data',{cache:'no-store'});if(!r.ok)throw Error('HTTP '+r.status);const d=await r.json();
for(const k of ['total','today','helmet','vest','zone'])document.getElementById(k).textContent=d.stats[k];
const vals=[['Thiếu mũ',d.stats.helmet],['Thiếu áo',d.stats.vest],['Vùng cấm',d.stats.zone]];const max=Math.max(1,...vals.map(x=>x[1]));
document.getElementById('types').innerHTML=vals.map(([n,v])=>`<div class="barrow"><span>${n}</span><div class="track"><div class="fill" style="width:${v/max*100}%"></div></div><strong>${v}</strong></div>`).join('');
const m=Math.max(1,...d.daily.map(x=>x.count));document.getElementById('daily').innerHTML=d.daily.map(x=>`<div class="day"><span class="count">${x.count}</span><div class="column" style="height:${Math.max(2,x.count/m*115)}px"></div><small>${escapeHTML(x.date.slice(5))}</small></div>`).join('');
document.getElementById('rows').innerHTML=d.rows.length?d.rows.map(x=>`<tr><td>${x.id}</td><td>${escapeHTML(x.thoi_gian)}</td><td>${escapeHTML(x.loai_vi_pham)}</td><td><span class="tag">${escapeHTML(x.trang_thai)}</span></td><td>${x.has_image?`<a class="link" href="/image/${x.id}" target="_blank" rel="noopener">Xem ảnh</a>`:'—'}</td></tr>`).join(''):'<tr><td colspan="5" class="empty">Chưa có bản ghi vi phạm.</td></tr>';
document.getElementById('status').textContent='● Dữ liệu đang cập nhật';document.getElementById('updated').textContent=new Date().toLocaleTimeString('vi-VN');
}catch(e){document.getElementById('status').textContent='● Không đọc được dữ liệu';console.error(e)}}
refresh();setInterval(refresh,5000);
</script></body></html>'''


def connect_db():
    if not DB.is_file():
        raise FileNotFoundError('Chưa tìm thấy antoan_laodong.db')
    conn = sqlite3.connect(str(DB), timeout=5)
    conn.row_factory = sqlite3.Row
    return conn


def image_path(raw):
    if not raw:
        return None
    p = Path(raw)
    if not p.is_absolute():
        p = BASE / p
    p = p.resolve()
    if p.suffix.lower() not in {'.jpg', '.jpeg', '.png'}:
        return None
    if not p.is_relative_to(IMAGES.resolve()):
        return None
    return p if p.is_file() else None


@app.route('/')
def home():
    return render_template_string(HTML)


@app.route('/api/data')
def api_data():
    try:
        with connect_db() as conn:
            all_rows = conn.execute('SELECT id, thoi_gian, loai_vi_pham, trang_thai, anh_minh_chung FROM lich_su_vi_pham ORDER BY id DESC').fetchall()
    except (sqlite3.Error, FileNotFoundError) as exc:
        return jsonify({'error': str(exc)}), 500

    today = date.today().isoformat()
    stats = {'total': len(all_rows), 'today': 0, 'helmet': 0, 'vest': 0, 'zone': 0}
    counts = {}
    for row in all_rows:
        t = row['thoi_gian'] or ''
        day = t[:10]
        counts[day] = counts.get(day, 0) + 1
        if day == today:
            stats['today'] += 1
        labels = (row['loai_vi_pham'] or '').upper()
        if 'THIEU MU' in labels:
            stats['helmet'] += 1
        if 'THIEU AO' in labels:
            stats['vest'] += 1
        if 'VUNG CAM' in labels:
            stats['zone'] += 1

    daily = []
    for offset in range(6, -1, -1):
        day = (date.today() - timedelta(days=offset)).isoformat()
        daily.append({'date': day, 'count': counts.get(day, 0)})
    recent = []
    for row in all_rows[:50]:
        item = dict(row)
        item['has_image'] = image_path(item['anh_minh_chung']) is not None
        item.pop('anh_minh_chung', None)
        recent.append(item)
    return jsonify({'stats': stats, 'daily': daily, 'rows': recent})


@app.route('/image/<int:record_id>')
def image_file(record_id):
    try:
        with connect_db() as conn:
            row = conn.execute('SELECT anh_minh_chung FROM lich_su_vi_pham WHERE id=?', (record_id,)).fetchone()
    except (sqlite3.Error, FileNotFoundError):
        abort(404)
    p = image_path(row['anh_minh_chung']) if row else None
    if p is None:
        abort(404)
    return send_file(p)


if __name__ == '__main__':
    print('Dashboard: http://127.0.0.1:5000')
    app.run(host='0.0.0.0', port=5000, debug=False)
