"""
数据存储模块
负责将爬取的数据保存为CSV、JSON、Excel文件
"""

import csv
import json
import os
from datetime import datetime
from typing import List, Dict, Optional


class DataStorage:
    """数据存储类"""
    
    DEFAULT_FIELDS: List[str] = ['title', 'publish_time', 'author', 'summary', 'content', 'url']
    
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
    
    def _generate_filename(self, prefix: str = 'blog_articles', extension: str = 'csv') -> str:
        """
        生成输出文件名
        
        Args:
            prefix: 文件名前缀
            extension: 文件扩展名
            
        Returns:
            完整的文件路径
        """
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        filename = f"{prefix}_{timestamp}.{extension}"
        return os.path.join(self.output_dir, filename)
    
    def _get_fields(self, articles: List[Dict[str, str]]) -> List[str]:
        """
        获取实际存在的字段
        
        Args:
            articles: 文章列表
            
        Returns:
            字段列表
        """
        if not articles:
            return self.DEFAULT_FIELDS[:5]
        
        first_article = articles[0]
        fields = []
        for field in self.DEFAULT_FIELDS:
            if field in first_article:
                fields.append(field)
        
        if not fields:
            fields = ['title', 'publish_time', 'author', 'summary', 'url']
        
        return fields
    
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
            filepath = self._generate_filename(extension='csv')
        else:
            if not filename.endswith('.csv'):
                filename += '.csv'
            filepath = os.path.join(self.output_dir, filename)
            
        fieldnames = self._get_fields(articles)
        
        try:
            with open(filepath, 'w', newline='', encoding='utf-8-sig') as f:
                writer = csv.DictWriter(f, fieldnames=fieldnames)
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
            filepath = self._generate_filename(extension='json')
        else:
            if not filename.endswith('.json'):
                filename += '.json'
            filepath = os.path.join(self.output_dir, filename)
        
        try:
            with open(filepath, 'w', encoding='utf-8') as f:
                json.dump(articles, f, ensure_ascii=False, indent=4)
                
            print(f"数据已保存到: {filepath}")
            print(f"共保存 {len(articles)} 篇文章")
            return filepath
            
        except IOError as e:
            print(f"保存文件时出错: {e}")
        except TypeError as e:
            print(f"JSON序列化失败: {e}")
        except Exception as e:
            print(f"未知错误: {e}")
            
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
            from openpyxl.styles import Font, Alignment, PatternFill
            from openpyxl.utils import get_column_letter
        except ImportError:
            print("错误: 请先安装 openpyxl 库")
            print("安装命令: pip install openpyxl")
            return ""
            
        if filename is None:
            filepath = self._generate_filename(extension='xlsx')
        else:
            if not filename.endswith('.xlsx'):
                filename += '.xlsx'
            filepath = os.path.join(self.output_dir, filename)
        
        fieldnames = self._get_fields(articles)
        
        try:
            wb = Workbook()
            ws = wb.active
            ws.title = sheet_name[:31]
            
            header_font = Font(name='微软雅黑', bold=True, size=11)
            header_fill = PatternFill(start_color='CCE5FF', end_color='CCE5FF', fill_type='solid')
            header_alignment = Alignment(horizontal='center', vertical='center')
            
            for col_idx, field in enumerate(fieldnames, 1):
                cell = ws.cell(row=1, column=col_idx, value=self._get_field_display_name(field))
                cell.font = header_font
                cell.fill = header_fill
                cell.alignment = header_alignment
            
            for row_idx, article in enumerate(articles, 2):
                for col_idx, field in enumerate(fieldnames, 1):
                    value = article.get(field, '')
                    if field == 'content' and value:
                        value = value[:32767]
                    ws.cell(row=row_idx, column=col_idx, value=value)
            
            for col_idx in range(1, len(fieldnames) + 1):
                max_length = 0
                column = get_column_letter(col_idx)
                for row in ws.iter_rows(min_col=col_idx, max_col=col_idx):
                    for cell in row:
                        try:
                            if len(str(cell.value)) > max_length:
                                max_length = len(str(cell.value))
                        except:
                            pass
                adjusted_width = min(max_length + 2, 50)
                ws.column_dimensions[column].width = adjusted_width
            
            wb.save(filepath)
            
            print(f"数据已保存到: {filepath}")
            print(f"共保存 {len(articles)} 篇文章")
            return filepath
            
        except IOError as e:
            print(f"保存文件时出错: {e}")
        except Exception as e:
            print(f"未知错误: {e}")
            
        return ""
    
    def _get_field_display_name(self, field: str) -> str:
        """
        获取字段的中文显示名称
        
        Args:
            field: 字段名
            
        Returns:
            中文显示名称
        """
        field_names = {
            'title': '标题',
            'publish_time': '发布时间',
            'author': '作者',
            'summary': '摘要',
            'content': '正文内容',
            'url': '文章URL'
        }
        return field_names.get(field, field)
    
    def save(
        self,
        articles: List[Dict[str, str]],
        format: str = 'csv',
        filename: Optional[str] = None,
        **kwargs
    ) -> str:
        """
        根据指定格式保存数据
        
        Args:
            articles: 文章信息列表
            format: 导出格式（csv/json/excel）
            filename: 自定义文件名（可选）
            **kwargs: 其他参数（如excel的sheet_name）
            
        Returns:
            保存的文件路径
        """
        format = format.lower()
        
        if format == 'csv':
            return self.save_to_csv(articles, filename)
        elif format == 'json':
            return self.save_to_json(articles, filename)
        elif format == 'excel':
            return self.save_to_excel(articles, filename, **kwargs)
        else:
            print(f"不支持的导出格式: {format}")
            print("支持的格式: csv, json, excel")
            return ""
    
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
                data = json.load(f)
                if isinstance(data, list):
                    articles = data
                    
            print(f"成功读取 {len(articles)} 条记录")
            return articles
            
        except FileNotFoundError:
            print(f"文件不存在: {filepath}")
        except json.JSONDecodeError as e:
            print(f"JSON解析错误: {e}")
        except IOError as e:
            print(f"读取文件时出错: {e}")
            
        return articles
