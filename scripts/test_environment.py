#!/usr/bin/env python3
"""
Test Environment Setup
Kiểm tra tất cả dependencies và AWS credentials
"""

import sys
import subprocess
import os
from pathlib import Path


def check_python_version():
    """Kiểm tra Python version"""
    print("🔍 Checking Python version...", end=" ")
    version = sys.version_info
    if version.major == 3 and version.minor >= 9:
        print(f"✓ Python {version.major}.{version.minor}.{version.micro}")
        return True
    else:
        print(f"✗ Python {version.major}.{version.minor} (cần >= 3.9)")
        return False


def check_package(package_name):
    """Kiểm tra Python package đã cài chưa"""
    print(f"🔍 Checking {package_name}...", end=" ")
    try:
        __import__(package_name)
        # Get version if possible
        try:
            mod = __import__(package_name)
            version = getattr(mod, '__version__', 'installed')
            print(f"✓ {version}")
        except:
            print("✓ installed")
        return True
    except ImportError:
        print(f"✗ not found")
        return False


def check_aws_credentials():
    """Kiểm tra AWS credentials"""
    print("🔍 Checking AWS credentials...", end=" ")
    try:
        import boto3
        sts = boto3.client('sts')
        identity = sts.get_caller_identity()
        account = identity['Account']
        print(f"✓ Account: {account}")
        return True
    except Exception as e:
        print(f"✗ Error: {str(e)}")
        return False


def check_command(command, version_flag='--version'):
    """Kiểm tra command line tool"""
    print(f"🔍 Checking {command}...", end=" ")
    try:
        result = subprocess.run(
            [command, version_flag],
            capture_output=True,
            text=True,
            timeout=5
        )
        if result.returncode == 0:
            version = result.stdout.split('\n')[0]
            print(f"✓ {version}")
            return True
        else:
            print("✗ not found")
            return False
    except FileNotFoundError:
        print("✗ not installed")
        return False
    except Exception as e:
        print(f"✗ Error: {str(e)}")
        return False


def check_env_file():
    """Kiểm tra .env file"""
    print("🔍 Checking .env file...", end=" ")
    env_path = Path('.env')
    if env_path.exists():
        print("✓ found")
        return True
    else:
        print("✗ not found (run: cp .env.example .env)")
        return False


def main():
    print("=" * 60)
    print("🚀 LLM-Based IaC Drift Analyzer - Environment Check")
    print("=" * 60)
    print()

    checks = []

    # Python version
    checks.append(check_python_version())
    print()

    # Essential Python packages
    print("📦 Checking Python packages:")
    essential_packages = ['boto3', 'langchain', 'opensearch', 'click', 'dotenv']
    for package in essential_packages:
        package_name = 'opensearchpy' if package == 'opensearch' else package
        package_name = 'python_dotenv' if package == 'dotenv' else package_name
        checks.append(check_package(package_name))
    print()

    # AWS configuration
    print("☁️  Checking AWS configuration:")
    checks.append(check_aws_credentials())
    print()

    # Command line tools
    print("🛠️  Checking command line tools:")
    checks.append(check_command('terraform'))
    checks.append(check_command('driftctl', 'version'))
    checks.append(check_command('aws', '--version'))
    print()

    # Configuration files
    print("⚙️  Checking configuration:")
    checks.append(check_env_file())
    print()

    # Summary
    print("=" * 60)
    passed = sum(checks)
    total = len(checks)
    
    if passed == total:
        print(f"✅ All checks passed! ({passed}/{total})")
        print()
        print("🎉 Bạn đã sẵn sàng! Tiếp tục với QUICKSTART.md")
        return 0
    else:
        print(f"⚠️  Some checks failed: {passed}/{total} passed")
        print()
        print("📖 Xem SETUP.md để khắc phục các vấn đề")
        return 1


if __name__ == '__main__':
    sys.exit(main())
