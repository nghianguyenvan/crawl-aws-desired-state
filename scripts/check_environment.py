#!/usr/bin/env python3
"""
Environment Check Script
Kiểm tra môi trường có sẵn sàng chưa
"""

import sys
import subprocess
import os
from pathlib import Path

def check_mark(passed):
    return "✅" if passed else "❌"

def check_python():
    """Check Python version"""
    print("\n[1/6] Checking Python...")
    version = sys.version_info
    passed = version.major == 3 and version.minor >= 9
    print(f"  {check_mark(passed)} Python {version.major}.{version.minor}.{version.micro}")
    if not passed:
        print("  ⚠️  Need Python 3.9+")
    return passed

def check_venv():
    """Check if running in virtual environment"""
    print("\n[2/6] Checking Virtual Environment...")
    in_venv = hasattr(sys, 'real_prefix') or (
        hasattr(sys, 'base_prefix') and sys.base_prefix != sys.prefix
    )
    print(f"  {check_mark(in_venv)} Virtual environment active: {in_venv}")
    if not in_venv:
        print("  ⚠️  Run: source venv/bin/activate")
    return in_venv

def check_boto3():
    """Check boto3 installed"""
    print("\n[3/6] Checking boto3...")
    try:
        import boto3
        version = boto3.__version__
        print(f"  ✅ boto3 {version} installed")
        return True
    except ImportError:
        print("  ❌ boto3 not installed")
        print("  ⚠️  Run: pip install boto3")
        return False

def check_aws_cli():
    """Check AWS CLI installed"""
    print("\n[4/6] Checking AWS CLI...")
    try:
        result = subprocess.run(
            ['aws', '--version'],
            capture_output=True,
            text=True,
            timeout=5
        )
        if result.returncode == 0:
            version = result.stdout.strip() or result.stderr.strip()
            print(f"  ✅ {version}")
            return True
        else:
            print("  ❌ AWS CLI not working properly")
            return False
    except FileNotFoundError:
        print("  ❌ AWS CLI not installed")
        print("  ⚠️  See INSTALL_GUIDE.md for installation instructions")
        return False
    except Exception as e:
        print(f"  ❌ Error checking AWS CLI: {e}")
        return False

def check_aws_credentials():
    """Check AWS credentials configured"""
    print("\n[5/6] Checking AWS Credentials...")
    try:
        result = subprocess.run(
            ['aws', 'sts', 'get-caller-identity'],
            capture_output=True,
            text=True,
            timeout=10
        )
        if result.returncode == 0:
            import json
            identity = json.loads(result.stdout)
            print(f"  ✅ AWS Account: {identity['Account']}")
            print(f"  ✅ User/Role: {identity['Arn'].split('/')[-1]}")
            return True
        else:
            print("  ❌ AWS credentials not configured or invalid")
            print("  ⚠️  Run: aws configure")
            return False
    except FileNotFoundError:
        print("  ❌ AWS CLI not found")
        return False
    except Exception as e:
        print(f"  ❌ Error: {e}")
        print("  ⚠️  Run: aws configure")
        return False

def check_env_vars():
    """Check required environment variables"""
    print("\n[6/6] Checking Environment Variables...")
    
    bucket = os.environ.get('DRIFT_ANALYZER_BUCKET')
    region = os.environ.get('AWS_REGION')
    
    if bucket:
        print(f"  ✅ DRIFT_ANALYZER_BUCKET={bucket}")
    else:
        print(f"  ⚠️  DRIFT_ANALYZER_BUCKET not set")
        print(f"     export DRIFT_ANALYZER_BUCKET=drift-test-$(date +%s)")
    
    if region:
        print(f"  ✅ AWS_REGION={region}")
    else:
        print(f"  ⚠️  AWS_REGION not set (will use default)")
        print(f"     export AWS_REGION=us-east-1")
    
    return bool(bucket and region)

def main():
    print("=" * 80)
    print("Environment Check - AWS State Collector")
    print("=" * 80)
    
    checks = [
        check_python(),
        check_venv(),
        check_boto3(),
        check_aws_cli(),
        check_aws_credentials(),
        check_env_vars()
    ]
    
    passed = sum(checks)
    total = len(checks)
    
    print("\n" + "=" * 80)
    print(f"Results: {passed}/{total} checks passed")
    print("=" * 80)
    
    if passed == total:
        print("\n✅ All checks passed! You're ready to go!")
        print("\nNext step:")
        print("  cd lambda/aws_state_collector")
        print("  python test_collector.py")
    else:
        print("\n❌ Some checks failed. Please fix the issues above.")
        print("\nSee INSTALL_GUIDE.md for detailed instructions.")
        sys.exit(1)

if __name__ == '__main__':
    main()
