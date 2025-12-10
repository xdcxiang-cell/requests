# rcli - 命令行HTTP客户端使用文档

## 简介

rcli 是一个基于 Python requests 库开发的轻量级命令行HTTP客户端工具，可以方便地发送各种HTTP请求，支持会话管理、JSON和表单数据格式。

## 功能特性

- ✅ 支持 GET、POST、PUT、DELETE 等常用HTTP方法
- ✅ 自动识别JSON和表单数据格式
- ✅ 支持自定义请求头
- ✅ 会话持久化，自动保存和携带Cookies
- ✅ 彩色化格式化输出响应内容
- ✅ 支持超时配置
- ✅ 详细的请求和响应信息展示

## 安装和运行

### 前置要求

- Python 3.9+
- requests 库 (已包含在项目依赖中)

### 直接运行

```bash
python3 rcli.py [选项]
```

## 使用示例

### 1. 基础GET请求

```bash
# 简单GET请求
python3 rcli.py -u https://httpbin.ceshiren.com/get

# 带超时设置
python3 rcli.py -u https://httpbin.ceshiren.com/get -t 10
```

### 2. POST JSON请求

```bash
# 发送JSON数据
python3 rcli.py -m POST -u https://httpbin.ceshiren.com/post \
  -d '{"username": "admin", "password": "123456"}' \
  -H "Content-Type: application/json"
```

### 3. POST表单请求

```bash
# 自动识别表单格式
python3 rcli.py -m POST -u https://httpbin.ceshiren.com/post \
  -d "username=admin&password=123456&remember=1"
```

### 4. 自定义请求头

```bash
# 自定义User-Agent和API密钥
python3 rcli.py -u https://httpbin.ceshiren.com/headers \
  -H "User-Agent: MyCli/1.0" \
  -H "X-API-Key: abc123xyz"
```

### 5. PUT请求

```bash
python3 rcli.py -m PUT -u https://httpbin.ceshiren.com/put \
  -d '{"name": "test", "value": "updated"}'
```

### 6. DELETE请求

```bash
python3 rcli.py -m DELETE -u https://httpbin.ceshiren.com/delete
```

### 7. 会话管理

```bash
# 登录系统（会话会自动保存）
python3 rcli.py -m POST -u https://example.com/login \
  -d "username=admin&password=123456"

# 使用已保存的会话访问需要认证的页面
python3 rcli.py -u https://example.com/profile

# 清除会话
python3 rcli.py --clear-session
```

### 8. 详细输出模式

```bash
python3 rcli.py -v -u https://httpbin.ceshiren.com/get
```

## 命令行参数

```
usage: rcli.py [-h] [-m {GET,POST,PUT,DELETE}] [-u URL] [-d DATA]
               [-H HEADER] [-t TIMEOUT] [--clear-session] [-v]

rcli - A command-line HTTP client built on requests

options:
  -h, --help            显示帮助信息并退出
  -m, --method {GET,POST,PUT,DELETE}
                        HTTP请求方法 (默认: GET)
  -u, --url URL         请求目标URL
  -d, --data DATA       请求体数据，支持JSON和表单格式
  -H, --header HEADER   自定义请求头（例如："Content-Type: application/json"）
  -t, --timeout TIMEOUT 请求超时时间（秒，默认: 30）
  --clear-session       清除已保存的会话Cookies
  -v, --verbose         启用详细输出模式
```

## 数据格式自动识别

rcli会自动识别请求数据格式：

1.  **JSON格式**：如果数据以 `{` 开头并以 `}` 结尾，或者Content-Type设置为application/json，则自动作为JSON数据发送
2.  **表单格式**：如果数据包含 `&` 和 `=` 字符，则自动解析为表单数据发送
3.  **原始字符串**：其他格式作为原始字符串发送

## 注意事项

1.  使用JSON数据时，请确保引号正确转义，或使用单引号包裹JSON字符串
2.  会话数据保存在本地文件中，退出程序后依然保留，使用--clear-session可以清除
3.  对于国内站点建议使用国内镜像（如httpbin.ceshiren.com）以获得更好的连接速度
4.  如果遇到SSL证书问题，可以修改代码关闭证书验证（不建议生产环境使用）

## 故障排除

### 常见问题

1.  **连接超时**：增加超时时间参数 `-t 60`
2.  **JSON解析错误**：检查JSON格式是否正确，确保引号配对
3.  **表单数据不生效**：确保数据格式为 `key1=value1&key2=value2` 格式
4.  **证书验证失败**：对于自签名证书，可以修改代码添加 `verify=False` 参数

## 更新日志

### v1.0 (2025-12-10)
- 初始版本发布
- 支持基础HTTP方法
- 自动识别JSON和表单数据
- 会话管理功能
- 彩色格式化输出