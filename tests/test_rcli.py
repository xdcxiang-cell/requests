"""
测试用例文件，用于测试 rcli.py 的核心功能
"""

import json
import os
import unittest
from unittest.mock import Mock, patch, MagicMock

from requests import Response, exceptions

from rcli import RCliSession, ResponseFormatter, RCliClient


class TestRCliSession(unittest.TestCase):
    """测试 RCliSession 类"""
    
    def setUp(self):
        self.session_file = ".test_rcli_session"
        self.test_cookies = {"session_id": "test123", "user": "admin"}
    
    def tearDown(self):
        if os.path.exists(self.session_file):
            os.remove(self.session_file)
    
    def test_load_session(self):
        """测试从文件加载会话"""
        # 创建测试会话文件
        with open(self.session_file, 'w') as f:
            json.dump(self.test_cookies, f)
        
        session = RCliSession(session_file=self.session_file)
        session_cookies = session.session.cookies.get_dict()
        
        self.assertEqual(session_cookies, self.test_cookies)
    
    def test_save_session(self):
        """测试保存会话到文件"""
        session = RCliSession(session_file=self.session_file)
        session.session.cookies.update(self.test_cookies)
        session._save_session()
        
        with open(self.session_file, 'r') as f:
            saved_cookies = json.load(f)
        
        self.assertEqual(saved_cookies, self.test_cookies)
    
    def test_clear_session(self):
        """测试清除会话"""
        # 创建测试会话文件
        with open(self.session_file, 'w') as f:
            json.dump(self.test_cookies, f)
        
        session = RCliSession(session_file=self.session_file)
        session.clear_session()
        
        # 验证会话文件已删除
        self.assertFalse(os.path.exists(self.session_file))
        # 验证当前会话Cookies已清空
        self.assertEqual(session.session.cookies.get_dict(), {})
    
    @patch('requests.Session.request')
    def test_request_success(self, mock_request):
        """测试发送请求成功"""
        mock_response = Mock(spec=Response)
        mock_response.status_code = 200
        mock_response.text = '{"status": "ok"}'
        mock_response.headers = {"Content-Type": "application/json"}
        mock_response.elapsed = Mock()
        mock_response.elapsed.total_seconds.return_value = 0.1
        mock_request.return_value = mock_response
        
        session = RCliSession(session_file=self.session_file)
        response = session.request("GET", "https://httpbin.org/get")
        
        self.assertEqual(response.status_code, 200)
        mock_request.assert_called_once()
    
    @patch('requests.Session.request')
    def test_request_failure(self, mock_request):
        """测试请求失败异常处理"""
        mock_request.side_effect = exceptions.Timeout
        
        session = RCliSession(session_file=self.session_file)
        
        with self.assertRaises(exceptions.Timeout):
            session.request("GET", "https://httpbin.org/get", timeout=1)


class TestResponseFormatter(unittest.TestCase):
    """测试 ResponseFormatter 类"""
    
    def test_colorize(self):
        """测试颜色格式化"""
        text = "test"
        
        # 测试终端环境下的颜色化
        import sys
        is_tty = sys.stdout.isatty
        sys.stdout.isatty = lambda: True
        
        colored = ResponseFormatter.colorize(text, "red")
        self.assertEqual(colored, "\033[31mtest\033[0m")
        
        # 恢复原始属性
        sys.stdout.isatty = is_tty
    
    def test_format_headers(self):
        """测试请求头格式化"""
        headers = {
            "Content-Type": "application/json",
            "Authorization": "Bearer token123"
        }
        
        formatted = ResponseFormatter.format_headers(headers)
        
        self.assertIn("Content-Type: application/json", formatted)
        self.assertIn("Authorization: Bearer token123", formatted)
    
    def test_format_json(self):
        """测试JSON格式化"""
        data = {
            "name": "test",
            "age": 20,
            "active": True,
            "tags": ["a", "b", "c"],
            "null_value": None
        }
        
        import sys
        is_tty = sys.stdout.isatty
        sys.stdout.isatty = lambda: True
        
        formatted = ResponseFormatter.format_json(data)
        
        # 验证包含颜色代码
        self.assertIn("\033[33m\"name\"\033[0m", formatted)
        self.assertIn("\033[32m\"test\"\033[0m", formatted)
        self.assertIn("\033[34m20\033[0m", formatted)
        self.assertIn("\033[35mtrue\033[0m", formatted)
        self.assertIn("\033[35mnull\033[0m", formatted)
        
        # 恢复原始属性
        sys.stdout.isatty = is_tty
    
    def test_format_response(self):
        """测试响应格式化"""
        response = Mock(spec=Response)
        response.status_code = 200
        response.url = "https://httpbin.org/get"
        response.elapsed = Mock()
        response.elapsed.total_seconds.return_value = 0.1
        response.headers = {"Content-Type": "application/json"}
        response.text = '{"status": "ok"}'
        response.json.return_value = {"status": "ok"}
        
        formatted = ResponseFormatter.format_response(response)
        
        self.assertIn("Status: 200 OK", formatted)
        self.assertIn("Time: 100.00ms", formatted)
        self.assertIn("URL: https://httpbin.org/get", formatted)
        self.assertIn("\"status\": \"ok\"", formatted)
    
    def test_format_request(self):
        """测试请求格式化"""
        method = "POST"
        url = "https://httpbin.org/post"
        headers = {"Content-Type": "application/json"}
        data = {"key": "value"}
        
        formatted = ResponseFormatter.format_request(method, url, headers, data)
        
        self.assertIn("Method: POST", formatted)
        self.assertIn("URL: https://httpbin.org/post", formatted)
        self.assertIn("Content-Type: application/json", formatted)
        self.assertIn("\"key\": \"value\"", formatted)


class TestRCliClient(unittest.TestCase):
    """测试 RCliClient 类"""
    
    def setUp(self):
        self.client = RCliClient()
        self.test_args = Mock()
        self.test_args.url = "https://httpbin.org/get"
        self.test_args.method = "GET"
        self.test_args.data = None
        self.test_args.header = None
        self.test_args.timeout = 30
        self.test_args.clear_session = False
    
    def test_invalid_url(self):
        """测试无效URL处理"""
        self.test_args.url = "invalid_url"
        
        import sys
        with self.assertRaises(SystemExit) as context:
            self.client.run(self.test_args)
        
        self.assertEqual(context.exception.code, 1)
    
    def test_invalid_json_data(self):
        """测试无效JSON数据处理"""
        self.test_args.data = "{invalid json}"
        
        import sys
        with self.assertRaises(SystemExit) as context:
            self.client.run(self.test_args)
        
        self.assertEqual(context.exception.code, 1)
    
    def test_invalid_header(self):
        """测试无效请求头处理"""
        self.test_args.header = ["InvalidHeaderWithoutColon"]
        
        import sys
        with self.assertRaises(SystemExit) as context:
            self.client.run(self.test_args)
        
        self.assertEqual(context.exception.code, 1)
    
    def test_valid_header(self):
        """测试有效请求头解析"""
        self.test_args.header = ["Content-Type: application/json", "Authorization: Bearer token123"]
        
        # 模拟请求发送
        with patch.object(self.client.session, 'request') as mock_request:
            mock_response = Mock(spec=Response)
            mock_response.status_code = 200
            mock_response.url = "https://httpbin.org/post"
            mock_response.text = '{"status": "ok"}'
            mock_response.headers = {"Content-Type": "application/json"}
            mock_response.elapsed = Mock()
            mock_response.elapsed.total_seconds.return_value = 0.1
            mock_response.json.return_value = {"status": "ok"}
            mock_request.return_value = mock_response
            
            # 应该不会抛出异常
            self.client.run(self.test_args)
            
            # 验证请求被调用
            mock_request.assert_called_once()
            call_args = mock_request.call_args
            self.assertEqual(call_args[1]['headers'], {
                "Content-Type": "application/json",
                "Authorization": "Bearer token123"
            })


if __name__ == '__main__':
    unittest.main(verbosity=2)
