"""
数据存储模块
支持将爬取的数据保存为CSV/JSON/Excel格式
"""

import csv
import json
import os
from datetime import datetime
from typing import List, Dict, Optional


class DataStorage:
    """数据存储类"""
    
    DEFAULT_FIELDS = ['title', 'publish_time', 'author', 'summary', 'content', 'url']
    
    def __init__(self, output_dir: str = 'output'):
        """
        初始化存储类
        
        Args:
            output_dir: 输出目录路径
        """
        self.output_dir = output_dir
        self._ensure_output_dir()
        
    def _ensure_output_dir(self) -> None:
        """确保输出目录存在"""
        if not os.path.exists(self.output_dir):
            os.makedirs(self.output_dir)
            print(f"创建输出目录: {self.output_dir}")
    
    def _generate_filename(self, prefix: str = 'blog_articles', ext: str = 'csv') -> str:
        """
        生成输出文件名
        
        Args:
            prefix: 文件名前缀
            ext: 文件扩展名
            
        Returns:
            完整的文件路径
        """
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        filename = f"{prefix}_{timestamp}.{ext}"
        return os.path.join(self.output_dir, filename)
    
    def save_to_csv(
        self,
        articles: List[Dict[str, str]],
        filename: Optional[str] = None
    ) -> str:
        """
        将文章列表保存为CSV文件
        
        Args:
            articles: 文章信息列表
            filename: 自定义文件名（可选）
            
        Returns:
            保存的文件路径
        """
        if not articles:
            print("警告: 没有数据可保存")
            return ""
            
        if filename is None:
            filepath = self._generate_filename(ext='csv')
        else:
            filepath = os.path.join(self.output_dir, filename)
            
        try:
            with open(filepath, 'w', newline='', encoding='utf-8-sig') as f:
                writer = csv.DictWriter(f, fieldnames=self.DEFAULT_FIELDS, extrasaction='ignore')
                writer.writeheader()
                writer.writerows(articles)
                
            print(f"数据已保存到: {filepath}")
            print(f"共保存 {len(articles)} 篇文章")
            return filepath
            
        except IOError as e:
            print(f"保存文件时出错: {e}")
            return ""
    
    def save_to_json(
        self,
        articles: List[Dict[str, str]],
        filename: Optional[str] = None
    ) -> str:
        """
        将文章列表保存为JSON文件
        
        Args:
            articles: 文章信息列表
            filename: 自定义文件名（可选）
            
        Returns:
            保存的文件路径
        """
        if not articles:
            print("警告: 没有数据可保存")
            return ""
            
        if filename is None:
            filepath = self._generate_filename(ext='json')
        else:
            filepath = os.path.join(self.output_dir, filename)
            
        try:
            with open(filepath, 'w', encoding='utf-8') as f:
                json.dump(articles, f, ensure_ascii=False, indent=4)
                
            print(f"数据已保存到: {filepath}")
            print(f"共保存 {len(articles)} 篇文章")
            return filepath
            
        except IOError as e:
            print(f"保存文件时出错: {e}")
            return ""
        except TypeError as e:
            print(f"JSON序列化失败: {e}")
            return ""
    
    def save_to_excel(
        self,
        articles: List[Dict[str, str]],
        filename: Optional[str] = None,
        sheet_name: str = '博客文章'
    ) -> str:
        """
        将文章列表保存为Excel文件
        
        Args:
            articles: 文章信息列表
            filename: 自定义文件名（可选）
            sheet_name: 工作表名称
            
        Returns:
            保存的文件路径
        """
        if not articles:
            print("警告: 没有数据可保存")
            return ""
            
        try:
            from openpyxl import Workbook
            from openpyxl.styles import Font, PatternFill, Alignment
        except ImportError:
            print("错误: 未安装openpyxl库，请执行: pip install openpyxl")
            print("已自动降级为CSV格式保存")
            return self.save_to_csv(articles, filename)
            
        if filename is None:
            filepath = self._generate_filename(ext='xlsx')
        else:
            filepath = os.path.join(self.output_dir, filename)
            
        try:
            wb = Workbook()
            ws = wb.active
            ws.title = sheet_name
            
            header_font = Font(bold=True, color="FFFFFF")
            header_fill = PatternFill(start_color="4472C4", end_color="4472C4", fill_type="solid")
            header_alignment = Alignment(horizontal="center", vertical="center")
            
            for col, field in enumerate(self.DEFAULT_FIELDS, 1):
                cell = ws.cell(row=1, column=col, value=field)
                cell.font = header_font
                cell.fill = header_fill
                cell.alignment = header_alignment
                ws.column_dimensions[chr(64 + col)].width = 20
            
            ws.column_dimensions['A'].width = 40
            ws.column_dimensions['D'].width = 50
            ws.column_dimensions['E'].width = 80
            ws.column_dimensions['F'].width = 60
            
            for row_idx, article in enumerate(articles, 2):
                for col_idx, field in enumerate(self.DEFAULT_FIELDS, 1):
                    value = article.get(field, '')
                    cell = ws.cell(row=row_idx, column=col_idx, value=value)
                    cell.alignment = Alignment(wrap_text=True, vertical="top")
            
            wb.save(filepath)
            print(f"数据已保存到: {filepath}")
            print(f"共保存 {len(articles)} 篇文章")
            return filepath
            
        except Exception as e:
            print(f"保存Excel文件时出错: {e}")
            print("已自动降级为CSV格式保存")
            return self.save_to_csv(articles, filename)
    
    def save_to_csv_with_custom_fields(
        self,
        articles: List[Dict[str, str]],
        fieldnames: List[str],
        filename: Optional[str] = None
    ) -> str:
        """
        使用自定义字段保存CSV文件
        
        Args:
            articles: 文章信息列表
            fieldnames: 自定义字段列表
            filename: 自定义文件名（可选）
            
        Returns:
            保存的文件路径
        """
        if not articles:
            print("警告: 没有数据可保存")
            return ""
            
        if filename is None:
            filepath = self._generate_filename()
        else:
            filepath = os.path.join(self.output_dir, filename)
            
        try:
            with open(filepath, 'w', newline='', encoding='utf-8-sig') as f:
                writer = csv.DictWriter(f, fieldnames=fieldnames, extrasaction='ignore')
                writer.writeheader()
                writer.writerows(articles)
                
            print(f"数据已保存到: {filepath}")
            print(f"共保存 {len(articles)} 篇文章")
            return filepath
            
        except IOError as e:
            print(f"保存文件时出错: {e}")
            return ""
    
    def save(
        self,
        articles: List[Dict[str, str]],
        format: str = 'csv',
        filename: Optional[str] = None
    ) -> str:
        """
        统一保存入口，根据指定格式保存数据
        
        Args:
            articles: 文章信息列表
            format: 保存格式，支持 csv/json/excel
            filename: 自定义文件名（可选）
            
        Returns:
            保存的文件路径
        """
        format = format.lower()
        if format == 'json':
            return self.save_to_json(articles, filename)
        elif format == 'excel':
            return self.save_to_excel(articles, filename)
        else:
            return self.save_to_csv(articles, filename)
    
    @staticmethod
    def read_from_csv(filepath: str) -> List[Dict[str, str]]:
        """
        从CSV文件读取文章数据
        
        Args:
            filepath: CSV文件路径
            
        Returns:
            文章信息列表
        """
        articles = []
        
        try:
            with open(filepath, 'r', encoding='utf-8-sig') as f:
                reader = csv.DictReader(f)
                articles = list(reader)
                
            print(f"成功读取 {len(articles)} 条记录")
            return articles
            
        except FileNotFoundError:
            print(f"文件不存在: {filepath}")
        except IOError as e:
            print(f"读取文件时出错: {e}")
            
        return articles
    
    @staticmethod
    def read_from_json(filepath: str) -> List[Dict[str, str]]:
        """
        从JSON文件读取文章数据
        
        Args:
            filepath: JSON文件路径
            
        Returns:
            文章信息列表
        """
        articles = []
        
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                articles = json.load(f)
                
            print(f"成功读取 {len(articles)} 条记录")
            return articles
            
        except FileNotFoundError:
            print(f"文件不存在: {filepath}")
        except IOError as e:
            print(f"读取文件时出错: {e}")
        except json.JSONDecodeError as e:
            print(f"JSON解析错误: {e}")
            
        return articles
