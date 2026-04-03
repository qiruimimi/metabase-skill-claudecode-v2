#!/usr/bin/env python3
"""
KMB Card 数据查询工具

Usage:
    python3 query_card.py <card_id> [--limit 100] [--output json|csv|table]

Examples:
    python3 query_card.py 3267
    python3 query_card.py 3267 --limit 50 --output csv
    python3 query_card.py 3267 --output table
    python3 query_card.py 7796 --summary
    python3 query_card.py 7796 --columns-only
    python3 query_card.py 7796 --save-json /tmp/card_7796.json
"""

import csv
import argparse
import json
import sys

from core.http import post_json
from core.errors import KMBError, format_error


def query_card(card_id: int, limit: int = 10000):
    """查询 Card 数据"""
    return post_json(
        f"/api/card/{card_id}/query",
        {
            "parameters": [],
            "constraints": {"max-results": limit},
        },
    )


def extract_rows_cols(data: dict):
    """提取标准 tabular 返回"""
    rows = data.get('data', {}).get('rows', [])
    cols = data.get('data', {}).get('cols', [])
    return rows, cols


def format_cell(value, max_width: int = 40) -> str:
    """将单元格转换为适合 CLI 的短字符串"""
    text = str(value)
    if len(text) <= max_width:
        return text
    return text[: max_width - 3] + "..."


def print_columns(data: dict):
    """仅输出字段结构，适合大表快速摸清维度"""
    _, cols = extract_rows_cols(data)

    if not cols:
        print("No columns returned")
        return

    print("index | name | display_name | base_type | special_type")
    print("----- | ---- | ------------ | --------- | ------------")
    for idx, col in enumerate(cols):
        print(
            f"{idx} | "
            f"{col.get('name', '')} | "
            f"{col.get('display_name', '')} | "
            f"{col.get('base_type', '')} | "
            f"{col.get('special_type', '') or ''}"
        )


def print_summary(data: dict):
    """输出结果摘要，避免大卡片直接刷屏"""
    rows, cols = extract_rows_cols(data)

    print(f"row_count: {len(rows)}")
    print(f"column_count: {len(cols)}")
    if rows:
        print(f"first_row_width: {len(rows[0])}")

    print("\ncolumns:")
    for idx, col in enumerate(cols):
        display_name = col.get('display_name') or col.get('name', '')
        base_type = col.get('base_type', '')
        print(f"{idx}: {col.get('name', '')} | {display_name} | {base_type}")


def save_json(data: dict, path: str):
    """保存原始 JSON 到文件，便于后续脚本处理"""
    with open(path, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def format_as_table(data: dict, max_rows: int = 100, cell_max_width: int = 40):
    """格式化为表格输出"""
    rows, cols = extract_rows_cols(data)

    if not rows or not cols:
        print("No data returned")
        return

    # 获取列名
    headers = [col.get('name', f"Col_{i}") for i, col in enumerate(cols)]
    display_rows = rows[:max_rows]

    # 计算列宽
    col_widths = [len(h) for h in headers]
    for row in display_rows:
        for i, cell in enumerate(row):
            cell_text = format_cell(cell, cell_max_width)
            col_widths[i] = max(col_widths[i], len(cell_text))

    # 打印表头
    header_line = " | ".join(h.ljust(col_widths[i]) for i, h in enumerate(headers))
    print(header_line)
    print("-" * len(header_line))

    # 打印数据
    for row in display_rows:
        print(
            " | ".join(
                format_cell(cell, cell_max_width).ljust(col_widths[i])
                for i, cell in enumerate(row)
            )
        )

    if len(rows) > max_rows:
        print(f"\n... ({len(rows) - max_rows} more rows not shown)")


def format_as_csv(data: dict):
    """格式化为 CSV 输出"""
    rows, cols = extract_rows_cols(data)

    if not rows or not cols:
        return

    headers = [col.get('name', f"Col_{i}") for i, col in enumerate(cols)]

    writer = csv.writer(sys.stdout)
    writer.writerow(headers)
    writer.writerows(rows)


def main():
    parser = argparse.ArgumentParser(description='KMB Card 数据查询工具')
    parser.add_argument('card_id', type=int, help='Card ID')
    parser.add_argument('--limit', type=int, default=10000, help='返回数据条数限制 (默认: 10000)')
    parser.add_argument('--output', type=str, default='json', choices=['json', 'csv', 'table'],
                        help='输出格式 (默认: json)')
    parser.add_argument('--pretty', action='store_true', help='JSON 美化输出')
    parser.add_argument('--summary', action='store_true', help='仅输出行列摘要和字段列表')
    parser.add_argument('--columns-only', action='store_true', help='仅输出字段结构')
    parser.add_argument('--table-max-rows', type=int, default=100, help='table 输出最大展示行数 (默认: 100)')
    parser.add_argument('--cell-max-width', type=int, default=40, help='table 输出单元格最大宽度 (默认: 40)')
    parser.add_argument('--save-json', type=str, help='将原始 JSON 结果保存到指定文件')

    args = parser.parse_args()

    try:
        # 查询数据
        result = query_card(args.card_id, args.limit)
    except KMBError as e:
        print(f"Error: {format_error(e)}", file=sys.stderr)
        sys.exit(1)

    if args.save_json:
        save_json(result, args.save_json)

    # 格式化输出
    if args.summary:
        print_summary(result)
    elif args.columns_only:
        print_columns(result)
    elif args.output == 'json':
        if args.pretty:
            print(json.dumps(result, indent=2, ensure_ascii=False))
        else:
            print(json.dumps(result, ensure_ascii=False))
    elif args.output == 'csv':
        format_as_csv(result)
    elif args.output == 'table':
        format_as_table(result, max_rows=args.table_max_rows, cell_max_width=args.cell_max_width)


if __name__ == '__main__':
    main()
