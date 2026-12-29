# 福島道路元標巡りの経路更新

通常のサイト生成は従来どおり。訪問日・感想・写真は content/road-markers.json を編集するだけでよい。座標の追加・訂正や道路網の更新時のみ以下を行う。未生成時は各地点の Google マップ往復リンクと時間配分から得た上限だけを示す。直線補間はしない。

## オフライン生成（Linux、Python 3.12）

[Geofabrik 東北](https://download.geofabrik.de/asia/japan/tohoku.html) の OSM PBF を用意する。必要に応じて osmium-tool の complete_ways で周囲に十分余裕を持って切り出す。境界を跨ぐ迂回や規制の関係が欠ける可能性があるため、切り出し時は端部の経路を確認する。日付は実際の取得日に置き換える。

```sh
source .venv/bin/activate
pip install pyvalhalla==3.9.3 osmium==4.4.0 polyline==2.0.5
python scripts/road_routes.py /path/to/tohoku-latest.osm.pbf YYYY-MM-DD
python build.py
node tests/road-tours.cjs
```

Valhalla のタイル作成と全ペアの有向経路計算は一時ディレクトリを使う。配布する生成物は assets/road-routes.json のみ。取得日、出発点・各候補の座標、徒歩・自転車の有向行列を含む。各要素は [メートル数, 緯度経度の点列]、取得不能は null。 [© OpenStreetMap contributors](https://www.openstreetmap.org/copyright) の派生経路データは [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/) で公開する。記事の出典表示とファイルへのリンクを維持する。

## 精度と確認

- 腰浜町の図形中心点と各標の座標から40m以内で道路に接続する。端点差、現地の工事、標識、敷地や河川を挟む場合などは目視確認し、不適切な経路は null とする。道路網の到達不能とデータ不足は区別できないため両方とも経路不足に含める。
- 自動車専用や私有、条件付きなどの道を保守的に除き、方向規制と通行可否は Valhalla の pedestrian / bicycle に委ねる。shortest オプションを使う。タグの不足、時限規制、押し歩きの必要性を含め、実際の通行可否は保証できない。標高・勾配は計算していない。
- 予備時間を含む上限内で、各モードで単独往復できる地点を一度ずつ訪ねる。各回の両端から連結・反転する組み合わせのうち、総距離の短縮が最大のものを反復採用する。距離増は許さず同距離なら回数を減らす。混合では連結のたびに手段も再評価する。最適解の保証はなく、対象数が違う結果の総距離は直接比較できない。
- 経由地はリンクあたり3件まで。Google の再探索結果は元の経路を保証しない。公開前に地図、往復時間、件数、未取得一覧を照合する。
