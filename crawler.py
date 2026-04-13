"""
博客爬虫核心模块
负责页面请求、数据解析和分页爬取
"""

import time
import logging
from typing import Optional, List, Dict
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup


logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class BlogCrawler:
    """博客文章爬虫类"""
    
    DEFAULT_HEADERS: Dict[str, str] = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
        'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
        'Accept-Language': 'zh-CN,zh;q=0.9,en;q=0.8',
        'Accept-Encoding': 'gzip, deflate',
        'Connection': 'keep-alive',
    }
    
    def __init__(
        self,
        delay: float = 2.0,
        timeout: int = 30,
        max_retries: int = 3,
        enable_dedup: bool = True,
        enable_content: bool = True
    ):
        """
        初始化爬虫
        
        Args:
            delay: 请求间隔时间（秒），用于防止被封
            timeout: 请求超时时间（秒）
            max_retries: 最大重试次数
            enable_dedup: 是否开启去重功能
            enable_content: 是否爬取完整正文内容
        """
        self.delay = delay
        self.timeout = timeout
        self.max_retries = max_retries
        self.enable_dedup = enable_dedup
        self.enable_content = enable_content
        self.session = requests.Session()
        self.session.headers.update(self.DEFAULT_HEADERS)
        self.crawled_urls = set()
        self.total_crawled = 0
        self.duplicate_count = 0
        
    def _make_request(self, url: str) -> Optional[BeautifulSoup]:
        """
        发起HTTP请求并返回解析后的BeautifulSoup对象
        
        Args:
            url: 目标URL
            
        Returns:
            BeautifulSoup对象，失败返回None
        """
        for attempt in range(self.max_retries):
            try:
                logger.info(f"正在请求: {url} (尝试 {attempt + 1}/{self.max_retries})")
                
                response = self.session.get(url, timeout=self.timeout)
                response.raise_for_status()
                response.encoding = response.apparent_encoding
                
                soup = BeautifulSoup(response.text, 'html.parser')
                logger.info(f"成功获取页面: {url}")
                return soup
                
            except requests.exceptions.Timeout:
                logger.warning(f"请求超时: {url}")
            except requests.exceptions.ConnectionError as e:
                logger.warning(f"连接错误: {e}")
            except requests.exceptions.HTTPError as e:
                logger.error(f"HTTP错误: {e}")
                break
            except Exception as e:
                logger.error(f"未知错误: {e}")
                
            if attempt < self.max_retries - 1:
                wait_time = (attempt + 1) * 2
                logger.info(f"等待 {wait_time} 秒后重试...")
                time.sleep(wait_time)
                
        return None
    
    def _extract_articles_from_list(self, soup: BeautifulSoup, base_url: str) -> List[Dict[str, str]]:
        """
        从列表页直接提取文章信息（适用于博客园等网站）
        
        Args:
            soup: BeautifulSoup对象
            base_url: 基础URL
            
        Returns:
            文章信息字典列表
        """
        articles = []
        
        post_items = soup.select('.post-item')
        if post_items:
            for item in post_items:
                article = self._parse_cnblogs_item(item, base_url)
                if article:
                    articles.append(article)
            if articles:
                return articles
        
        title_links = soup.select('a.titlelnk')
        if title_links:
            for link in title_links:
                article = self._parse_cnblogs_legacy(soup, link, base_url)
                if article and article not in articles:
                    articles.append(article)
            if articles:
                return articles
        
        return articles

    def _extract_article_links(self, soup: BeautifulSoup, base_url: str) -> List[str]:
        """
        从列表页提取文章详情页链接（作为备用方法）
        
        Args:
            soup: BeautifulSoup对象
            base_url: 基础URL，用于处理相对路径
            
        Returns:
            文章详情页链接列表
        """
        links = []
        
        article_selectors = [
            'a.article-title',
            'a.post-title',
            'h2 a',
            'h3 a',
            '.article-link a',
            '.post-link a',
            'a[href*="/post/"]',
            'a[href*="/article/"]',
            'a[href*="/blog/"]',
        ]
        
        for selector in article_selectors:
            elements = soup.select(selector)
            if elements:
                for elem in elements:
                    href = elem.get('href')
                    if href:
                        full_url = urljoin(base_url, href)
                        if full_url not in links:
                            links.append(full_url)
                if links:
                    break
                    
        return links
    
    def _parse_cnblogs_item(self, item, base_url: str) -> Optional[Dict[str, str]]:
        """
        解析博客园新版文章项
        
        Args:
            item: 文章项元素
            base_url: 基础URL
            
        Returns:
            文章信息字典
        """
        try:
            title_elem = item.select_one('.post-item-title a')
            if not title_elem:
                title_elem = item.select_one('a')
            
            if not title_elem:
                return None
            
            title = title_elem.get_text(strip=True)
            url = urljoin(base_url, title_elem.get('href', ''))
            
            author_elem = item.select_one('.post-item-author')
            if not author_elem:
                author_elem = item.select_one('.post-author')
            author = author_elem.get_text(strip=True) if author_elem else ''
            
            time_elem = item.select_one('.post-item-foot .post-meta-item span')
            if not time_elem:
                time_elem = item.select_one('.post-item-time')
            publish_time = time_elem.get_text(strip=True) if time_elem else ''
            
            summary_elem = item.select_one('.post-item-summary')
            if summary_elem:
                summary_text = summary_elem.get_text(strip=True)
                summary = summary_text[:500] if summary_text else ''
            else:
                summary = ''
            
            article = {
                'title': title or '未获取到标题',
                'publish_time': publish_time or '未获取到发布时间',
                'author': author or '未获取到作者',
                'summary': summary or '未获取到摘要',
                'content': '',
                'url': url
            }
            
            if self.enable_content:
                time.sleep(self.delay)
                detail_soup = self._make_request(url)
                if detail_soup:
                    content = self._extract_content(detail_soup, url)
                    article['content'] = content if content else '未获取到正文'
            
            return article
        except Exception as e:
            logger.warning(f"解析文章项失败: {e}")
            return None
    
    def _parse_cnblogs_legacy(self, soup, link, base_url: str) -> Optional[Dict[str, str]]:
        """
        解析博客园旧版页面结构
        
        Args:
            soup: BeautifulSoup对象
            link: 标题链接元素
            base_url: 基础URL
            
        Returns:
            文章信息字典
        """
        try:
            title = link.get_text(strip=True)
            url = urljoin(base_url, link.get('href', ''))
            
            parent = link.find_parent('div', class_='post_item')
            if not parent:
                parent = link.find_parent('div', class_='entrylistItem')
            
            author = ''
            publish_time = ''
            summary = ''
            
            if parent:
                author_elem = parent.select_one('.lightblue')
                if author_elem:
                    author = author_elem.get_text(strip=True)
                
                time_elem = parent.select_one('.post_item_foot')
                if time_elem:
                    time_text = time_elem.get_text()
                    import re
                    time_match = re.search(r'\d{4}-\d{2}-\d{2}\s+\d{2}:\d{2}', time_text)
                    if time_match:
                        publish_time = time_match.group()
                
                summary_elem = parent.select_one('.post_item_summary')
                if summary_elem:
                    summary = summary_elem.get_text(strip=True)[:500]
            
            article = {
                'title': title or '未获取到标题',
                'publish_time': publish_time or '未获取到发布时间',
                'author': author or '未获取到作者',
                'summary': summary or '未获取到摘要',
                'content': '',
                'url': url
            }
            
            if self.enable_content:
                time.sleep(self.delay)
                detail_soup = self._make_request(url)
                if detail_soup:
                    content = self._extract_content(detail_soup, url)
                    article['content'] = content if content else '未获取到正文'
            
            return article
        except Exception as e:
            logger.warning(f"解析旧版文章失败: {e}")
            return None
    
    def _dedup_articles(self, articles: List[Dict[str, str]]) -> List[Dict[str, str]]:
        """
        基于URL对文章列表去重
        
        Args:
            articles: 原始文章列表
            
        Returns:
            去重后的文章列表
        """
        if not self.enable_dedup:
            return articles
            
        unique_articles = []
        for article in articles:
            url = article.get('url', '')
            self.total_crawled += 1
            if url and url not in self.crawled_urls:
                self.crawled_urls.add(url)
                unique_articles.append(article)
            else:
                self.duplicate_count += 1
                logger.info(f"发现重复文章，跳过: {article.get('title', '')[:30]}...")
        
        return unique_articles
    
    def load_history_urls(self, history_file: str) -> None:
        """
        从历史文件加载已爬取的URL，实现跨批次去重
        
        Args:
            history_file: 历史导出文件路径（CSV/JSON）
        """
        import os
        import csv
        import json
        
        if not os.path.exists(history_file):
            logger.warning(f"历史文件不存在: {history_file}")
            return
            
        try:
            if history_file.endswith('.csv'):
                with open(history_file, 'r', encoding='utf-8-sig') as f:
                    reader = csv.DictReader(f)
                    for row in reader:
                        url = row.get('url', '')
                        if url:
                            self.crawled_urls.add(url)
            elif history_file.endswith('.json'):
                with open(history_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    for item in data:
                        url = item.get('url', '')
                        if url:
                            self.crawled_urls.add(url)
            
            logger.info(f"从历史文件加载 {len(self.crawled_urls)} 条已爬取记录")
        except Exception as e:
            logger.error(f"加载历史文件失败: {e}")
    
    def _extract_article_info(self, url: str, soup: BeautifulSoup = None) -> Optional[Dict[str, str]]:
        """
        从详情页提取文章信息
        
        Args:
            url: 文章详情页URL
            soup: 已有的BeautifulSoup对象（可选，避免重复请求）
            
        Returns:
            包含文章信息的字典，失败返回None
        """
        if soup is None:
            soup = self._make_request(url)
            if not soup:
                logger.error(f"无法获取文章详情页: {url}")
                return None
            
        article_info = {
            'title': '',
            'publish_time': '',
            'author': '',
            'summary': '',
            'content': '',
            'url': url
        }
        
        title = self._extract_title(soup)
        article_info['title'] = title if title else '未获取到标题'
        
        publish_time = self._extract_publish_time(soup)
        article_info['publish_time'] = publish_time if publish_time else '未获取到发布时间'
        
        author = self._extract_author(soup)
        article_info['author'] = author if author else '未获取到作者'
        
        summary = self._extract_summary(soup)
        article_info['summary'] = summary if summary else '未获取到摘要'
        
        if self.enable_content:
            content = self._extract_content(soup, url)
            article_info['content'] = content if content else '未获取到正文'
        
        return article_info
    
    def _extract_title(self, soup: BeautifulSoup) -> str:
        """提取文章标题"""
        selectors = [
            'h1.article-title',
            'h1.post-title',
            'h1.entry-title',
            'h1.title',
            '.article-header h1',
            '.post-header h1',
            'article h1',
            'h1',
        ]
        
        for selector in selectors:
            elem = soup.select_one(selector)
            if elem:
                return elem.get_text(strip=True)
        return ''
    
    def _extract_publish_time(self, soup: BeautifulSoup) -> str:
        """提取发布时间"""
        selectors = [
            'time[datetime]',
            '.publish-time',
            '.post-time',
            '.article-time',
            '.date',
            '.published',
            'span.time',
            '[class*="time"]',
            '[class*="date"]',
        ]
        
        for selector in selectors:
            elem = soup.select_one(selector)
            if elem:
                if elem.name == 'time' and elem.get('datetime'):
                    return elem['datetime']
                text = elem.get_text(strip=True)
                if text:
                    return text
        return ''
    
    def _extract_author(self, soup: BeautifulSoup) -> str:
        """提取作者"""
        selectors = [
            '.author-name',
            '.author',
            '.post-author',
            '.article-author',
            '[class*="author"]',
            'a[rel="author"]',
            'span[itemprop="author"]',
        ]
        
        for selector in selectors:
            elem = soup.select_one(selector)
            if elem:
                return elem.get_text(strip=True)
        return ''
    
    def _extract_summary(self, soup: BeautifulSoup) -> str:
        """提取摘要"""
        selectors = [
            '.article-summary',
            '.post-summary',
            '.article-excerpt',
            '.post-excerpt',
            '.excerpt',
            'meta[name="description"]',
            'meta[property="og:description"]',
        ]
        
        for selector in selectors:
            elem = soup.select_one(selector)
            if elem:
                if elem.name == 'meta':
                    content = elem.get('content', '')
                    if content:
                        return content.strip()
                text = elem.get_text(strip=True)
                if text:
                    return text[:500]
        return ''
    
    def _extract_content(self, soup: BeautifulSoup, url: str = '') -> str:
        """
        提取文章完整正文内容
        
        Args:
            soup: BeautifulSoup对象
            url: 文章URL（用于日志）
            
        Returns:
            清洗后的正文内容
        """
        try:
            content_selectors = [
                '.article-content',
                '.post-body',
                '.post-content',
                '.entry-content',
                '.article-body',
                '.blog-content',
                '#article-content',
                '#post-content',
                '.cnblogs-post-body',
                '#cnblogs_post_body',
                '.content',
                '#content',
                'article .content',
                '.post .content',
            ]
            
            for selector in content_selectors:
                content_elem = soup.select_one(selector)
                if content_elem:
                    for ad_selector in [
                        '.ad',
                        '.advertisement',
                        '.ads',
                        '.sidebar',
                        '.nav',
                        '.navigation',
                        '.comment',
                        '.comments',
                        '.related',
                        '.recommend',
                        '.share',
                        'script',
                        'style',
                    ]:
                        for ad in content_elem.select(ad_selector):
                            ad.decompose()
                    
                    lines = (line.strip() for line in content_elem.get_text().splitlines())
                    chunks = (phrase.strip() for line in lines for phrase in line.split('  '))
                    content = '\n'.join(chunk for chunk in chunks if chunk)
                    
                    if content and len(content) > 50:
                        logger.info(f"正文提取成功: {url[:50]}... (长度: {len(content)})")
                        return content
            
            logger.warning(f"正文提取失败，未匹配到正文选择器: {url}")
            return ''
            
        except Exception as e:
            logger.error(f"正文提取异常 {url}: {e}")
            return ''
    
    def _find_next_page(self, soup: BeautifulSoup, base_url: str) -> Optional[str]:
        """
        查找下一页链接
        
        Args:
            soup: BeautifulSoup对象
            base_url: 基础URL
            
        Returns:
            下一页URL，不存在返回None
        """
        cnblogs_next = soup.select_one('div.pager a:last-child')
        if cnblogs_next:
            text = cnblogs_next.get_text(strip=True)
            if '下一页' in text or 'Next' in text.lower() or '>' in text:
                href = cnblogs_next.get('href')
                if href:
                    next_url = urljoin(base_url, href)
                    logger.info(f"找到下一页: {next_url}")
                    return next_url
        
        selectors = [
            'a.next',
            'a.next-page',
            'a.page-next',
            'a[rel="next"]',
            '.pagination .next a',
            '.pager .next a',
            '.page-next a',
            'li.next a',
        ]
        
        for selector in selectors:
            try:
                elem = soup.select_one(selector)
                if elem and elem.get('href'):
                    next_url = urljoin(base_url, elem['href'])
                    logger.info(f"找到下一页: {next_url}")
                    return next_url
            except Exception:
                continue
        
        all_links = soup.select('a')
        for link in all_links:
            text = link.get_text(strip=True)
            href = link.get('href', '')
            if ('下一页' in text or 'next' in text.lower()) and href:
                next_url = urljoin(base_url, href)
                logger.info(f"找到下一页: {next_url}")
                return next_url
                
        return None
    
    def crawl_list_page(self, url: str) -> List[Dict[str, str]]:
        """
        爬取单个列表页的所有文章
        
        Args:
            url: 列表页URL
            
        Returns:
            文章信息字典列表
        """
        articles = []
        
        soup = self._make_request(url)
        if not soup:
            logger.error(f"无法获取列表页: {url}")
            return articles
            
        article_links = self._extract_article_links(soup, url)
        logger.info(f"在列表页找到 {len(article_links)} 篇文章")
        
        for link in article_links:
            if self.enable_dedup and link in self.crawled_urls:
                self.total_crawled += 1
                self.duplicate_count += 1
                logger.info(f"发现重复文章URL，跳过: {link[:50]}...")
                continue
                
            time.sleep(self.delay)
            
            article_info = self._extract_article_info(link)
            if article_info:
                articles.append(article_info)
                logger.info(f"成功提取: {article_info['title'][:30]}...")
                
        return self._dedup_articles(articles)
    
    def crawl_with_pagination(
        self,
        list_url: str,
        max_pages: int = 5
    ) -> List[Dict[str, str]]:
        """
        分页爬取博客列表
        
        Args:
            list_url: 列表页URL
            max_pages: 最大爬取页数
            
        Returns:
            所有文章信息字典列表
        """
        all_articles = []
        current_url = list_url
        current_page = 1
        
        while current_page <= max_pages:
            logger.info(f"=" * 50)
            logger.info(f"正在爬取第 {current_page} 页")
            logger.info(f"=" * 50)
            
            soup = self._make_request(current_url)
            if not soup:
                logger.error(f"无法获取列表页: {current_url}")
                break
            
            articles_from_list = self._extract_articles_from_list(soup, current_url)
            articles_from_list = self._dedup_articles(articles_from_list)
            
            if articles_from_list:
                logger.info(f"从列表页直接提取 {len(articles_from_list)} 篇文章")
                all_articles.extend(articles_from_list)
                for article in articles_from_list:
                    logger.info(f"成功提取: {article['title'][:30]}...")
            else:
                logger.info("未能从列表页提取文章，尝试提取详情页链接...")
                article_links = self._extract_article_links(soup, current_url)
                logger.info(f"找到 {len(article_links)} 个文章详情页链接")
                
                for link in article_links:
                    if self.enable_dedup and link in self.crawled_urls:
                        self.total_crawled += 1
                        self.duplicate_count += 1
                        logger.info(f"发现重复文章URL，跳过: {link[:50]}...")
                        continue
                        
                    time.sleep(self.delay)
                    
                    article_info = self._extract_article_info(link)
                    if article_info:
                        all_articles.append(article_info)
                        if self.enable_dedup:
                            self.crawled_urls.add(article_info['url'])
                        logger.info(f"成功提取: {article_info['title'][:30]}...")
            
            next_url = self._find_next_page(soup, current_url)
            
            if not next_url or next_url == current_url:
                logger.info("未找到下一页链接，停止爬取")
                break
                
            current_url = next_url
            current_page += 1
            
            if current_page <= max_pages:
                logger.info(f"等待 {self.delay} 秒后继续...")
                time.sleep(self.delay)
        
        logger.info(f"=" * 50)
        logger.info("爬取统计")
        logger.info(f"=" * 50)
        if self.enable_dedup:
            logger.info(f"总爬取数: {self.total_crawled}")
            logger.info(f"重复数量: {self.duplicate_count}")
            logger.info(f"去重后数量: {len(all_articles)}")
        else:
            logger.info(f"爬取完成，共获取 {len(all_articles)} 篇文章")
        logger.info(f"=" * 50)
        
        return all_articles
