"""Googleスプレッドシート（ウェブに公開したCSV）を読んで index.html を作る。
環境変数 LIST_CSV_URL / INFO_CSV_URL にCSVのURL。ローカルテスト時は LIST_CSV_FILE / INFO_CSV_FILE も可。"""
import csv, io, os, html, urllib.request, datetime, re

def load(url_env, file_env):
    if os.environ.get(file_env):
        return open(os.environ[file_env], encoding='utf-8').read()
    with urllib.request.urlopen(os.environ[url_env], timeout=30) as r:
        return r.read().decode('utf-8')

def num(s):
    try: return int(float(str(s).replace(',', '').replace('円', '').replace('pt', '').strip()))
    except: return 0

a = load('LIST_CSV_URL', 'LIST_CSV_FILE'); b_ = load('INFO_CSV_URL', 'INFO_CSV_FILE')
# どちらのシークレットにどちらのリンクを入れても動くように、見出しで見分ける
if '購入順' not in a.splitlines()[0] and '購入順' in b_.splitlines()[0]:
    a, b_ = b_, a
rows = list(csv.reader(io.StringIO(a)))
has_g = len(rows[0]) > 6 and 'クーポン' in rows[0][6]
skipped = 0
books = []
for r in rows[1:]:
    if len(r) < 6 or not r[1].strip(): continue
    if any(w in r[1] for w in ('成人向け', 'R18', 'R-18')):  # 成人向けの本はサイトに出さない
        skipped += 1; continue
    books.append(dict(no=r[0].strip(), title=r[1].strip(), price=num(r[2]), pt=num(r[3]), rate=r[4].strip(), url=r[5].strip(),
                      base=num(r[6]) if len(r) > 6 and num(r[6]) else num(r[2])))  # G列：クーポン前の価格（なければC列）

info = {}
for r in csv.reader(io.StringIO(b_)):
    if len(r) >= 2 and r[0].strip():
        info.setdefault(r[0].strip(), []).append(r[1].strip())
g = lambda k: info.get(k, [''])[0]
import re
updated = re.sub(r'[（(].*?[）)]', '', g('最終更新日時')).strip()  # カッコ内（出典など）は表示しない

# 購入シミュレーション（もらったptを次の本に使う）
bal = cash = 0
for b in books:
    use = min(bal, b['price']); b['cash'] = b['price'] - use; bal += b['pt'] - use; cash += b['cash']
total = sum(b['price'] for b in books); pts = sum(b['pt'] for b in books)
n = len(books); rate = 15 if n >= 12 else 10 if n >= 8 else 5 if n >= 4 else 0
# まとめ買いの上乗せは、クーポンを使う前の価格で付与される
base_total = sum(b['base'] for b in books)
bonus = base_total * rate // 100; gain = pts + bonus - total
# G列がなく、シートの黒字見込みに金額があればそちらを使う（MUSEがクーポン前で計算した値）
if not has_g and not skipped:
    m = re.search(r'([+＋\-−]?\s*[\d,]+)\s*円分', g('黒字見込み'))
    if m:
        gain = num(m.group(1).replace('＋', '+').replace('−', '-').replace(' ', ''))
e = html.escape
ENTRY = 'https://link.amazon/A07n4EmP5'
ENTRY2 = 'https://link.amazon/A0ap7PkXZ'
built = (datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None) + datetime.timedelta(hours=9)).strftime('%Y/%m/%d %H:%M')

cards = ''
for i, b in enumerate(books, 1):
    cards += f'''<a class="card" href="{e(b['url'])}" target="_blank" rel="noopener sponsored">
<div class="no">{i:02d}</div><div class="bd"><div class="tt">{e(b['title'])}</div>
<div class="mt"><span>{b['price']:,}円</span><span class="ar">→</span><span class="pt">{b['pt']:,}pt</span><span class="rt">{e(b['rate'])}</span></div>
<div class="cs">手出し <b class="{'z' if b['cash']==0 else ''}">{b['cash']:,}円</b></div></div><div class="go">買う</div></a>'''
# シートの注記には出典や作業メモが入るので、サイトには決まった文だけを出す
raw = ' '.join(info.get('注記', []))
fixed = ['価格・ポイントは変わることがあるので、買う直前に本のページで「〇〇pt」を確認してね',
         'エントリーしてから購入してね（まとめ買いキャンペーンは毎週エントリーが必要）']
if 'クーポン' in raw:
    fixed.append('このリストの価格はクーポンが出る前提です。クーポンが出ない人は黒字が少なくなります')
fixed.append('Kindle版を購入してね（Kindle Unlimitedの読み放題は対象外）')
notes = ''.join(f'<li>{e(x)}</li>' for x in fixed)
no_profit = gain <= 0 or '黒字になりません' in g('黒字見込み')
gain_txt = '今はなし' if no_profit else f'約{gain:,}pt'
if no_profit:
    cards = '<div class="stop">😢 今は黒字になるリストがありません<br><small>高還元の本の還元が終わりました。新しい黒字リストが見つかると、このページが自動で更新されます。少し時間をおいて、また見に来てね</small></div>'

page = f'''<!doctype html><html lang="ja"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Kindle黒字本リスト｜れいん</title><meta name="robots" content="noindex">
<link href="https://fonts.googleapis.com/css2?family=Zen+Maru+Gothic:wght@500;700;900&display=swap" rel="stylesheet">
<style>
*{{box-sizing:border-box;margin:0;padding:0}}body{{background:#E9F4FD;color:#1F2F5C;font-family:'Zen Maru Gothic',sans-serif;line-height:1.6}}
.w{{max-width:560px;margin:0 auto;padding:20px 16px 40px}}.pr{{font-size:12px;text-align:center;margin-bottom:12px}}
.tag{{display:inline-block;background:#FFD83D;font-weight:900;border-radius:20px;padding:3px 14px;font-size:14px}}
h1{{font-size:28px;font-weight:900;line-height:1.3;margin:10px 0 6px}}h1 b{{color:#E53935}}.up{{font-size:13px}}
.sum{{display:flex;gap:10px;margin:16px 0}}.sum div{{flex:1;background:#1F2F5C;color:#fff;border-radius:16px;padding:10px;text-align:center;font-weight:700;font-size:13px}}
.sum b{{display:block;background:#fff;color:#E53935;border-radius:10px;margin-top:6px;font-size:20px;font-weight:900;padding:4px;white-space:nowrap}}
.btn{{display:block;background:#E53935;color:#fff;text-align:center;font-weight:900;font-size:18px;border-radius:40px;padding:14px;text-decoration:none;margin:14px 0}}
  .b2{{background:#1F2F5C;margin-top:-4px}}
.btn small{{display:block;font-size:12px;font-weight:700}}
h2{{background:#1F2F5C;color:#fff;font-size:18px;font-weight:900;text-align:center;border-radius:14px;padding:8px;margin:24px 0 12px}}
.steps{{counter-reset:s;list-style:none}}.steps li{{background:#fff;border-radius:14px;padding:10px 12px 10px 48px;margin-bottom:8px;position:relative;font-weight:700;font-size:15px}}
.steps li:before{{counter-increment:s;content:counter(s);position:absolute;left:12px;top:10px;width:26px;height:26px;border-radius:50%;background:#1F2F5C;color:#fff;text-align:center;line-height:26px;font-size:14px}}
.card{{display:flex;align-items:center;gap:10px;background:#fff;border-radius:14px;padding:12px;margin-bottom:8px;text-decoration:none;color:inherit}}
.no{{font-weight:900;font-size:18px;width:28px}}.bd{{flex:1;min-width:0}}.tt{{font-weight:700;font-size:15px}}
.mt{{font-size:14px;font-weight:700}}.ar{{margin:0 4px}}.pt{{color:#E53935}}.rt{{margin-left:6px;background:#E9F4FD;border-radius:8px;padding:0 6px;font-size:12px}}
.cs{{font-size:12px}}.cs b{{color:#E53935}}.cs b.z{{color:#2E7D32}}
.go{{background:#FFD83D;font-weight:900;border-radius:10px;padding:8px 10px;font-size:14px;white-space:nowrap}}
.stop{{background:#fff;border:4px solid #E53935;border-radius:16px;padding:18px;text-align:center;font-weight:900;font-size:18px;color:#E53935}}.stop small{{display:block;color:#1F2F5C;font-size:13px;font-weight:700;margin-top:8px}}
.nt{{background:#fff;border-radius:14px;padding:12px 12px 12px 28px;font-size:13px}}.src{{font-size:11px;margin-top:16px;opacity:.8}}
</style></head><body><div class="w">
<p class="pr">※このページはアフィリエイト広告（Amazonアソシエイト）を利用しています</p>
<span class="tag">{e(g('対象の週'))}</span>
<h1>Kindle本を買うだけで<br><b>ポイント黒字</b>📚</h1>
<p class="up">リスト更新：{e(updated)}｜最終確認：{built}</p>
<div class="sum"><div>最新リスト<b>{n}冊</b></div><div>黒字見込み<b>{gain_txt}</b></div><div>手出し<b>{'-' if no_profit else f'{cash:,}円'}</b></div></div>
<a class="btn" href="{ENTRY}" target="_blank" rel="noopener sponsored">① まとめ買いキャンペーンにエントリー<small>Kindle本 冬の読書応援まとめ買いキャンペーン（毎週必要）</small></a>
<a class="btn b2" href="{ENTRY2}" target="_blank" rel="noopener sponsored">② Kindleポイントクラブにエントリー<small>Kindleポイントクラブ Beta（①と②の両方エントリーしてね）</small></a>
<h2>やり方</h2><ol class="steps"><li>上の①②のボタンからエントリー</li><li>リストの本を上から順に1冊ずつ購入</li><li>購入画面で「ポイントを利用する」にチェック</li><li>もらったポイントで次の本へ。{n}冊買ったら完了🎉</li></ol>
<h2>最新の購入リスト</h2>{cards}
<p style="font-size:12px;margin-top:6px">※「手出し」は、もらったポイントを順番に使った場合の目安です</p>
<h2>購入前に確認してね</h2><ul class="nt">{notes}<li>本のページに「期間限定キャンペーン」の表示があるか確認してね</li></ul>
<p class="src">黒字見込みはリストの価格・ポイントと、まとめ買い{rate}%（クーポンを使う前の価格で計算）から出した目安です。<br>Amazonのアソシエイトとして、れいん（@rain.moneylife）は適格販売により収入を得ています。</p>
</div></body></html>'''
os.makedirs('site', exist_ok=True)
open('site/index.html', 'w', encoding='utf-8').write(page)
print('built', n, 'books, gain', gain, 'cash', cash)
