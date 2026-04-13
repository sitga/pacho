"""
数据存储模块
负责将爬取的数据保存为CSV文件
"""

import csv
import os
from datetime import datetime
from typing import List, Dict, Optional


class DataStorage:
    """数据存储类"""
    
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
    
    def _generate_filename(self, prefix: str = 'blog_articles') -> str:
        """
        生成输出文件名
        
        Args:
            prefix: 文件名前缀
            
        Returns:
            完整的文件路径
        """
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        filename = f"{prefix}_{timestamp}.csv"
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
            filepath = self._generate_filename()
        else:
            filepath = os.path.join(self.output_dir, filename)
            
        fieldnames = ['title', 'publish_time', 'author', 'summary', 'url']
        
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
