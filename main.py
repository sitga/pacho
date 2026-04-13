"""
博客爬虫主程序入口
提供命令行交互界面
"""

import argparse
import sys
from typing import Optional

from crawler import BlogCrawler
from storage import DataStorage


def parse_arguments() -> argparse.Namespace:
    """
    解析命令行参数

    Returns:
        解析后的参数对象
    """
    parser = argparse.ArgumentParser(
        description='博客文章爬虫工具 - 爬取博客文章标题、发布时间、作者、摘要、正文等信息',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog='''
使用示例:
  python main.py --url https://example.com/blog
  python main.py --url https://example.com/blog --pages 3
  python main.py --url https://example.com/blog --delay 3 --pages 5
  python main.py -u https://example.com/blog --format json
  python main.py -u https://example.com/blog --format excel --content
  python main.py -u https://example.com/blog --no-dedup
  python main.py -u https://example.com/blog --dedup-history output/old_data.csv
        '''
    )

    parser.add_argument(
        '--url', '-u',
        type=str,
        required=True,
        help='博客列表页URL（必填）'
    )

    parser.add_argument(
        '--pages', '-p',
        type=int,
        default=1,
        help='最大爬取页数（默认: 1）'
    )

    parser.add_argument(
        '--delay', '-d',
        type=float,
        default=2.0,
        help='请求间隔时间/秒（默认: 2.0）'
    )

    parser.add_argument(
        '--timeout', '-t',
        type=int,
        default=30,
        help='请求超时时间/秒（默认: 30）'
    )

    parser.add_argument(
        '--output', '-o',
        type=str,
        default='output',
        help='输出目录（默认: output）'
    )

    parser.add_argument(
        '--filename', '-f',
        type=str,
        default=None,
        help='自定义输出文件名（可选）'
    )

    parser.add_argument(
        '--retries', '-r',
        type=int,
        default=3,
        help='最大重试次数（默认: 3）'
    )

    parser.add_argument(
        '--format', '-fmt',
        type=str,
        default='csv',
        choices=['csv', 'json', 'excel'],
        help='导出格式：csv/json/excel（默认: csv）'
    )

    parser.add_argument(
        '--content', '-c',
        action='store_true',
        help='是否提取文章正文内容'
    )

    parser.add_argument(
        '--no-dedup',
        action='store_true',
        help='禁用去重功能'
    )

    parser.add_argument(
        '--dedup-history',
        type=str,
        default=None,
        help='历史数据文件路径，用于跨批次去重（CSV或JSON文件）'
    )

    return parser.parse_args()


def run_interactive_mode() -> None:
    """
    运行交互模式
    通过用户输入获取参数
    """
    print("=" * 60)
    print("博客文章爬虫工具 - 交互模式")
    print("=" * 60)

    url = input("请输入博客列表页URL: ").strip()
    if not url:
        print("错误: URL不能为空")
        return

    pages_input = input("请输入最大爬取页数 (默认1): ").strip()
    pages = int(pages_input) if pages_input.isdigit() else 1

    delay_input = input("请输入请求间隔时间/秒 (默认2.0): ").strip()
    delay = float(delay_input) if delay_input else 2.0

    output_dir = input("请输入输出目录 (默认output): ").strip()
    output_dir = output_dir if output_dir else 'output'

    filename = input("请输入输出文件名 (可选，留空自动生成): ").strip()
    filename = filename if filename else None

    print("\n--- 导出格式选择 ---")
    print("1. CSV (默认)")
    print("2. JSON")
    print("3. Excel (需要安装openpyxl)")
    format_choice = input("请选择导出格式 (1/2/3，默认1): ").strip()
    format_map = {'1': 'csv', '2': 'json', '3': 'excel'}
    export_format = format_map.get(format_choice, 'csv')

    content_choice = input("是否提取文章正文内容? (y/N，默认N): ").strip().lower()
    fetch_content = content_choice == 'y'

    dedup_choice = input("是否启用去重功能? (Y/n，默认Y): ").strip().lower()
    enable_dedup = dedup_choice != 'n'

    dedup_history = None
    if enable_dedup:
        history_input = input("请输入历史数据文件路径用于跨批次去重 (可选，留空跳过): ").strip()
        dedup_history = history_input if history_input else None

    print("\n" + "=" * 60)
    print("开始爬取...")
    print("=" * 60)

    crawler = BlogCrawler(
        delay=delay,
        enable_dedup=enable_dedup,
        dedup_history=dedup_history
    )
    storage = DataStorage(output_dir=output_dir)

    articles = crawler.crawl_with_pagination(url, max_pages=pages, fetch_content=fetch_content)

    if articles:
        storage.save(articles, format=export_format, filename=filename)
    else:
        print("未获取到任何文章数据")


def run_cli_mode(args: argparse.Namespace) -> None:
    """
    运行命令行模式

    Args:
        args: 解析后的命令行参数
    """
    print("=" * 60)
    print("博客文章爬虫工具")
    print("=" * 60)
    print(f"目标URL: {args.url}")
    print(f"最大页数: {args.pages}")
    print(f"请求间隔: {args.delay}秒")
    print(f"超时时间: {args.timeout}秒")
    print(f"输出目录: {args.output}")
    print(f"导出格式: {args.format}")
    print(f"提取正文: {'是' if args.content else '否'}")
    print(f"去重功能: {'否' if args.no_dedup else '是'}")
    if args.dedup_history:
        print(f"历史去重文件: {args.dedup_history}")
    print("=" * 60)

    crawler = BlogCrawler(
        delay=args.delay,
        timeout=args.timeout,
        max_retries=args.retries,
        enable_dedup=not args.no_dedup,
        dedup_history=args.dedup_history
    )
    storage = DataStorage(output_dir=args.output)

    articles = crawler.crawl_with_pagination(
        args.url,
        max_pages=args.pages,
        fetch_content=args.content
    )

    if articles:
        storage.save(articles, format=args.format, filename=args.filename)
    else:
        print("未获取到任何文章数据")


def main() -> None:
    """主函数入口"""
    if len(sys.argv) == 1:
        run_interactive_mode()
    else:
        args = parse_arguments()
        run_cli_mode(args)


if __name__ == '__main__':
    main()
