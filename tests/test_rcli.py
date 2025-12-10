"""Test cases for rcli.py command-line client."""

import subprocess
import json
import os
import tempfile
import pytest

RCLI_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "rcli.py")
SESSION_FILE = os.path.join(os.path.expanduser("~"), ".rcli_session")

def run_rcli_command(args):
    """Run rcli command and return result."""
    cmd = ["python3", RCLI_PATH] + args
    result = subprocess.run(cmd, capture_output=True, text=True)
    return result

def test_help_output():
    """Test help command output."""
    result = run_rcli_command(["--help"])
    assert result.returncode == 0
    assert "usage: rcli.py" in result.stdout
    assert "rcli - A command-line HTTP client built on requests" in result.stdout
    assert "-m, --method" in result.stdout
    assert "-u, --url" in result.stdout

def test_get_request():
    """Test basic GET request."""
    result = run_rcli_command(["-u", "https://httpbin.ceshiren.com/get"])
    assert result.returncode == 0
    assert "200 OK" in result.stdout
    assert "origin" in result.stdout
    assert "url" in result.stdout

def test_post_json_request():
    """Test POST JSON request."""
    json_data = '{"test": "data", "number": 123}'
    result = run_rcli_command([
        "-m", "POST",
        "-u", "https://httpbin.ceshiren.com/post",
        "-d", json_data,
        "-H", "Content-Type: application/json"
    ])
    assert result.returncode == 0
    assert "200 OK" in result.stdout
    assert "test" in result.stdout
    assert "123" in result.stdout

def test_post_form_request():
    """Test POST form request."""
    form_data = "username=test_user&password=test_pass&active=1"
    result = run_rcli_command([
        "-m", "POST",
        "-u", "https://httpbin.ceshiren.com/post",
        "-d", form_data
    ])
    assert result.returncode == 0
    assert "200 OK" in result.stdout
    assert "username" in result.stdout
    assert "test_user" in result.stdout
    assert "password" in result.stdout
    assert "test_pass" in result.stdout

def test_custom_headers():
    """Test custom request headers."""
    result = run_rcli_command([
        "-u", "https://httpbin.ceshiren.com/headers",
        "-H", "User-Agent: RcliTest/1.0",
        "-H", "X-Custom-Header: test-value"
    ])
    assert result.returncode == 0
    assert "200 OK" in result.stdout
    assert "RcliTest/1.0" in result.stdout
    assert "test-value" in result.stdout

def test_clear_session():
    """Test clearing session cookies."""
    # First create a session file
    try:
        with open(SESSION_FILE, "w") as f:
            f.write("test")
        
        result = run_rcli_command(["--clear-session"])
        assert result.returncode == 0
        # Check stdout since the message is printed there
        assert "Session cleared successfully" in result.stdout
        assert not os.path.exists(SESSION_FILE)
    except Exception:
        # Clean up even if test fails
        if os.path.exists(SESSION_FILE):
            os.remove(SESSION_FILE)
        raise

def test_timeout_option():
    """Test timeout option with a slow request."""
    result = run_rcli_command([
        "-u", "https://httpbin.ceshiren.com/delay/2",
        "-t", "1"
    ])
    assert result.returncode != 0  # Should timeout

def test_verbose_mode():
    """Test verbose output mode."""
    result = run_rcli_command(["-v", "-u", "https://httpbin.ceshiren.com/get"])
    assert result.returncode == 0
    # Check stdout for verbose output
    assert "=== Request ===" in result.stdout
    assert "=== Response ===" in result.stdout
    assert "Method:" in result.stdout
    assert "GET" in result.stdout
    assert "Status:" in result.stdout
    assert "200 OK" in result.stdout

def test_put_request():
    """Test PUT request."""
    result = run_rcli_command([
        "-m", "PUT",
        "-u", "https://httpbin.ceshiren.com/put",
        "-d", "test=data"
    ])
    assert result.returncode == 0
    assert "200 OK" in result.stdout
    assert "PUT" in result.stdout

def test_delete_request():
    """Test DELETE request."""
    result = run_rcli_command([
        "-m", "DELETE",
        "-u", "https://httpbin.ceshiren.com/delete"
    ])
    assert result.returncode == 0
    assert "200 OK" in result.stdout
    assert "DELETE" in result.stdout

def test_invalid_json():
    """Test handling of invalid JSON data."""
    invalid_json = '{"test": "data", missing: key}'
    result = run_rcli_command([
        "-m", "POST",
        "-u", "https://httpbin.ceshiren.com/post",
        "-d", invalid_json,
        "-H", "Content-Type: application/json"
    ])
    assert result.returncode != 0
    assert "Invalid JSON data" in result.stderr

@pytest.fixture(autouse=True)
def cleanup_session():
    """Clean up session file before and after tests."""
    if os.path.exists(SESSION_FILE):
        os.remove(SESSION_FILE)
    yield
    if os.path.exists(SESSION_FILE):
        os.remove(SESSION_FILE)

if __name__ == "__main__":
    # Run tests manually
    test_functions = [
        test_help_output,
        test_get_request,
        test_post_json_request,
        test_post_form_request,
        test_custom_headers,
        test_clear_session,
        test_verbose_mode,
        test_put_request,
        test_delete_request
    ]
    
    for test_func in test_functions:
        try:
            test_func()
            print(f"✓ {test_func.__name__} passed")
        except Exception as e:
            print(f"✗ {test_func.__name__} failed: {e}")
    
    # Skip timeout and invalid_json tests by default
    print("\nSkipping timeout and invalid_json tests by default (may take time)")