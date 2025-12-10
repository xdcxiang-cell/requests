#!/usr/bin/env python3
"""
rcli.py - 基于 requests 的命令行 HTTP 客户端工具

功能特性：
1. 支持 GET, POST, PUT, DELETE 等 HTTP 方法
2. 会话持久化，自动保存和读取 Cookies
3. 彩色格式化输出响应内容
4. 完善的异常处理和友好的错误提示
"""

import argparse
import json
import logging
import os
import sys
import time
from typing import Dict, Optional, Any, Union
from urllib.parse import urlparse

import requests
from requests import Session, Response, exceptions


# ANSI 颜色代码
COLORS = {
    'red': '\033[31m',
    'green': '\033[32m',
    'yellow': '\033[33m',
    'blue': '\033[34m',
    'magenta': '\033[35m',
    'cyan': '\033[36m',
    'white': '\033[37m',
    'reset': '\033[0m',
    'bold': '\033[1m'
}

# 日志配置
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[logging.StreamHandler()]
)
logger = logging.getLogger(__name__)


class RCliSession:
    """会话管理类，负责Cookies的持久化存储和读取"""
    
    def __init__(self, session_file: str = ".rcli_session"):
        self.session_file = session_file
        self.session = Session()
        self._load_session()
    
    def _load_session(self) -> None:
        """从本地文件加载会话Cookies"""
        if os.path.exists(self.session_file):
            try:
                with open(self.session_file, 'r') as f:
                    cookies = json.load(f)
                    self.session.cookies.update(cookies)
                logger.debug(f"已从 {self.session_file} 加载会话")
            except Exception as e:
                logger.warning(f"加载会话失败: {e}")
    
    def _save_session(self) -> None:
        """将会话Cookies保存到本地文件"""
        try:
            cookies = self.session.cookies.get_dict()
            with open(self.session_file, 'w') as f:
                json.dump(cookies, f, indent=2)
            logger.debug(f"会话已保存到 {self.session_file}")
        except Exception as e:
            logger.warning(f"保存会话失败: {e}")
    
    def clear_session(self) -> None:
        """清除本地会话文件和当前会话Cookies"""
        self.session.cookies.clear()
        if os.path.exists(self.session_file):
            os.remove(self.session_file)
            logger.info("会话已清除")
    
    def request(
        self,
        method: str,
        url: str,
        data: Optional[Dict[str, Any]] = None,
        headers: Optional[Dict[str, str]] = None,
        timeout: int = 30
    ) -> Response:
        """发送HTTP请求并自动保存会话"""
        try:
            response = self.session.request(
                method=method,
                url=url,
                data=data,
                headers=headers,
                timeout=timeout
            )
            self._save_session()
            return response
        except exceptions.RequestException as e:
            raise e


class ResponseFormatter:
    """响应格式化类，负责美化输出HTTP响应"""
    
    @staticmethod
    def colorize(text: str, color: str) -> str:
        """为文本添加ANSI颜色"""
        if not sys.stdout.isatty():
            return text
        return f"{COLORS.get(color, '')}{text}{COLORS['reset']}"
    
    @staticmethod
    def format_headers(headers: Dict[str, str]) -> str:
        """格式化HTTP头输出"""
        output = []
        for key, value in headers.items():
            output.append(f"  {ResponseFormatter.colorize(key, 'cyan')}: {value}")
        return "\n".join(output)
    
    @staticmethod
    def format_json(data: Dict[str, Any]) -> str:
        """格式化JSON数据并添加语法高亮"""
        def highlight_json(obj: Union[Dict, list, str, int, float, bool, None]) -> str:
            if isinstance(obj, dict):
                items = []
                for key, value in obj.items():
                    key_str = ResponseFormatter.colorize(f'"{key}"', 'yellow')
                    items.append(f"{key_str}: {highlight_json(value)}")
                return "{\n  " + ",\n  ".join(items) + "\n}"
            elif isinstance(obj, list):
                items = [highlight_json(item) for item in obj]
                return "[\n  " + ",\n  ".join(items) + "\n]"
            elif isinstance(obj, str):
                return ResponseFormatter.colorize(f'"{obj}"', 'green')
            elif isinstance(obj, bool):
                return ResponseFormatter.colorize(str(obj).lower(), 'magenta')
            elif isinstance(obj, (int, float)):
                return ResponseFormatter.colorize(str(obj), 'blue')
            elif obj is None:
                return ResponseFormatter.colorize('null', 'magenta')
            return str(obj)
        
        try:
            return highlight_json(data)
        except Exception as e:
            logger.warning(f"JSON格式化失败: {e}")
            return json.dumps(data, indent=2)
    
    @classmethod
    def format_response(cls, response: Response, show_headers: bool = True) -> str:
        """完整格式化HTTP响应"""
        output = []
        
        # 状态行
        status_color = 'green' if 200 <= response.status_code < 300 else 'red'
        output.append(
            f"{cls.colorize('Status:', 'bold')} {cls.colorize(response.status_code, status_color)} "
            f"{requests.status_codes._codes[response.status_code][0].upper()}"
        )
        
        # 响应时间
        elapsed = response.elapsed.total_seconds() * 1000
        output.append(f"{cls.colorize('Time:', 'bold')} {elapsed:.2f}ms")
        
        # URL
        output.append(f"{cls.colorize('URL:', 'bold')} {response.url}")
        
        # 响应头
        if show_headers:
            output.append(f"\n{cls.colorize('Response Headers:', 'bold')}")
            output.append(cls.format_headers(dict(response.headers)))
        
        # 响应体
        if response.text:
            output.append(f"\n{cls.colorize('Response Body:', 'bold')}")
            try:
                json_data = response.json()
                output.append(cls.format_json(json_data))
            except json.JSONDecodeError:
                # 非JSON响应直接输出
                output.append(response.text)
        
        return "\n".join(output)
    
    @classmethod
    def format_request(cls, method: str, url: str, headers: Optional[Dict] = None, data: Optional[Dict] = None) -> str:
        """格式化HTTP请求信息"""
        output = []
        output.append(f"{cls.colorize('Request:', 'bold')}")
        output.append(f"  {cls.colorize('Method:', 'cyan')} {method.upper()}")
        output.append(f"  {cls.colorize('URL:', 'cyan')} {url}")
        
        if headers:
            output.append(f"\n  {cls.colorize('Headers:', 'cyan')}")
            output.append(cls.format_headers(headers))
        
        if data:
            output.append(f"\n  {cls.colorize('Data:', 'cyan')}")
            output.append(cls.format_json(data))
        
        return "\n".join(output)


class RCliClient:
    """主客户端类，协调会话管理和请求发送"""
    
    def __init__(self):
        self.session = RCliSession()
        self.formatter = ResponseFormatter()
    
    def run(self, args: argparse.Namespace) -> None:
        """运行客户端主逻辑"""
        try:
            if args.clear_session:
                self.session.clear_session()
                return
            
            # 验证URL格式
            parsed_url = urlparse(args.url)
            if not parsed_url.scheme or not parsed_url.netloc:
                raise ValueError(f"无效的URL格式: {args.url}")
            
            # 处理请求数据
            data = None
            if args.data:
                try:
                    data = json.loads(args.data)
                except json.JSONDecodeError as e:
                    raise ValueError(f"JSON数据格式错误: {e}")
            
            # 处理请求头
            headers = {}
            if args.header:
                for header in args.header:
                    if ':' not in header:
                        raise ValueError(f"无效的头格式: {header}，正确格式为 Key:Value")
                    key, value = header.split(':', 1)
                    headers[key.strip()] = value.strip()
            
            # 打印请求信息
            logger.info("\n" + self.formatter.format_request(args.method, args.url, headers, data))
            logger.info("-" * 80)
            
            # 发送请求
            start_time = time.time()
            response = self.session.request(
                method=args.method,
                url=args.url,
                data=data,
                headers=headers,
                timeout=args.timeout
            )
            
            # 打印响应信息
            logger.info(self.formatter.format_response(response))
            
        except ValueError as e:
            logger.error(f"{self.formatter.colorize('参数错误:', 'red')} {e}")
            sys.exit(1)
        except exceptions.Timeout:
            logger.error(f"{self.formatter.colorize('请求超时:', 'red')} 超过 {args.timeout}s")
            sys.exit(1)
        except exceptions.ConnectionError:
            logger.error(f"{self.formatter.colorize('连接错误:', 'red')} 无法连接到服务器")
            sys.exit(1)
        except exceptions.SSLError:
            logger.error(f"{self.formatter.colorize('SSL错误:', 'red')} SSL证书验证失败")
            sys.exit(1)
        except exceptions.HTTPError as e:
            logger.error(f"{self.formatter.colorize('HTTP错误:', 'red')} {e}")
            sys.exit(1)
        except Exception as e:
            logger.error(f"{self.formatter.colorize('未知错误:', 'red')} {e}")
            sys.exit(1)


def main() -> None:
    """主函数，解析命令行参数并启动客户端"""
    parser = argparse.ArgumentParser(
        description="rcli - 基于 requests 的命令行 HTTP 客户端",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
使用示例:
  rcli -u https://httpbin.org/get
  rcli -m POST -u https://httpbin.org/post -d '{"key": "value"}'
  rcli -m PUT -u https://httpbin.org/put -d '{"key": "updated"}' -H "Content-Type: application/json"
  rcli --clear-session
        """
    )
    
    # 核心参数
    parser.add_argument(
        '-m', '--method',
        default='GET',
        choices=['GET', 'POST', 'PUT', 'DELETE'],
        help='HTTP 请求方法 (默认: GET)'
    )
    parser.add_argument(
        '-u', '--url',
        required=True,
        help='请求目标 URL'
    )
    parser.add_argument(
        '-d', '--data',
        help='请求体数据，JSON 格式字符串'
    )
    parser.add_argument(
        '-H', '--header',
        action='append',
        help='自定义请求头，格式为 Key:Value，可多次使用'
    )
    parser.add_argument(
        '-t', '--timeout',
        type=int,
        default=30,
        help='请求超时时间(秒)，默认 30s'
    )
    parser.add_argument(
        '--clear-session',
        action='store_true',
        help='清除本地会话 Cookies'
    )
    parser.add_argument(
        '--debug',
        action='store_true',
        help='启用调试日志'
    )
    
    args = parser.parse_args()
    
    # 设置日志级别
    if args.debug:
        logger.setLevel(logging.DEBUG)
    
    # 启动客户端
    client = RCliClient()
    client.run(args)


if __name__ == "__main__":
    main()
