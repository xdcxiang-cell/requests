# rcli.py - 命令行 HTTP 客户端使用文档

## 简介

rcli.py 是一个基于 Python requests 库开发的命令行 HTTP 客户端工具，提供了现代化的命令行体验和丰富的功能特性。

## 功能特性

### 🎯 核心功能

1.  **多 HTTP 方法支持**: GET, POST, PUT, DELETE
2.  **会话持久化**: 自动保存和加载 Cookies，实现登录态保持
3.  **彩色格式化输出**: 终端彩色高亮显示 JSON 响应
4.  **完善的错误处理**: 友好的错误提示和异常处理
5.  **自定义请求头**: 支持添加任意自定义请求头
6.  **超时控制**: 可配置的请求超时时间

### 🎨 输出特性

- 显示请求方法、URL、请求头和请求体
- 显示响应状态码、响应时间、响应头
- JSON 响应自动格式化并带有语法高亮
- 非 JSON 响应原样输出

## 安装要求

1.  Python 3.6+
2.  requests 库

安装依赖：
```bash
pip install requests
```

## 快速开始

### 基本使用

#### GET 请求
```bash
python rcli.py -u https://httpbin.org/get
```

#### POST 请求
```bash
python rcli.py -m POST -u https://httpbin.org/post -d '{"username": "admin", "password": "123456"}'
```

#### PUT 请求
```bash
python rcli.py -m PUT -u https://httpbin.org/put -d '{"name": "updated_name"}'
```

#### DELETE 请求
```bash
python rcli.py -m DELETE -u https://httpbin.org/delete
```

### 高级用法

#### 自定义请求头
```bash
python rcli.py -u https://httpbin.org/get -H "User-Agent: rcli-client/1.0" -H "X-Custom-Header: value"
```

#### 设置超时时间
```bash
python rcli.py -u https://httpbin.org/get -t 10
```

#### 清除会话
```bash
python rcli.py --clear-session
```

#### 启用调试日志
```bash
python rcli.py -u https://httpbin.org/get --debug
```

## 命令行参数

| 参数 | 简写 | 说明 |
|------|------|------|
| `--method` | `-m` | HTTP 请求方法，可选值：GET, POST, PUT, DELETE（默认：GET） |
| `--url` | `-u` | 请求目标 URL（必填） |
| `--data` | `-d` | 请求体数据，JSON 格式字符串 |
| `--header` | `-H` | 自定义请求头，格式为 Key:Value，可多次使用 |
| `--timeout` | `-t` | 请求超时时间(秒)，默认 30s |
| `--clear-session` | | 清除本地会话 Cookies |
| `--debug` | | 启用调试日志 |
| `--help` | `-h` | 显示帮助信息 |

## 会话管理

rcli.py 会自动在当前目录创建 `.rcli_session` 文件来保存 Cookies：

1.  **会话持久化**: 所有请求的 Cookies 都会自动保存到本地文件
2.  **自动加载**: 启动时自动加载之前保存的会话
3.  **会话清除**: 使用 `--clear-session` 参数可以清除本地会话文件

## 输出格式说明

### 请求信息
```
Request:
  Method: GET
  URL: https://httpbin.org/get

  Headers:
  User-Agent: python-requests/2.31.0
  Accept-Encoding: gzip, deflate
  Accept: */*
  Connection: keep-alive
```

### 响应信息
```
Status: 200 OK
Time: 123.45ms
URL: https://httpbin.org/get

Response Headers:
  Date: Wed, 20 Sep 2023 12:00:00 GMT
  Content-Type: application/json
  Content-Length: 200
  Connection: keep-alive

Response Body:
{
  "args": {},
  "headers": {
    "Accept": "*/*",
    "Accept-Encoding": "gzip, deflate",
    "Host": "httpbin.org",
    "User-Agent": "python-requests/2.31.0"
  },
  "origin": "192.168.1.100",
  "url": "https://httpbin.org/get"
}
```

## 错误处理

rcli.py 会捕获并友好显示以下错误类型：

1.  **参数错误**: 无效的 URL 格式、JSON 格式错误
2.  **请求超时**: 请求超过指定时间
3.  **连接错误**: 无法连接到目标服务器
4.  **SSL 错误**: SSL 证书验证失败
5.  **HTTP 错误**: 4xx/5xx HTTP 状态码
6.  **未知错误**: 其他未预期的错误

## 示例

### 示例 1: 获取用户信息
```bash
python rcli.py -u https://api.example.com/users/123
```

### 示例 2: 创建新用户
```bash
python rcli.py -m POST -u https://api.example.com/users \
  -d '{"name": "John Doe", "email": "john@example.com"}' \
  -H "Content-Type: application/json"
```

### 示例 3: 更新用户信息
```bash
python rcli.py -m PUT -u https://api.example.com/users/123 \
  -d '{"name": "John Updated"}' \
  -H "Authorization: Bearer token123"
```

### 示例 4: 删除用户
```bash
python rcli.py -m DELETE -u https://api.example.com/users/123 \
  -H "Authorization: Bearer token123"
```

## 注意事项

1.  JSON 数据需要使用单引号包裹，或者对双引号进行转义
2.  自定义请求头需要严格按照 `Key:Value` 格式
3.  会话文件 `.rcli_session` 会存储敏感的 Cookies 信息，请妥善保管
4.  在非终端环境下（如管道输出）会自动禁用彩色输出
