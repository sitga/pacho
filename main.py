"""
博客爬虫主程序入口
提供命令行交互界面
"""

import argparse
import sys
from typing import Optional, List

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
  # 基础用法（CSV格式导出）
  python main.py --url https://www.cnblogs.com/sitehome/p/1
  
  # 指定页数和导出格式
  python main.py --url https://www.cnblogs.com/sitehome/p/1 --pages 3 --format json
  
  # 爬取正文内容并导出为Excel
  python main.py --url https://www.cnblogs.com/sitehome/p/1 --content --format excel
  
  # 基于历史文件去重
  python main.py --url https://www.cnblogs.com/sitehome/p/1 --dedup-history output/blog_articles_20240101.csv
  
  # 完整示例
  python main.py --url https://www.cnblogs.com/sitehome/p/1 --pages 5 --delay 2 --format excel --content --dedup-history history.csv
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
        choices=['csv', 'json', 'excel'],
        default='csv',
        help='导出格式：csv/json/excel（默认: csv）'
    )
    
    parser.add_argument(
        '--content', '-c',
        action='store_true',
        help='是否爬取文章正文内容'
    )
    
    parser.add_argument(
        '--no-dedup',
        action='store_true',
        help='禁用去重功能'
    )
    
    parser.add_argument(
        '--dedup-history',
        type=str,
        nargs='+',
        default=[],
        help='历史文件路径（用于跨批次去重，支持CSV和JSON格式，可指定多个文件）'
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
    
    print("\n--- 导出格式设置 ---")
    print("支持的格式: 1-CSV  2-JSON  3-Excel")
    format_input = input("请选择导出格式 (默认1-CSV): ").strip()
    format_map = {'1': 'csv', '2': 'json', '3': 'excel', '': 'csv'}
    export_format = format_map.get(format_input, 'csv')
    
    content_input = input("是否爬取文章正文内容? (y/n，默认n): ").strip().lower()
    fetch_content = content_input == 'y'
    
    print("\n--- 去重设置 ---")
    dedup_input = input("是否启用去重功能? (y/n，默认y): ").strip().lower()
    enable_dedup = dedup_input != 'n'
    
    history_files = []
    if enable_dedup:
        history_input = input("是否加载历史文件进行跨批次去重? (y/n，默认n): ").strip().lower()
        if history_input == 'y':
            history_path = input("请输入历史文件路径 (多个文件用逗号分隔): ").strip()
            if history_path:
                history_files = [p.strip() for p in history_path.split(',') if p.strip()]
    
    print("\n" + "=" * 60)
    print("配置确认:")
    print(f"  目标URL: {url}")
    print(f"  最大页数: {pages}")
    print(f"  请求间隔: {delay}秒")
    print(f"  导出格式: {export_format.upper()}")
    print(f"  爬取正文: {'是' if fetch_content else '否'}")
    print(f"  启用去重: {'是' if enable_dedup else '否'}")
    if history_files:
        print(f"  历史文件: {', '.join(history_files)}")
    print("=" * 60)
    
    confirm = input("确认开始爬取? (y/n): ").strip().lower()
    if confirm != 'y':
        print("已取消操作")
        return
    
    print("\n开始爬取...")
    
    crawler = BlogCrawler(
        delay=delay,
        enable_dedup=enable_dedup,
        fetch_content=fetch_content
    )
    
    if history_files:
        crawler.load_history_urls(history_files)
    
    storage = DataStorage(output_dir=output_dir)
    
    articles = crawler.crawl_with_pagination(url, max_pages=pages)
    
    if articles:
        storage.save(articles, format=export_format, filename=filename)
        
        stats = crawler.get_dedup_stats()
        print(f"\n爬取统计: 总爬取 {stats['total']} 篇，去重后 {stats['unique']} 篇，重复 {stats['duplicates']} 篇")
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
    print(f"导出格式: {args.format.upper()}")
    print(f"爬取正文: {'是' if args.content else '否'}")
    print(f"启用去重: {'否' if args.no_dedup else '是'}")
    if args.dedup_history:
        print(f"历史文件: {', '.join(args.dedup_history)}")
    print("=" * 60)
    
    crawler = BlogCrawler(
        delay=args.delay,
        timeout=args.timeout,
        max_retries=args.retries,
        enable_dedup=not args.no_dedup,
        fetch_content=args.content
    )
    
    if args.dedup_history:
        crawler.load_history_urls(args.dedup_history)
    
    storage = DataStorage(output_dir=args.output)
    
    articles = crawler.crawl_with_pagination(
        args.url,
        max_pages=args.pages
    )
    
    if articles:
        storage.save(articles, format=args.format, filename=args.filename)
        
        stats = crawler.get_dedup_stats()
        print(f"\n爬取统计: 总爬取 {stats['total']} 篇，去重后 {stats['unique']} 篇，重复 {stats['duplicates']} 篇")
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
