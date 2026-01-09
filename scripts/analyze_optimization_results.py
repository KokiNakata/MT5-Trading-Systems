#!/usr/bin/env python3
"""
MT5最適化結果分析スクリプト
HTMLレポート、XMLパラメータ、TXTログから情報を抽出
"""

import re
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Dict, Any
import json


def parse_xml_parameters(xml_path: Path) -> Dict[str, Any]:
    """XMLファイルから最適パラメータを抽出"""
    try:
        tree = ET.parse(xml_path)
        root = tree.getroot()

        params = {}
        for param in root.findall('.//Parameter'):
            name = param.get('name')
            value = param.get('value')
            params[name] = value

        return params
    except Exception as e:
        print(f"Error parsing XML: {e}")
        return {}


def parse_optimization_log(log_path: Path) -> Dict[str, Any]:
    """TXTログから最適化結果を抽出"""
    try:
        with open(log_path, 'r', encoding='utf-8') as f:
            content = f.read()

        results = {}

        # 最終残高
        balance_match = re.search(r'Balance[:\s]+(\d+[\d,]*\.?\d*)', content)
        if balance_match:
            results['final_balance'] = float(balance_match.group(1).replace(',', ''))

        # プロフィットファクター
        pf_match = re.search(r'Profit Factor[:\s]+([\d.]+)', content)
        if pf_match:
            results['profit_factor'] = float(pf_match.group(1))

        # 最大ドローダウン
        dd_match = re.search(r'Maximal Drawdown[:\s]+(\d+[\d,]*\.?\d*)', content)
        if dd_match:
            results['max_drawdown'] = float(dd_match.group(1).replace(',', ''))

        # 総トレード数
        trades_match = re.search(r'Total trades[:\s]+(\d+)', content)
        if trades_match:
            results['total_trades'] = int(trades_match.group(1))

        # 勝率
        win_rate_match = re.search(r'Win rate[:\s]+([\d.]+)%', content)
        if win_rate_match:
            results['win_rate'] = float(win_rate_match.group(1))

        return results
    except Exception as e:
        print(f"Error parsing log: {e}")
        return {}


def analyze_html_report(html_path: Path) -> Dict[str, Any]:
    """HTMLレポートから情報を抽出"""
    try:
        with open(html_path, 'r', encoding='utf-8') as f:
            content = f.read()

        results = {}

        # タイトル/期間
        period_match = re.search(r'(\d{4}\.\d{2}\.\d{2})\s*-\s*(\d{4}\.\d{2}\.\d{2})', content)
        if period_match:
            results['start_date'] = period_match.group(1)
            results['end_date'] = period_match.group(2)

        # HTMLテーブルからパフォーマンス指標を抽出
        # (MT5のHTMLフォーマットに応じて調整が必要)

        return results
    except Exception as e:
        print(f"Error parsing HTML: {e}")
        return {}


def generate_report(results_dir: Path, output_file: Path):
    """分析結果のマークダウンレポートを生成"""

    xml_file = results_dir / "best_pass_genetic.xml"
    log_file = results_dir / "optimization_log_genetic.txt"
    html_file = results_dir / "optimization_report_genetic.html"

    report_data = {
        'parameters': {},
        'performance': {},
        'metadata': {}
    }

    # XMLからパラメータ抽出
    if xml_file.exists():
        report_data['parameters'] = parse_xml_parameters(xml_file)
        print(f"✓ Parsed parameters from {xml_file.name}")
    else:
        print(f"✗ {xml_file.name} not found")

    # LOGからパフォーマンス指標抽出
    if log_file.exists():
        report_data['performance'] = parse_optimization_log(log_file)
        print(f"✓ Parsed performance from {log_file.name}")
    else:
        print(f"✗ {log_file.name} not found")

    # HTMLから追加情報抽出
    if html_file.exists():
        report_data['metadata'] = analyze_html_report(html_file)
        print(f"✓ Parsed metadata from {html_file.name}")
    else:
        print(f"✗ {html_file.name} not found")

    # マークダウンレポート生成
    markdown = generate_markdown_report(report_data)

    with open(output_file, 'w', encoding='utf-8') as f:
        f.write(markdown)

    print(f"\n✓ Report generated: {output_file}")

    # JSON出力も生成
    json_file = output_file.with_suffix('.json')
    with open(json_file, 'w', encoding='utf-8') as f:
        json.dump(report_data, f, indent=2, ensure_ascii=False)
    print(f"✓ JSON data saved: {json_file}")


def generate_markdown_report(data: Dict[str, Any]) -> str:
    """マークダウン形式のレポート生成"""

    md = "# EURJPY V1.1 - Phase 2 (Genetic) 分析結果\n\n"
    md += f"*分析日時: {Path(__file__).stat().st_mtime}*\n\n"

    # パフォーマンス指標
    md += "## 📊 パフォーマンス指標\n\n"
    perf = data['performance']
    if perf:
        md += f"- **最終残高**: {perf.get('final_balance', 'N/A'):,.0f}円\n"
        md += f"- **プロフィットファクター**: {perf.get('profit_factor', 'N/A')}\n"
        md += f"- **最大ドローダウン**: {perf.get('max_drawdown', 'N/A'):,.0f}円\n"
        md += f"- **総トレード数**: {perf.get('total_trades', 'N/A')}\n"
        md += f"- **勝率**: {perf.get('win_rate', 'N/A')}%\n"
    else:
        md += "*データ抽出待ち*\n"

    md += "\n"

    # 最適パラメータ
    md += "## 🎯 最適パラメータ\n\n"
    params = data['parameters']
    if params:
        md += "### ボリンジャーバンド設定\n```\n"
        md += f"BB_Period = {params.get('BB_Period', 'N/A')}\n"
        md += f"BB_Deviation = {params.get('BB_Deviation', 'N/A')}\n```\n\n"

        md += "### エントリー条件\n```\n"
        md += f"ATR_Threshold_Percent = {params.get('ATR_Threshold_Percent', 'N/A')}\n```\n\n"

        md += "### 利確・損切り設定\n```\n"
        md += f"TP_ATR_Multiple = {params.get('TP_ATR_Multiple', 'N/A')}\n"
        md += f"Trailing_ATR_Multiple = {params.get('Trailing_ATR_Multiple', 'N/A')}\n```\n\n"
    else:
        md += "*パラメータ抽出待ち*\n\n"

    # テスト期間
    md += "## 📅 テスト期間\n\n"
    meta = data['metadata']
    if meta and 'start_date' in meta:
        md += f"- **開始日**: {meta['start_date']}\n"
        md += f"- **終了日**: {meta['end_date']}\n"
    else:
        md += "- **期間**: 2014.01.01 - 2024.12.31 (想定)\n"

    md += "\n---\n\n"
    md += "*このレポートは自動生成されました*\n"

    return md


if __name__ == "__main__":
    import sys

    if len(sys.argv) < 2:
        print("Usage: python analyze_optimization_results.py <results_directory>")
        print("\nExample:")
        print("  python analyze_optimization_results.py Optimization_Results/v1.1_eurjpy/phase2_genetic/")
        sys.exit(1)

    results_dir = Path(sys.argv[1])

    if not results_dir.exists():
        print(f"Error: Directory not found: {results_dir}")
        sys.exit(1)

    output_file = results_dir / "ANALYSIS_REPORT.md"

    print(f"Analyzing optimization results in: {results_dir}\n")
    generate_report(results_dir, output_file)
