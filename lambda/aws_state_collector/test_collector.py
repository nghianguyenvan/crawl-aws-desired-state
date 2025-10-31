#!/usr/bin/env python3
"""
Test script for AWS State Collector Lambda
Chạy local để test thu thập AWS resources
"""

import os
import sys

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from handler import (
    collect_ec2_instances,
    collect_s3_buckets,
    collect_rds_instances,
    collect_vpc_resources,
    collect_iam_resources,
    collect_lambda_functions,
    collect_load_balancers,
    upload_to_s3_jsonl
)

def test_collect():
    """Test thu thập từng loại resource"""
    print("=" * 80)
    print("Testing AWS State Collector")
    print("=" * 80)
    
    # Test EC2
    print("\n[1/7] Testing EC2 collection...")
    try:
        ec2_data = collect_ec2_instances()
        print(f"✓ Collected {len(ec2_data)} EC2 instances")
        if ec2_data:
            print(f"  Sample: {ec2_data[0].get('InstanceId', 'N/A')}")
    except Exception as e:
        print(f"✗ Error: {str(e)}")
    
    # Test S3
    print("\n[2/7] Testing S3 collection...")
    try:
        s3_data = collect_s3_buckets()
        print(f"✓ Collected {len(s3_data)} S3 buckets")
        if s3_data:
            print(f"  Sample: {s3_data[0].get('BucketName', 'N/A')}")
    except Exception as e:
        print(f"✗ Error: {str(e)}")
    
    # Test RDS
    print("\n[3/7] Testing RDS collection...")
    try:
        rds_data = collect_rds_instances()
        print(f"✓ Collected {len(rds_data)} RDS instances")
        if rds_data:
            print(f"  Sample: {rds_data[0].get('DBInstanceIdentifier', 'N/A')}")
    except Exception as e:
        print(f"✗ Error: {str(e)}")
    
    # Test VPC
    print("\n[4/7] Testing VPC collection...")
    try:
        vpc_data = collect_vpc_resources()
        print(f"✓ Collected {len(vpc_data)} VPC resources")
        if vpc_data:
            types = {}
            for item in vpc_data:
                rt = item.get('_metadata', {}).get('resource_type', 'unknown')
                types[rt] = types.get(rt, 0) + 1
            print(f"  Types: {types}")
    except Exception as e:
        print(f"✗ Error: {str(e)}")
    
    # Test IAM
    print("\n[5/7] Testing IAM collection...")
    try:
        iam_data = collect_iam_resources()
        print(f"✓ Collected {len(iam_data)} IAM resources")
        if iam_data:
            types = {}
            for item in iam_data:
                rt = item.get('_metadata', {}).get('resource_type', 'unknown')
                types[rt] = types.get(rt, 0) + 1
            print(f"  Types: {types}")
    except Exception as e:
        print(f"✗ Error: {str(e)}")
    
    # Test Lambda
    print("\n[6/7] Testing Lambda collection...")
    try:
        lambda_data = collect_lambda_functions()
        print(f"✓ Collected {len(lambda_data)} Lambda functions")
        if lambda_data:
            print(f"  Sample: {lambda_data[0].get('FunctionName', 'N/A')}")
    except Exception as e:
        print(f"✗ Error: {str(e)}")
    
    # Test Load Balancers
    print("\n[7/7] Testing Load Balancer collection...")
    try:
        elb_data = collect_load_balancers()
        print(f"✓ Collected {len(elb_data)} Load Balancers")
        if elb_data:
            print(f"  Sample: {elb_data[0].get('LoadBalancerName', 'N/A')}")
    except Exception as e:
        print(f"✗ Error: {str(e)}")
    
    print("\n" + "=" * 80)
    print("Testing completed!")
    print("=" * 80)


def test_jsonl_split():
    """Test JSONL splitting logic"""
    print("\n[JSONL Split Test]")
    print("Creating large dummy data to test splitting...")
    
    # Create dummy data that will exceed 50k chars
    dummy_resources = []
    for i in range(100):
        dummy_resources.append({
            'id': f'resource-{i}',
            'data': 'x' * 1000,  # 1000 chars per resource
            '_metadata': {'resource_type': 'test', 'index': i}
        })
    
    try:
        file_count = upload_to_s3_jsonl(
            dummy_resources,
            'test/jsonl_split_test'
        )
        print(f"✓ Created {file_count} JSONL files")
        print(f"  Total resources: {len(dummy_resources)}")
        print(f"  Approx size per resource: 1KB")
        print(f"  Expected files: ~2 (50K limit per file)")
    except Exception as e:
        print(f"✗ Error: {str(e)}")


if __name__ == '__main__':
    import argparse
    
    parser = argparse.ArgumentParser(description='Test AWS State Collector')
    parser.add_argument('--test-split', action='store_true',
                        help='Test JSONL splitting logic')
    parser.add_argument('--no-upload', action='store_true',
                        help='Skip uploading to S3')
    
    args = parser.parse_args()
    
    # Check AWS credentials
    try:
        import boto3
        sts = boto3.client('sts')
        identity = sts.get_caller_identity()
        print(f"\nAWS Account: {identity['Account']}")
        print(f"User/Role: {identity['Arn']}")
    except Exception as e:
        print(f"\n⚠ Warning: Cannot get AWS identity: {str(e)}")
        print("Make sure AWS credentials are configured!")
        sys.exit(1)
    
    # Check S3 bucket
    bucket = os.environ.get('DRIFT_ANALYZER_BUCKET')
    if not bucket:
        print("\n⚠ Warning: DRIFT_ANALYZER_BUCKET not set!")
        print("Set it with: export DRIFT_ANALYZER_BUCKET=your-bucket-name")
        sys.exit(1)
    print(f"S3 Bucket: {bucket}\n")
    
    # Run tests
    if args.test_split:
        test_jsonl_split()
    else:
        test_collect()
