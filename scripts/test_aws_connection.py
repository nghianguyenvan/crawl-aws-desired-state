#!/usr/bin/env python3
"""
Test AWS Connection
Kiểm tra kết nối với AWS services: S3, Bedrock, EC2
"""

import boto3
import json
import sys
from botocore.exceptions import ClientError, NoCredentialsError


def test_aws_credentials():
    """Test AWS credentials"""
    print("🔐 Testing AWS credentials...")
    try:
        sts = boto3.client('sts')
        identity = sts.get_caller_identity()
        print(f"  ✓ Account ID: {identity['Account']}")
        print(f"  ✓ User ARN: {identity['Arn']}")
        return True
    except NoCredentialsError:
        print("  ✗ No AWS credentials found")
        print("    Run: aws configure")
        return False
    except Exception as e:
        print(f"  ✗ Error: {str(e)}")
        return False


def test_s3_access():
    """Test S3 access"""
    print("\n📦 Testing S3 access...")
    try:
        s3 = boto3.client('s3')
        response = s3.list_buckets()
        bucket_count = len(response['Buckets'])
        print(f"  ✓ Successfully listed {bucket_count} buckets")
        
        # Show first 5 buckets
        if bucket_count > 0:
            print("  Sample buckets:")
            for bucket in response['Buckets'][:5]:
                print(f"    - {bucket['Name']}")
        
        return True
    except Exception as e:
        print(f"  ✗ Error: {str(e)}")
        return False


def test_ec2_access():
    """Test EC2 access"""
    print("\n🖥️  Testing EC2 access...")
    try:
        ec2 = boto3.client('ec2')
        response = ec2.describe_instances(MaxResults=10)
        
        instance_count = sum(
            len(r['Instances']) 
            for r in response['Reservations']
        )
        print(f"  ✓ Found {instance_count} EC2 instances")
        return True
    except Exception as e:
        print(f"  ✗ Error: {str(e)}")
        return False


def test_bedrock_access():
    """Test Amazon Bedrock access"""
    print("\n🤖 Testing Amazon Bedrock access...")
    try:
        bedrock = boto3.client('bedrock', region_name='us-east-1')
        
        # List foundation models
        response = bedrock.list_foundation_models()
        models = response.get('modelSummaries', [])
        
        # Check for Claude and Titan models
        claude_models = [m for m in models if 'claude' in m['modelId'].lower()]
        titan_models = [m for m in models if 'titan' in m['modelId'].lower()]
        
        if claude_models:
            print(f"  ✓ Claude models available: {len(claude_models)}")
            print(f"    Sample: {claude_models[0]['modelId']}")
        else:
            print("  ⚠️  No Claude models found")
        
        if titan_models:
            print(f"  ✓ Titan models available: {len(titan_models)}")
            print(f"    Sample: {titan_models[0]['modelId']}")
        else:
            print("  ⚠️  No Titan models found")
        
        return len(claude_models) > 0 and len(titan_models) > 0
        
    except ClientError as e:
        error_code = e.response['Error']['Code']
        if error_code == 'AccessDeniedException':
            print("  ⚠️  No access to Bedrock (cần enable trong AWS Console)")
            print("     Vào: https://console.aws.amazon.com/bedrock/")
            print("     Click 'Get started' và enable model access")
            return False
        else:
            print(f"  ✗ Error: {str(e)}")
            return False
    except Exception as e:
        print(f"  ✗ Error: {str(e)}")
        return False


def test_bedrock_runtime():
    """Test Bedrock Runtime với embedding model"""
    print("\n🔬 Testing Bedrock Runtime (Titan Embeddings)...")
    try:
        bedrock_runtime = boto3.client('bedrock-runtime', region_name='us-east-1')
        
        # Test Titan Embeddings
        model_id = "amazon.titan-embed-text-v1"
        test_text = "Hello, this is a test for IaC drift detection"
        
        response = bedrock_runtime.invoke_model(
            modelId=model_id,
            contentType='application/json',
            accept='application/json',
            body=json.dumps({
                "inputText": test_text
            })
        )
        
        response_body = json.loads(response['body'].read())
        embedding = response_body.get('embedding', [])
        
        if embedding:
            print(f"  ✓ Successfully created embedding (dimension: {len(embedding)})")
            return True
        else:
            print("  ✗ No embedding returned")
            return False
            
    except ClientError as e:
        error_code = e.response['Error']['Code']
        if error_code == 'AccessDeniedException':
            print("  ⚠️  Bedrock model chưa được enable")
            print("     Enable tại: https://console.aws.amazon.com/bedrock/")
            return False
        else:
            print(f"  ✗ Error: {str(e)}")
            return False
    except Exception as e:
        print(f"  ✗ Error: {str(e)}")
        return False


def test_iam_access():
    """Test IAM read access"""
    print("\n👤 Testing IAM access...")
    try:
        iam = boto3.client('iam')
        response = iam.list_roles(MaxItems=5)
        role_count = len(response['Roles'])
        print(f"  ✓ Successfully listed {role_count} IAM roles")
        return True
    except Exception as e:
        print(f"  ✗ Error: {str(e)}")
        return False


def main():
    print("=" * 70)
    print("🧪 AWS Connection Test - LLM-Based IaC Drift Analyzer")
    print("=" * 70)
    
    tests = [
        ('AWS Credentials', test_aws_credentials),
        ('S3 Access', test_s3_access),
        ('EC2 Access', test_ec2_access),
        ('IAM Access', test_iam_access),
        ('Bedrock Access', test_bedrock_access),
        ('Bedrock Runtime', test_bedrock_runtime),
    ]
    
    results = []
    for test_name, test_func in tests:
        try:
            result = test_func()
            results.append((test_name, result))
        except KeyboardInterrupt:
            print("\n\n⚠️  Test interrupted by user")
            sys.exit(1)
        except Exception as e:
            print(f"  ✗ Unexpected error: {str(e)}")
            results.append((test_name, False))
    
    # Summary
    print("\n" + "=" * 70)
    print("📊 Test Summary:")
    print("=" * 70)
    
    for test_name, result in results:
        status = "✓ PASS" if result else "✗ FAIL"
        print(f"  {status:10s} {test_name}")
    
    passed = sum(1 for _, r in results if r)
    total = len(results)
    
    print("\n" + "=" * 70)
    if passed == total:
        print(f"✅ All tests passed! ({passed}/{total})")
        print("\n🎉 Bạn có thể bắt đầu sử dụng AWS services!")
        return 0
    else:
        print(f"⚠️  Some tests failed: {passed}/{total} passed")
        print("\n📖 Kiểm tra lại AWS credentials và permissions")
        print("   Xem SETUP.md để biết thêm chi tiết")
        return 1


if __name__ == '__main__':
    sys.exit(main())
