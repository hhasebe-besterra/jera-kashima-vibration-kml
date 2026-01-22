#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
JERA鹿島火力発電所 振動マップ KML生成スクリプト
Google Earth Pro用のKMLファイルを生成します

使用方法:
    python generate_kml.py                          # デフォルト設定で生成
    python generate_kml.py --rotation 180           # 回転角度を指定
    python generate_kml.py --lat 35.918 --lng 140.699  # 中心座標を指定
    python generate_kml.py --output my_map.kml      # 出力ファイル名を指定
"""

import argparse
import math
from xml.etree.ElementTree import Element, SubElement, tostring
from xml.dom import minidom
from datetime import datetime


# 計測データ
MEASUREMENT_DATA = {
    'backward': [
        {'id': '①', 'label': '①後方', 'dist': 20, 'acc': 1.14, 'db': 121.2, 'vel': 1.03},
        {'id': '②', 'label': '②後方', 'dist': 50, 'acc': 0.85, 'db': 118.6, 'vel': 0.61},
        {'id': '③', 'label': '③後方', 'dist': 100, 'acc': 0.42, 'db': 112.4, 'vel': 0.28},
        {'id': '④', 'label': '④後方', 'dist': 200, 'acc': 0.21, 'db': 106.3, 'vel': 0.16},
        {'id': '⑤', 'label': '⑤後方', 'dist': 300, 'acc': 0.10, 'db': 100.1, 'vel': 0.08},
        {'id': '⑥', 'label': '⑥後方', 'dist': 400, 'acc': 0.07, 'db': 96.4, 'vel': 0.05},
    ],
    'lateral': [
        {'id': '⑦', 'label': '⑦横', 'dist': 50, 'acc': 2.78, 'db': 128.9, 'vel': 2.27},
        {'id': '⑧', 'label': '⑧横', 'dist': 100, 'acc': 1.97, 'db': 125.9, 'vel': 1.23},
        {'id': '⑨', 'label': '⑨横', 'dist': 200, 'acc': 0.46, 'db': 113.3, 'vel': 0.44},
        {'id': '⑩', 'label': '⑩横', 'dist': 300, 'acc': 0.42, 'db': 112.4, 'vel': 0.30},
        {'id': '⑪', 'label': '⑪横', 'dist': 400, 'acc': 0.22, 'db': 106.8, 'vel': 0.16},
    ]
}

# 距離リング
DISTANCE_RINGS = [20, 50, 100, 200, 300, 400]

# 色設定 (KML形式: aabbggrr)
COLORS = {
    'backward': 'ff6045e9',      # 赤系 (#e94560)
    'lateral': 'ffe2904a',       # 青系 (#4a90e2)
    'chimney': 'ff0095ff',       # オレンジ (#ff9500)
    'circle_20': 'ff6045e9',
    'circle_50': 'ff6b6bff',
    'circle_100': 'ff02a5ff',
    'circle_200': 'ffbdd294',
    'circle_300': 'ffe2904a',
    'circle_400': 'ffb6599b',
}


def offset_latlng(lat: float, lng: float, distance_meters: float, bearing_degrees: float) -> tuple:
    """
    指定した緯度経度から、指定距離・方位の位置を計算

    Args:
        lat: 中心緯度
        lng: 中心経度
        distance_meters: 距離（メートル）
        bearing_degrees: 方位角（度、北=0、時計回り）

    Returns:
        (緯度, 経度) のタプル
    """
    R = 6371000  # 地球の半径（メートル）
    bearing = math.radians(bearing_degrees)
    lat1 = math.radians(lat)
    lng1 = math.radians(lng)

    lat2 = math.asin(
        math.sin(lat1) * math.cos(distance_meters / R) +
        math.cos(lat1) * math.sin(distance_meters / R) * math.cos(bearing)
    )
    lng2 = lng1 + math.atan2(
        math.sin(bearing) * math.sin(distance_meters / R) * math.cos(lat1),
        math.cos(distance_meters / R) - math.sin(lat1) * math.sin(lat2)
    )

    return (math.degrees(lat2), math.degrees(lng2))


def create_kml_document(center_lat: float, center_lng: float, rotation: float) -> Element:
    """
    KMLドキュメントを作成

    Args:
        center_lat: 中心緯度（煙突位置）
        center_lng: 中心経度（煙突位置）
        rotation: 回転角度（度）

    Returns:
        KMLルート要素
    """
    # KMLルート要素
    kml = Element('kml', xmlns='http://www.opengis.net/kml/2.2')
    document = SubElement(kml, 'Document')

    # ドキュメント名と説明
    name = SubElement(document, 'name')
    name.text = 'JERA鹿島火力発電所 振動マップ'

    description = SubElement(document, 'description')
    description.text = f'''5・6号機煙突転倒時 振動ピーク値分布
生成日時: {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}
中心座標: {center_lat:.6f}, {center_lng:.6f}
回転角度: {rotation}°'''

    # スタイル定義
    _add_styles(document)

    # 中心点（煙突位置）フォルダ
    center_folder = SubElement(document, 'Folder')
    center_folder_name = SubElement(center_folder, 'name')
    center_folder_name.text = '煙突位置（中心）'
    _add_center_placemark(center_folder, center_lat, center_lng)

    # 後方計測点フォルダ
    backward_folder = SubElement(document, 'Folder')
    backward_folder_name = SubElement(backward_folder, 'name')
    backward_folder_name.text = '後方計測点（振動計測方向）'
    for point in MEASUREMENT_DATA['backward']:
        pos = offset_latlng(center_lat, center_lng, point['dist'], rotation)
        _add_measurement_placemark(backward_folder, point, pos, 'backward')

    # 横方向計測点フォルダ
    lateral_folder = SubElement(document, 'Folder')
    lateral_folder_name = SubElement(lateral_folder, 'name')
    lateral_folder_name.text = '横方向計測点'
    for point in MEASUREMENT_DATA['lateral']:
        pos = offset_latlng(center_lat, center_lng, point['dist'], rotation + 90)
        _add_measurement_placemark(lateral_folder, point, pos, 'lateral')

    # 接続線フォルダ
    lines_folder = SubElement(document, 'Folder')
    lines_folder_name = SubElement(lines_folder, 'name')
    lines_folder_name.text = '接続線'
    _add_connection_lines(lines_folder, center_lat, center_lng, rotation)

    # 煙突転倒イメージフォルダ
    chimney_folder = SubElement(document, 'Folder')
    chimney_folder_name = SubElement(chimney_folder, 'name')
    chimney_folder_name.text = '煙突転倒イメージ'
    _add_chimney_fall(chimney_folder, center_lat, center_lng, rotation)

    # 距離リングフォルダ
    circles_folder = SubElement(document, 'Folder')
    circles_folder_name = SubElement(circles_folder, 'name')
    circles_folder_name.text = '距離リング'
    _add_distance_rings(circles_folder, center_lat, center_lng)

    return kml


def _add_styles(document: Element):
    """スタイル定義を追加"""

    # 中心点スタイル
    style = SubElement(document, 'Style', id='centerStyle')
    icon_style = SubElement(style, 'IconStyle')
    color = SubElement(icon_style, 'color')
    color.text = 'ff6045e9'
    scale = SubElement(icon_style, 'scale')
    scale.text = '1.5'
    icon = SubElement(icon_style, 'Icon')
    href = SubElement(icon, 'href')
    href.text = 'http://maps.google.com/mapfiles/kml/shapes/target.png'

    # 後方点スタイル
    style = SubElement(document, 'Style', id='backwardStyle')
    icon_style = SubElement(style, 'IconStyle')
    color = SubElement(icon_style, 'color')
    color.text = COLORS['backward']
    scale = SubElement(icon_style, 'scale')
    scale.text = '1.2'
    icon = SubElement(icon_style, 'Icon')
    href = SubElement(icon, 'href')
    href.text = 'http://maps.google.com/mapfiles/kml/shapes/placemark_circle.png'
    label_style = SubElement(style, 'LabelStyle')
    label_color = SubElement(label_style, 'color')
    label_color.text = 'ffffffff'
    label_scale = SubElement(label_style, 'scale')
    label_scale.text = '0.8'

    # 横方向点スタイル
    style = SubElement(document, 'Style', id='lateralStyle')
    icon_style = SubElement(style, 'IconStyle')
    color = SubElement(icon_style, 'color')
    color.text = COLORS['lateral']
    scale = SubElement(icon_style, 'scale')
    scale.text = '1.2'
    icon = SubElement(icon_style, 'Icon')
    href = SubElement(icon, 'href')
    href.text = 'http://maps.google.com/mapfiles/kml/shapes/placemark_circle.png'
    label_style = SubElement(style, 'LabelStyle')
    label_color = SubElement(label_style, 'color')
    label_color.text = 'ffffffff'
    label_scale = SubElement(label_style, 'scale')
    label_scale.text = '0.8'

    # 接続線スタイル（後方）
    style = SubElement(document, 'Style', id='backwardLineStyle')
    line_style = SubElement(style, 'LineStyle')
    color = SubElement(line_style, 'color')
    color.text = COLORS['backward']
    width = SubElement(line_style, 'width')
    width.text = '4'

    # 接続線スタイル（横方向）
    style = SubElement(document, 'Style', id='lateralLineStyle')
    line_style = SubElement(style, 'LineStyle')
    color = SubElement(line_style, 'color')
    color.text = COLORS['lateral']
    width = SubElement(line_style, 'width')
    width.text = '4'

    # 煙突スタイル
    style = SubElement(document, 'Style', id='chimneyStyle')
    line_style = SubElement(style, 'LineStyle')
    color = SubElement(line_style, 'color')
    color.text = COLORS['chimney']
    width = SubElement(line_style, 'width')
    width.text = '8'

    # 距離リングスタイル
    for dist in DISTANCE_RINGS:
        style = SubElement(document, 'Style', id=f'circle{dist}Style')
        line_style = SubElement(style, 'LineStyle')
        color = SubElement(line_style, 'color')
        color.text = COLORS.get(f'circle_{dist}', 'ff888888')
        width = SubElement(line_style, 'width')
        width.text = '2'


def _add_center_placemark(parent: Element, lat: float, lng: float):
    """中心点（煙突位置）を追加"""
    placemark = SubElement(parent, 'Placemark')
    name = SubElement(placemark, 'name')
    name.text = '煙突位置（中心）'
    description = SubElement(placemark, 'description')
    description.text = f'''<![CDATA[
<h3>🏭 JERA鹿島火力発電所 5・6号機煙突</h3>
<p>緯度: {lat:.6f}<br>経度: {lng:.6f}</p>
<p>煙突高さ: 230m</p>
]]>'''
    style_url = SubElement(placemark, 'styleUrl')
    style_url.text = '#centerStyle'
    point = SubElement(placemark, 'Point')
    coordinates = SubElement(point, 'coordinates')
    coordinates.text = f'{lng},{lat},0'


def _add_measurement_placemark(parent: Element, point_data: dict, pos: tuple, point_type: str):
    """計測点を追加"""
    placemark = SubElement(parent, 'Placemark')
    name = SubElement(placemark, 'name')
    name.text = point_data['label']

    type_label = '後方' if point_type == 'backward' else '横方向'
    color = '#e94560' if point_type == 'backward' else '#4a90e2'

    description = SubElement(placemark, 'description')
    description.text = f'''<![CDATA[
<h3>{point_data['label']} ({type_label} {point_data['dist']}m)</h3>
<table border="1" cellpadding="5" style="border-collapse: collapse;">
<tr><td><b>加速度</b></td><td style="color:{color}; font-weight:bold;">{point_data['acc']} m/s²</td></tr>
<tr><td><b>dB</b></td><td>{point_data['db']} dB</td></tr>
<tr><td><b>速度</b></td><td>{point_data['vel']} cm/s</td></tr>
<tr><td><b>距離</b></td><td>{point_data['dist']} m</td></tr>
</table>
]]>'''

    style_url = SubElement(placemark, 'styleUrl')
    style_url.text = f'#{point_type}Style'

    point = SubElement(placemark, 'Point')
    coordinates = SubElement(point, 'coordinates')
    coordinates.text = f'{pos[1]},{pos[0]},0'


def _add_connection_lines(parent: Element, center_lat: float, center_lng: float, rotation: float):
    """接続線を追加"""
    # 後方接続線
    placemark = SubElement(parent, 'Placemark')
    name = SubElement(placemark, 'name')
    name.text = '後方接続線'
    style_url = SubElement(placemark, 'styleUrl')
    style_url.text = '#backwardLineStyle'

    line_string = SubElement(placemark, 'LineString')
    tessellate = SubElement(line_string, 'tessellate')
    tessellate.text = '1'

    coords = [f'{center_lng},{center_lat},0']
    for point in MEASUREMENT_DATA['backward']:
        pos = offset_latlng(center_lat, center_lng, point['dist'], rotation)
        coords.append(f'{pos[1]},{pos[0]},0')

    coordinates = SubElement(line_string, 'coordinates')
    coordinates.text = ' '.join(coords)

    # 横方向接続線
    placemark = SubElement(parent, 'Placemark')
    name = SubElement(placemark, 'name')
    name.text = '横方向接続線'
    style_url = SubElement(placemark, 'styleUrl')
    style_url.text = '#lateralLineStyle'

    line_string = SubElement(placemark, 'LineString')
    tessellate = SubElement(line_string, 'tessellate')
    tessellate.text = '1'

    coords = [f'{center_lng},{center_lat},0']
    for point in MEASUREMENT_DATA['lateral']:
        pos = offset_latlng(center_lat, center_lng, point['dist'], rotation + 90)
        coords.append(f'{pos[1]},{pos[0]},0')

    coordinates = SubElement(line_string, 'coordinates')
    coordinates.text = ' '.join(coords)


def _add_chimney_fall(parent: Element, center_lat: float, center_lng: float, rotation: float):
    """煙突転倒イメージを追加"""
    fall_direction = rotation + 180
    chimney_length = 230

    tip_pos = offset_latlng(center_lat, center_lng, chimney_length, fall_direction)

    # 煙突本体
    placemark = SubElement(parent, 'Placemark')
    name = SubElement(placemark, 'name')
    name.text = '煙突転倒方向 (230m)'
    description = SubElement(placemark, 'description')
    description.text = f'''<![CDATA[
<h3>🏭 煙突転倒方向</h3>
<p>煙突高さ: 230m<br>転倒方向: {fall_direction:.1f}°</p>
]]>'''
    style_url = SubElement(placemark, 'styleUrl')
    style_url.text = '#chimneyStyle'

    line_string = SubElement(placemark, 'LineString')
    tessellate = SubElement(line_string, 'tessellate')
    tessellate.text = '1'
    coordinates = SubElement(line_string, 'coordinates')
    coordinates.text = f'{center_lng},{center_lat},0 {tip_pos[1]},{tip_pos[0]},0'


def _add_distance_rings(parent: Element, center_lat: float, center_lng: float):
    """距離リングを追加"""
    for dist in DISTANCE_RINGS:
        placemark = SubElement(parent, 'Placemark')
        name = SubElement(placemark, 'name')
        name.text = f'{dist}m'
        style_url = SubElement(placemark, 'styleUrl')
        style_url.text = f'#circle{dist}Style'

        line_string = SubElement(placemark, 'LineString')
        tessellate = SubElement(line_string, 'tessellate')
        tessellate.text = '1'

        # 円を描画（3度刻み）
        coords = []
        for angle in range(0, 361, 3):
            pos = offset_latlng(center_lat, center_lng, dist, angle)
            coords.append(f'{pos[1]},{pos[0]},0')

        coordinates = SubElement(line_string, 'coordinates')
        coordinates.text = ' '.join(coords)


def prettify_xml(elem: Element) -> str:
    """XMLを整形"""
    rough_string = tostring(elem, encoding='unicode')
    reparsed = minidom.parseString(rough_string)
    return reparsed.toprettyxml(indent='  ', encoding=None)


def main():
    parser = argparse.ArgumentParser(
        description='JERA鹿島火力発電所 振動マップ KML生成ツール',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog='''
使用例:
  python generate_kml.py                           # デフォルト設定で生成
  python generate_kml.py --rotation 180            # 回転角度を180度に変更
  python generate_kml.py --lat 35.918 --lng 140.699 --rotation 153
  python generate_kml.py --output custom_map.kml   # 出力ファイル名を指定
'''
    )

    parser.add_argument('--lat', type=float, default=35.917924,
                        help='中心緯度（煙突位置）デフォルト: 35.917924')
    parser.add_argument('--lng', type=float, default=140.698911,
                        help='中心経度（煙突位置）デフォルト: 140.698911')
    parser.add_argument('--rotation', type=float, default=153,
                        help='回転角度（度）デフォルト: 153')
    parser.add_argument('--output', '-o', type=str, default='kashima_vibration_map.kml',
                        help='出力ファイル名 デフォルト: kashima_vibration_map.kml')

    args = parser.parse_args()

    print(f'JERA鹿島火力発電所 振動マップ KML生成')
    print(f'=' * 50)
    print(f'中心座標: {args.lat:.6f}, {args.lng:.6f}')
    print(f'回転角度: {args.rotation}°')
    print(f'出力ファイル: {args.output}')
    print()

    # KML生成
    kml = create_kml_document(args.lat, args.lng, args.rotation)
    kml_string = prettify_xml(kml)

    # XML宣言を修正（encoding追加）
    kml_string = kml_string.replace(
        '<?xml version="1.0" ?>',
        '<?xml version="1.0" encoding="UTF-8"?>'
    )

    # ファイル出力
    with open(args.output, 'w', encoding='utf-8') as f:
        f.write(kml_string)

    print(f'[完了] KMLファイルを生成しました: {args.output}')
    print()
    print('Google Earth Proでの使用方法:')
    print('  1. Google Earth Proを起動')
    print('  2. ファイル > 開く でKMLファイルを選択')
    print('  3. 左パネルのフォルダから表示/非表示を切り替え可能')


if __name__ == '__main__':
    main()
