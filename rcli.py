#!/usr/bin/env python3
"""
rcli - A command-line HTTP client built on requests library.

Features:
    - Support GET, POST, PUT, DELETE HTTP methods
    - Session persistence with cookie storage
    - Beautiful colored output with JSON formatting
    - Comprehensive error handling
"""

import argparse
import json
import logging
import os
import sys
import time
try:
    from typing import Dict, Optional, Any, Tuple
    from typing import List
except ImportError:
    # Fallback for Python versions without typing module
    Dict = dict
    Optional = type(None)
    Any = object
    Tuple = tuple
    List = list

# Compatibility for Python 2 print statement
def print_end(string, end='\n'):
    sys.stdout.write(string + end)

try:
    from urllib.parse import urlparse
except ImportError:
    from urlparse import urlparse

import requests
from requests import Request, Response, Session, exceptions


# ANSI color codes
class Colors:
    """ANSI color codes for terminal output."""
    HEADER = '\033[95m'
    OKBLUE = '\033[94m'
    OKGREEN = '\033[92m'
    WARNING = '\033[93m'
    FAIL = '\033[91m'
    ENDC = '\033[0m'
    BOLD = '\033[1m'
    UNDERLINE = '\033[4m'


class SessionManager:
    """Manages HTTP session with cookie persistence."""
    
    DEFAULT_SESSION_FILE = os.path.expanduser("~/.rcli_session")
    
    def __init__(self, session_file=None):
        # type: (Optional[str]) -> None
        self.session_file = session_file or self.DEFAULT_SESSION_FILE
        self.session = Session()
        self._load_session()
    
    def _load_session(self):
        # type: () -> None
        """Load saved cookies from session file."""
        try:
            if os.path.exists(self.session_file):
                with open(self.session_file, 'r') as f:
                    cookies = json.load(f)
                    for cookie in cookies:
                        self.session.cookies.set(
                            name=cookie['name'],
                            value=cookie['value'],
                            domain=cookie.get('domain'),
                            path=cookie.get('path')
                        )
                logging.debug("Loaded session cookies from {0}".format(self.session_file))
        except Exception as e:
            logging.warning("Failed to load session: {0}".format(str(e)))
    
    def _save_session(self):
        # type: () -> None
        """Save current cookies to session file."""
        try:
            # Create parent directory if it doesn't exist
            dirname = os.path.dirname(self.session_file)
            if dirname and not os.path.exists(dirname):
                os.makedirs(dirname)
            
            cookies = []
            for cookie in self.session.cookies:
                cookies.append({
                    'name': cookie.name,
                    'value': cookie.value,
                    'domain': cookie.domain,
                    'path': cookie.path
                })
            
            with open(self.session_file, 'w') as f:
                json.dump(cookies, f, indent=2)
            logging.debug("Saved session cookies to {0}".format(self.session_file))
        except Exception as e:
            logging.warning("Failed to save session: {0}".format(str(e)))
    
    def clear_session(self):
        # type: () -> None
        """Clear current session and delete session file."""
        self.session.cookies.clear()
        if os.path.exists(self.session_file):
            os.remove(self.session_file)
        logging.info("Session cleared successfully")
    
    def send_request(self, method, url,
                   data=None,
                   headers=None,
                   timeout=30):
        # type: (str, str, Optional[Dict[str, Any]], Optional[Dict[str, str]], int) -> Tuple[Response, float]
        """
        Send HTTP request and persist session.
        
        Args:
            method: HTTP method
            url: Request URL
            data: Request body data
            headers: Request headers
            timeout: Request timeout in seconds
            
        Returns:
            Tuple of response object and elapsed time
        """
        try:
            start_time = time.time()
            
            # Use json parameter for dict data, use data parameter for string form data
            request_kwargs = {'method': method.upper(), 'url': url, 'headers': headers.copy() if headers else {}}
            
            if isinstance(data, dict):
                request_kwargs['json'] = data
            elif data is not None:
                # Check if data is form encoded
                if '&' in data and '=' in data and not (data.startswith('{') and data.endswith('}')):
                    # Parse form data
                    from urllib.parse import parse_qs, urlencode
                    try:
                        form_data = parse_qs(data)
                        # Convert single-element lists to values
                        form_data = {k: v[0] for k, v in form_data.items()}
                        request_kwargs['data'] = form_data
                    except:
                        request_kwargs['data'] = data
                else:
                    request_kwargs['data'] = data
            
            request = Request(**request_kwargs)
            prepared = self.session.prepare_request(request)
            
            response = self.session.send(prepared, timeout=timeout)
            elapsed_time = time.time() - start_time
            
            # Save session after each request
            self._save_session()
            
            return response, elapsed_time
        except exceptions.RequestException as e:
            raise


class OutputFormatter:
    """Handles formatted and colored output for CLI."""
    
    @staticmethod
    def print_request_info(method, url, headers=None,
                         data=None):
        # type: (str, str, Optional[Dict[str, str]], Optional[Dict[str, Any]]) -> None
        """Print formatted request information."""
        print("\n{0}{1}=== Request ==={2}".format(Colors.BOLD, Colors.HEADER, Colors.ENDC))
        print("{0}Method:{1} {2}".format(Colors.BOLD, Colors.ENDC, method.upper()))
        print("{0}URL:{1} {2}".format(Colors.BOLD, Colors.ENDC, url))
        
        if headers:
            print("\n{0}Headers:{1}".format(Colors.BOLD, Colors.ENDC))
            for key, value in headers.items():
                print("  {0}{1}:{2} {3}".format(Colors.OKBLUE, key, Colors.ENDC, value))
        
        if data:
            print("\n{0}Body:{1}".format(Colors.BOLD, Colors.ENDC))
            try:
                formatted = json.dumps(data, indent=2)
                print("  {0}".format(formatted))
            except:
                print("  {0}".format(data))
        
        print()
    
    @staticmethod
    def print_response_info(response, elapsed_time):
        # type: (Response, float) -> None
        """Print formatted response information with colored output."""
        print("{0}{1}=== Response ==={2}".format(Colors.BOLD, Colors.HEADER, Colors.ENDC))
        
        # Status code with color
        status_color = Colors.OKGREEN if 200 <= response.status_code < 300 else \
                      Colors.WARNING if 300 <= response.status_code < 400 else \
                      Colors.FAIL
        print("{0}Status:{1} {2}{3} {4}{5}".format(
            Colors.BOLD, Colors.ENDC, status_color, 
            response.status_code, response.reason, Colors.ENDC
        ))
        print("{0}Time Elapsed:{1} {2:.3f}s".format(Colors.BOLD, Colors.ENDC, elapsed_time))
        print("{0}Size:{1} {2} bytes".format(Colors.BOLD, Colors.ENDC, len(response.content)))
        
        # Headers
        print("\n{0}Headers:{1}".format(Colors.BOLD, Colors.ENDC))
        for key, value in response.headers.items():
            print("  {0}{1}:{2} {3}".format(Colors.OKBLUE, key, Colors.ENDC, value))
        
        # Response content
        print("\n{0}Body:{1}".format(Colors.BOLD, Colors.ENDC))
        try:
            # Try to parse as JSON
            json_data = response.json()
            print(json.dumps(json_data, indent=2))
        except ValueError:
            # Fallback to plain text
            print(response.text if response.text else "(Empty response)")
        except Exception as e:
            # Handle other JSON parsing errors
            sys.stderr.write("JSON parsing failed: {0}\n".format(str(e)))
            print(response.text if response.text else "(Empty response)")
        
        print()
    
    @staticmethod
    def _print_colored_json(obj, indent=0):
        # type: (Any, int) -> None
        """Print JSON data with syntax highlighting."""
        indent_str = "  " * indent
        
        if isinstance(obj, dict):
            if not obj:
                print("{0}{1}{{{2}}}".format(indent_str, Colors.OKBLUE, Colors.ENDC))
                return
                
            print("{0}{1}{{{2}".format(indent_str, Colors.OKBLUE, Colors.ENDC))
            
            items = list(obj.items())
            for i, (key, value) in enumerate(items):
                print("{0}  {1}\"{2}\"{3}: ".format(indent_str, Colors.HEADER, key, Colors.ENDC))
                OutputFormatter._print_colored_json(value, indent + 2)
                if i < len(items) - 1:
                    print(",")
                
            print("{0}{1}}}{2}".format(indent_str, Colors.OKBLUE, Colors.ENDC))
            
        elif isinstance(obj, list):
            if not obj:
                print("{0}{1}[{2}]".format(indent_str, Colors.OKBLUE, Colors.ENDC))
                return
                
            print("{0}{1}[{2}".format(indent_str, Colors.OKBLUE, Colors.ENDC))
            
            items = obj
            for i, item in enumerate(items):
                print("{0}  ".format(indent_str))
                OutputFormatter._print_colored_json(item, indent + 2)
                if i < len(items) - 1:
                    print(",")
                
            print("{0}{1}]{2}".format(indent_str, Colors.OKBLUE, Colors.ENDC))
            
        elif isinstance(obj, str):
            print("{0}{1}\"{2}\"{3}".format(indent_str, Colors.OKGREEN, obj, Colors.ENDC))
            
        elif isinstance(obj, bool):
            print("{0}{1}{2}{3}".format(indent_str, Colors.WARNING, str(obj).lower(), Colors.ENDC))
            
        elif isinstance(obj, (int, float)):
            print("{0}{1}{2}{3}".format(indent_str, Colors.FAIL, obj, Colors.ENDC))
            
        elif obj is None:
            print("{0}{1}null{2}".format(indent_str, Colors.WARNING, Colors.ENDC))
    
    @staticmethod
    def print_error(message, exception=None):
        # type: (str, Optional[Exception]) -> None
        """Print formatted error message."""
        sys.stderr.write("\n{0}{1}Error:{2} {3}\n".format(Colors.FAIL, Colors.BOLD, Colors.ENDC, message))
        if exception:
            sys.stderr.write("{0}Details:{1} {2}\n".format(Colors.FAIL, Colors.ENDC, str(exception)))
        sys.stderr.write("\n")


class RCLI:
    """Main RCLI application class."""
    
    def __init__(self):
        # type: () -> None
        self._setup_logging()
        self.session_manager = SessionManager()
        self.formatter = OutputFormatter()
        self.parser = self._create_parser()
    
    def _setup_logging(self):
        # type: () -> None
        """Setup logging configuration."""
        logging.basicConfig(
            level=logging.WARNING,
            format='%(levelname)s: %(message)s'
        )
    
    def _create_parser(self):
        # type: () -> argparse.ArgumentParser
        """Create CLI argument parser."""
        parser = argparse.ArgumentParser(
            description="rcli - A command-line HTTP client built on requests"
        )
        
        # Main arguments
        parser.add_argument('-m', '--method', default='GET', 
                          choices=['GET', 'POST', 'PUT', 'DELETE'],
                          help='HTTP method to use (default: GET)')
        parser.add_argument('-u', '--url',
                          help='Target URL for the request')
        parser.add_argument('-d', '--data', help='Request body data in JSON format')
        parser.add_argument('-H', '--header', action='append',
                          help='Custom request headers (e.g., "Content-Type: application/json")')
        parser.add_argument('-t', '--timeout', type=int, default=30,
                          help='Request timeout in seconds (default: 30)')
        
        # Session management
        parser.add_argument('--clear-session', action='store_true',
                          help='Clear saved session cookies')
        
        # Output options
        parser.add_argument('-v', '--verbose', action='store_true',
                          help='Enable verbose output')
        
        return parser
    
    def _parse_headers(self, header_args=None):
        # type: (Optional[List[str]]) -> Dict[str, str]
        """Parse header arguments into dictionary."""
        headers = {}
        if not header_args:
            return headers
            
        for header in header_args:
            try:
                key, value = header.split(':', 1)
                headers[key.strip()] = value.strip()
            except ValueError:
                logging.warning("Invalid header format: {0}. Skipping.".format(header))
                
        return headers
    
    def _parse_data(self, data_str=None, headers=None):
        # type: (Optional[str], Optional[Dict[str, str]]) -> Optional[Union[Dict[str, Any], str]]
        """Parse data string into appropriate format based on content type."""
        if not data_str:
            return None
            
        try:
            # Try to read from file if starts with @
            if data_str.startswith('@'):
                file_path = data_str[1:]
                with open(file_path, 'r') as f:
                    content = f.read()
                    
                # Determine format based on headers
                if headers and 'Content-Type' in headers and headers['Content-Type'].lower() == 'application/json':
                    return json.loads(content)
                return content
            
            # Check if content type is JSON
            is_json = False
            if headers and 'Content-Type' in headers:
                is_json = headers['Content-Type'].lower() == 'application/json'
                
            # Parse as JSON if content type is JSON or data looks like JSON
            if is_json or (data_str.startswith('{') and data_str.endswith('}')) or (data_str.startswith('[') and data_str.endswith(']')):
                return json.loads(data_str)
            
            # Otherwise return as form data string
            return data_str
            
        except json.JSONDecodeError as e:
            # If we explicitly expected JSON but got invalid data, raise error
            if headers and 'Content-Type' in headers and headers['Content-Type'].lower() == 'application/json':
                raise ValueError("Invalid JSON data: {0}".format(str(e)))
            # Otherwise just return the raw string
            return data_str
        except FileNotFoundError:
            raise ValueError("File not found: {0}".format(data_str[1:]))
        except Exception as e:
            raise ValueError("Failed to parse data: {0}".format(str(e)))
    
    def _validate_url(self, url):
        # type: (str) -> None
        """Validate URL format."""
        try:
            result = urlparse(url)
            if not all([result.scheme, result.netloc]):
                raise ValueError("URL must include scheme (http/https) and hostname")
            if result.scheme not in ['http', 'https']:
                raise ValueError("URL scheme must be http or https")
        except Exception as e:
            raise ValueError("Invalid URL: {0}".format(str(e)))
    
    def run(self):
        # type: () -> int
        """Main application entry point."""
        args = self.parser.parse_args()
        
        # Set verbose logging if requested
        if args.verbose:
            logging.getLogger().setLevel(logging.DEBUG)
        
        # Handle clear session
        if args.clear_session:
            self.session_manager.clear_session()
            print("Session cleared successfully")
            return 0
        
        # Validate URL
        if not args.url:
            self.parser.print_help()
            return 1
            
        self._validate_url(args.url)
        
        # Parse headers first
        headers = self._parse_headers(args.header)
        
        # Parse data based on content type
        data = self._parse_data(args.data, headers)
        
        # Print request info
        self.formatter.print_request_info(args.method, args.url, headers, data)
        
        try:
            # Send request
            response, elapsed_time = self.session_manager.send_request(
                method=args.method,
                url=args.url,
                data=data,
                headers=headers,
                timeout=args.timeout
            )
            
            # Print response info
            self.formatter.print_response_info(response, elapsed_time)
            
            # Return exit code based on status code
            return 0 if 200 <= response.status_code < 400 else 1
        
        except ValueError as e:
            self.formatter.print_error("Input validation failed", e)
            return 1
        except exceptions.Timeout:
            self.formatter.print_error("Request timed out")
            return 1
        except exceptions.ConnectionError:
            self.formatter.print_error("Failed to connect to server")
            return 1
        except exceptions.SSLError:
            self.formatter.print_error("SSL certificate verification failed")
            return 1
        except exceptions.HTTPError as e:
            self.formatter.print_error("HTTP error occurred", e)
            return 1
        except Exception as e:
            self.formatter.print_error("Unexpected error occurred", e)
            logging.exception("Unexpected error")
            return 1


if __name__ == "__main__":
    app = RCLI()
    sys.exit(app.run())
