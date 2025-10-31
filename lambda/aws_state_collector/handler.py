"""
AWS State Collector Lambda
Thu thập thông tin về tất cả AWS resources và lưu vào S3
Format: JSONL (JSON Lines) với tối đa 50k ký tự mỗi file
"""

import boto3
import json
import os
import logging
from datetime import datetime
from typing import Dict, List, Any
from decimal import Decimal

# Setup logging
logger = logging.getLogger()
logger.setLevel(os.environ.get('LOG_LEVEL', 'INFO'))

# AWS clients
s3_client = boto3.client('s3')
ec2_client = boto3.client('ec2')
s3_resource = boto3.client('s3')
rds_client = boto3.client('rds')
iam_client = boto3.client('iam')
lambda_client = boto3.client('lambda')
elbv2_client = boto3.client('elbv2')
cloudfront_client = boto3.client('cloudfront')
dynamodb_client = boto3.client('dynamodb')
elasticache_client = boto3.client('elasticache')

# Configuration from environment variables
BUCKET_NAME = os.environ.get('DRIFT_ANALYZER_BUCKET', 'drift-analyzer-data')
AWS_REGION = os.environ.get('AWS_REGION', 'us-east-1')
MAX_FILE_SIZE = 50000  # 50k characters per file



def lambda_handler(event, context):
    """
    Main Lambda handler
    """
    logger.info("Starting AWS state collection...")
    
    try:
        date_prefix = datetime.now().strftime('%Y-%m-%d')
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        
        results = {
            'timestamp': timestamp,
            'date': date_prefix,
            'resources_collected': {}
        }
        
        # Collect EC2 instances
        logger.info("Collecting EC2 instances...")
        ec2_data = collect_ec2_instances()
        file_count = upload_to_s3_jsonl(ec2_data, f'desired-state/{date_prefix}/ec2_instances/{timestamp}')
        results['resources_collected']['ec2_instances'] = {
            'count': len(ec2_data),
            'files': file_count
        }
        
        # Collect S3 buckets
        logger.info("Collecting S3 buckets...")
        s3_data = collect_s3_buckets()
        file_count = upload_to_s3_jsonl(s3_data, f'desired-state/{date_prefix}/s3_buckets/{timestamp}')
        results['resources_collected']['s3_buckets'] = {
            'count': len(s3_data),
            'files': file_count
        }
        
        # Collect RDS instances
        logger.info("Collecting RDS instances...")
        rds_data = collect_rds_instances()
        file_count = upload_to_s3_jsonl(rds_data, f'desired-state/{date_prefix}/rds_instances/{timestamp}')
        results['resources_collected']['rds_instances'] = {
            'count': len(rds_data),
            'files': file_count
        }
        
        # Collect VPC resources
        logger.info("Collecting VPC resources...")
        vpc_data = collect_vpc_resources()
        file_count = upload_to_s3_jsonl(vpc_data, f'desired-state/{date_prefix}/vpc_resources/{timestamp}')
        results['resources_collected']['vpc_resources'] = {
            'count': len(vpc_data),
            'files': file_count
        }
        
        # Collect IAM resources
        logger.info("Collecting IAM resources...")
        iam_data = collect_iam_resources()
        file_count = upload_to_s3_jsonl(iam_data, f'desired-state/{date_prefix}/iam_resources/{timestamp}')
        results['resources_collected']['iam_resources'] = {
            'count': len(iam_data),
            'files': file_count
        }
        
        # Collect Lambda functions
        logger.info("Collecting Lambda functions...")
        lambda_data = collect_lambda_functions()
        file_count = upload_to_s3_jsonl(lambda_data, f'desired-state/{date_prefix}/lambda_functions/{timestamp}')
        results['resources_collected']['lambda_functions'] = {
            'count': len(lambda_data),
            'files': file_count
        }
        
        # Collect Load Balancers
        logger.info("Collecting Load Balancers...")
        elb_data = collect_load_balancers()
        file_count = upload_to_s3_jsonl(elb_data, f'desired-state/{date_prefix}/load_balancers/{timestamp}')
        results['resources_collected']['load_balancers'] = {
            'count': len(elb_data),
            'files': file_count
        }
        
        logger.info(f"Collection completed: {results}")
        
        return {
            'statusCode': 200,
            'body': json.dumps(results, default=str)
        }
        
    except Exception as e:
        logger.error(f"Error during state collection: {str(e)}", exc_info=True)
        return {
            'statusCode': 500,
            'body': json.dumps({'error': str(e)})
        }


def json_serializer(obj):
    """Custom JSON serializer for objects not serializable by default"""
    if isinstance(obj, datetime):
        return obj.isoformat()
    if isinstance(obj, Decimal):
        return float(obj)
    if isinstance(obj, bytes):
        return obj.decode('utf-8', errors='ignore')
    return str(obj)


def upload_to_s3_jsonl(resources: List[Dict[str, Any]], prefix: str) -> int:
    """
    Upload resources to S3 in JSONL format with file splitting at 50k characters
    Returns: number of files created
    """
    if not resources:
        logger.warning(f"No resources to upload for prefix: {prefix}")
        return 0
    
    file_count = 0
    current_content = []
    current_size = 0
    
    for resource in resources:
        # Serialize resource to JSON line
        json_line = json.dumps(resource, default=json_serializer, ensure_ascii=False) + '\n'
        line_size = len(json_line)
        
        # Check if adding this line would exceed the limit
        if current_size + line_size > MAX_FILE_SIZE and current_content:
            # Upload current batch
            file_count += 1
            _upload_batch(current_content, prefix, file_count)
            current_content = []
            current_size = 0
        
        # Add line to current batch
        current_content.append(json_line)
        current_size += line_size
    
    # Upload remaining content
    if current_content:
        file_count += 1
        _upload_batch(current_content, prefix, file_count)
    
    logger.info(f"Uploaded {len(resources)} resources in {file_count} JSONL file(s) to {prefix}")
    return file_count


def _upload_batch(content_lines: List[str], prefix: str, batch_number: int):
    """Helper function to upload a batch of JSONL content to S3"""
    content = ''.join(content_lines)
    key = f'{prefix}_part_{batch_number:03d}.jsonl'
    
    s3_client.put_object(
        Bucket=BUCKET_NAME,
        Key=key,
        Body=content.encode('utf-8'),
        ContentType='application/x-ndjson',
        Metadata={
            'format': 'jsonl',
            'lines': str(len(content_lines)),
            'size_bytes': str(len(content.encode('utf-8')))
        }
    )
    logger.info(f"Uploaded {key} ({len(content_lines)} lines, {len(content)} chars)")


def collect_ec2_instances() -> List[Dict[str, Any]]:
    """
    Thu thập TẤT CẢ thông tin EC2 instances - không bỏ sót field nào
    Lấy toàn bộ response từ AWS API
    """
    instances = []
    
    try:
        paginator = ec2_client.get_paginator('describe_instances')
        for page in paginator.paginate():
            for reservation in page['Reservations']:
                for instance in reservation['Instances']:
                    # Lấy TOÀN BỘ instance data từ AWS API
                    instance_data = dict(instance)
                    
                    # Convert datetime objects to ISO format strings
                    if 'LaunchTime' in instance_data:
                        instance_data['LaunchTime'] = instance_data['LaunchTime'].isoformat()
                    
                    # Add metadata
                    instance_data['_metadata'] = {
                        'resource_type': 'ec2_instance',
                        'collected_at': datetime.now().isoformat(),
                        'reservation_id': reservation.get('ReservationId'),
                        'reservation_owner_id': reservation.get('OwnerId')
                    }
                    
                    # Get additional instance details
                    try:
                        # Get instance attribute: userData
                        user_data_response = ec2_client.describe_instance_attribute(
                            InstanceId=instance['InstanceId'],
                            Attribute='userData'
                        )
                        instance_data['UserDataAttribute'] = user_data_response.get('UserData')
                    except:
                        pass
                    
                    try:
                        # Get instance attribute: sourceDestCheck
                        src_dst_response = ec2_client.describe_instance_attribute(
                            InstanceId=instance['InstanceId'],
                            Attribute='sourceDestCheck'
                        )
                        instance_data['SourceDestCheckAttribute'] = src_dst_response.get('SourceDestCheck')
                    except:
                        pass
                    
                    try:
                        # Get instance status
                        status_response = ec2_client.describe_instance_status(
                            InstanceIds=[instance['InstanceId']],
                            IncludeAllInstances=True
                        )
                        if status_response.get('InstanceStatuses'):
                            instance_data['InstanceStatus'] = status_response['InstanceStatuses'][0]
                    except:
                        pass
                    
                    instances.append(instance_data)
                    
    except Exception as e:
        logger.error(f"Error collecting EC2 instances: {str(e)}", exc_info=True)
    
    logger.info(f"Collected {len(instances)} EC2 instances")
    return instances


def collect_s3_buckets() -> List[Dict[str, Any]]:
    """
    Thu thập TẤT CẢ thông tin S3 buckets
    Lấy toàn bộ configurations có thể
    """
    buckets = []
    
    try:
        response = s3_resource.list_buckets()
        for bucket in response['Buckets']:
            bucket_name = bucket['Name']
            bucket_info = {
                'BucketName': bucket_name,
                'CreationDate': bucket['CreationDate'].isoformat(),
                '_metadata': {
                    'resource_type': 's3_bucket',
                    'collected_at': datetime.now().isoformat()
                }
            }
            
            # Get bucket location
            try:
                location = s3_resource.get_bucket_location(Bucket=bucket_name)
                bucket_info['Location'] = location
            except Exception as e:
                logger.debug(f"Cannot get location for {bucket_name}: {str(e)}")
            
            # Get bucket encryption
            try:
                encryption = s3_resource.get_bucket_encryption(Bucket=bucket_name)
                bucket_info['Encryption'] = encryption
            except Exception as e:
                logger.debug(f"Cannot get encryption for {bucket_name}: {str(e)}")
            
            # Get bucket versioning
            try:
                versioning = s3_resource.get_bucket_versioning(Bucket=bucket_name)
                bucket_info['Versioning'] = versioning
            except Exception as e:
                logger.debug(f"Cannot get versioning for {bucket_name}: {str(e)}")
            
            # Get bucket policy
            try:
                policy = s3_resource.get_bucket_policy(Bucket=bucket_name)
                bucket_info['Policy'] = policy
            except Exception as e:
                logger.debug(f"Cannot get policy for {bucket_name}: {str(e)}")
            
            # Get bucket ACL
            try:
                acl = s3_resource.get_bucket_acl(Bucket=bucket_name)
                bucket_info['Acl'] = acl
            except Exception as e:
                logger.debug(f"Cannot get ACL for {bucket_name}: {str(e)}")
            
            # Get bucket tags
            try:
                tags_response = s3_resource.get_bucket_tagging(Bucket=bucket_name)
                bucket_info['Tags'] = tags_response
            except Exception as e:
                logger.debug(f"Cannot get tags for {bucket_name}: {str(e)}")
            
            # Get bucket lifecycle
            try:
                lifecycle = s3_resource.get_bucket_lifecycle_configuration(Bucket=bucket_name)
                bucket_info['LifecycleConfiguration'] = lifecycle
            except Exception as e:
                logger.debug(f"Cannot get lifecycle for {bucket_name}: {str(e)}")
            
            # Get bucket logging
            try:
                logging_config = s3_resource.get_bucket_logging(Bucket=bucket_name)
                bucket_info['Logging'] = logging_config
            except Exception as e:
                logger.debug(f"Cannot get logging for {bucket_name}: {str(e)}")
            
            # Get bucket replication
            try:
                replication = s3_resource.get_bucket_replication(Bucket=bucket_name)
                bucket_info['Replication'] = replication
            except Exception as e:
                logger.debug(f"Cannot get replication for {bucket_name}: {str(e)}")
            
            # Get bucket notification
            try:
                notification = s3_resource.get_bucket_notification_configuration(Bucket=bucket_name)
                bucket_info['NotificationConfiguration'] = notification
            except Exception as e:
                logger.debug(f"Cannot get notification for {bucket_name}: {str(e)}")
            
            # Get bucket website
            try:
                website = s3_resource.get_bucket_website(Bucket=bucket_name)
                bucket_info['Website'] = website
            except Exception as e:
                logger.debug(f"Cannot get website for {bucket_name}: {str(e)}")
            
            # Get bucket cors
            try:
                cors = s3_resource.get_bucket_cors(Bucket=bucket_name)
                bucket_info['Cors'] = cors
            except Exception as e:
                logger.debug(f"Cannot get CORS for {bucket_name}: {str(e)}")
            
            # Get public access block
            try:
                public_access = s3_resource.get_public_access_block(Bucket=bucket_name)
                bucket_info['PublicAccessBlock'] = public_access
            except Exception as e:
                logger.debug(f"Cannot get public access block for {bucket_name}: {str(e)}")
            
            buckets.append(bucket_info)
            
    except Exception as e:
        logger.error(f"Error collecting S3 buckets: {str(e)}", exc_info=True)
    
    logger.info(f"Collected {len(buckets)} S3 buckets")
    return buckets


def collect_rds_instances() -> List[Dict[str, Any]]:
    """
    Thu thập TẤT CẢ thông tin RDS instances
    Lấy toàn bộ DB instance data
    """
    instances = []
    
    try:
        paginator = rds_client.get_paginator('describe_db_instances')
        for page in paginator.paginate():
            for db in page['DBInstances']:
                # Lấy TOÀN BỘ DB instance data
                db_data = dict(db)
                
                # Convert datetime objects
                if 'InstanceCreateTime' in db_data:
                    db_data['InstanceCreateTime'] = db_data['InstanceCreateTime'].isoformat()
                if 'LatestRestorableTime' in db_data:
                    db_data['LatestRestorableTime'] = db_data['LatestRestorableTime'].isoformat()
                
                # Add metadata
                db_data['_metadata'] = {
                    'resource_type': 'rds_instance',
                    'collected_at': datetime.now().isoformat()
                }
                
                # Get DB snapshots for this instance
                try:
                    snapshots = rds_client.describe_db_snapshots(
                        DBInstanceIdentifier=db['DBInstanceIdentifier']
                    )
                    db_data['Snapshots'] = snapshots.get('DBSnapshots', [])
                except Exception as e:
                    logger.debug(f"Cannot get snapshots for {db['DBInstanceIdentifier']}: {str(e)}")
                
                # Get DB parameter groups
                try:
                    param_groups = rds_client.describe_db_parameters(
                        DBParameterGroupName=db.get('DBParameterGroups', [{}])[0].get('DBParameterGroupName', '')
                    )
                    db_data['Parameters'] = param_groups.get('Parameters', [])
                except Exception as e:
                    logger.debug(f"Cannot get parameters for {db['DBInstanceIdentifier']}: {str(e)}")
                
                # Get DB option groups
                try:
                    if db.get('OptionGroupMemberships'):
                        option_group_name = db['OptionGroupMemberships'][0].get('OptionGroupName')
                        option_groups = rds_client.describe_option_groups(
                            OptionGroupName=option_group_name
                        )
                        db_data['OptionGroups'] = option_groups.get('OptionGroupsList', [])
                except Exception as e:
                    logger.debug(f"Cannot get option groups for {db['DBInstanceIdentifier']}: {str(e)}")
                
                instances.append(db_data)
                
    except Exception as e:
        logger.error(f"Error collecting RDS instances: {str(e)}", exc_info=True)
    
    logger.info(f"Collected {len(instances)} RDS instances")
    return instances


def collect_vpc_resources() -> List[Dict[str, Any]]:
    """
    Thu thập TẤT CẢ thông tin VPC resources
    Return flat list thay vì nested dict để dễ xử lý JSONL
    """
    resources = []
    
    try:
        # VPCs
        vpcs = ec2_client.describe_vpcs()
        for vpc in vpcs['Vpcs']:
            vpc_data = dict(vpc)
            vpc_data['_metadata'] = {
                'resource_type': 'vpc',
                'collected_at': datetime.now().isoformat()
            }
            resources.append(vpc_data)
        
        # Subnets
        subnets = ec2_client.describe_subnets()
        for subnet in subnets['Subnets']:
            subnet_data = dict(subnet)
            subnet_data['_metadata'] = {
                'resource_type': 'subnet',
                'collected_at': datetime.now().isoformat()
            }
            resources.append(subnet_data)
        
        # Security Groups
        security_groups = ec2_client.describe_security_groups()
        for sg in security_groups['SecurityGroups']:
            sg_data = dict(sg)
            sg_data['_metadata'] = {
                'resource_type': 'security_group',
                'collected_at': datetime.now().isoformat()
            }
            resources.append(sg_data)
        
        # Route Tables
        route_tables = ec2_client.describe_route_tables()
        for rt in route_tables['RouteTables']:
            rt_data = dict(rt)
            rt_data['_metadata'] = {
                'resource_type': 'route_table',
                'collected_at': datetime.now().isoformat()
            }
            resources.append(rt_data)
        
        # Network ACLs
        nacls = ec2_client.describe_network_acls()
        for nacl in nacls['NetworkAcls']:
            nacl_data = dict(nacl)
            nacl_data['_metadata'] = {
                'resource_type': 'network_acl',
                'collected_at': datetime.now().isoformat()
            }
            resources.append(nacl_data)
        
        # Internet Gateways
        igws = ec2_client.describe_internet_gateways()
        for igw in igws['InternetGateways']:
            igw_data = dict(igw)
            igw_data['_metadata'] = {
                'resource_type': 'internet_gateway',
                'collected_at': datetime.now().isoformat()
            }
            resources.append(igw_data)
        
        # NAT Gateways
        nat_gws = ec2_client.describe_nat_gateways()
        for nat_gw in nat_gws['NatGateways']:
            nat_gw_data = dict(nat_gw)
            if 'CreateTime' in nat_gw_data:
                nat_gw_data['CreateTime'] = nat_gw_data['CreateTime'].isoformat()
            nat_gw_data['_metadata'] = {
                'resource_type': 'nat_gateway',
                'collected_at': datetime.now().isoformat()
            }
            resources.append(nat_gw_data)
        
        # VPC Endpoints
        vpc_endpoints = ec2_client.describe_vpc_endpoints()
        for endpoint in vpc_endpoints['VpcEndpoints']:
            endpoint_data = dict(endpoint)
            if 'CreationTimestamp' in endpoint_data:
                endpoint_data['CreationTimestamp'] = endpoint_data['CreationTimestamp'].isoformat()
            endpoint_data['_metadata'] = {
                'resource_type': 'vpc_endpoint',
                'collected_at': datetime.now().isoformat()
            }
            resources.append(endpoint_data)
        
    except Exception as e:
        logger.error(f"Error collecting VPC resources: {str(e)}", exc_info=True)
    
    logger.info(f"Collected {len(resources)} VPC resources")
    return resources


def collect_iam_resources() -> List[Dict[str, Any]]:
    """
    Thu thập TẤT CẢ thông tin IAM resources
    Return flat list
    """
    resources = []
    
    try:
        # Roles
        paginator = iam_client.get_paginator('list_roles')
        for page in paginator.paginate():
            for role in page['Roles']:
                role_data = dict(role)
                
                # Convert datetime
                if 'CreateDate' in role_data:
                    role_data['CreateDate'] = role_data['CreateDate'].isoformat()
                
                role_name = role['RoleName']
                
                # Get attached policies
                try:
                    attached_policies = iam_client.list_attached_role_policies(
                        RoleName=role_name
                    )
                    role_data['AttachedPolicies'] = attached_policies.get('AttachedPolicies', [])
                except Exception as e:
                    logger.debug(f"Cannot get attached policies for role {role_name}: {str(e)}")
                
                # Get inline policies
                try:
                    inline_policies = iam_client.list_role_policies(RoleName=role_name)
                    role_data['InlinePolicies'] = inline_policies.get('PolicyNames', [])
                except Exception as e:
                    logger.debug(f"Cannot get inline policies for role {role_name}: {str(e)}")
                
                role_data['_metadata'] = {
                    'resource_type': 'iam_role',
                    'collected_at': datetime.now().isoformat()
                }
                resources.append(role_data)
        
        # Users
        user_paginator = iam_client.get_paginator('list_users')
        for page in user_paginator.paginate():
            for user in page['Users']:
                user_data = dict(user)
                
                # Convert datetime
                if 'CreateDate' in user_data:
                    user_data['CreateDate'] = user_data['CreateDate'].isoformat()
                if 'PasswordLastUsed' in user_data:
                    user_data['PasswordLastUsed'] = user_data['PasswordLastUsed'].isoformat()
                
                user_name = user['UserName']
                
                # Get attached policies
                try:
                    attached_policies = iam_client.list_attached_user_policies(UserName=user_name)
                    user_data['AttachedPolicies'] = attached_policies.get('AttachedPolicies', [])
                except Exception as e:
                    logger.debug(f"Cannot get attached policies for user {user_name}: {str(e)}")
                
                # Get groups
                try:
                    groups = iam_client.list_groups_for_user(UserName=user_name)
                    user_data['Groups'] = groups.get('Groups', [])
                except Exception as e:
                    logger.debug(f"Cannot get groups for user {user_name}: {str(e)}")
                
                user_data['_metadata'] = {
                    'resource_type': 'iam_user',
                    'collected_at': datetime.now().isoformat()
                }
                resources.append(user_data)
        
        # Policies
        policy_paginator = iam_client.get_paginator('list_policies')
        for page in policy_paginator.paginate(Scope='Local'):  # Only customer managed policies
            for policy in page['Policies']:
                policy_data = dict(policy)
                
                # Convert datetime
                if 'CreateDate' in policy_data:
                    policy_data['CreateDate'] = policy_data['CreateDate'].isoformat()
                if 'UpdateDate' in policy_data:
                    policy_data['UpdateDate'] = policy_data['UpdateDate'].isoformat()
                
                # Get policy version document
                try:
                    policy_version = iam_client.get_policy_version(
                        PolicyArn=policy['Arn'],
                        VersionId=policy['DefaultVersionId']
                    )
                    policy_data['PolicyDocument'] = policy_version['PolicyVersion']['Document']
                except Exception as e:
                    logger.debug(f"Cannot get policy document for {policy['Arn']}: {str(e)}")
                
                policy_data['_metadata'] = {
                    'resource_type': 'iam_policy',
                    'collected_at': datetime.now().isoformat()
                }
                resources.append(policy_data)
                
    except Exception as e:
        logger.error(f"Error collecting IAM resources: {str(e)}", exc_info=True)
    
    logger.info(f"Collected {len(resources)} IAM resources")
    return resources


def collect_lambda_functions() -> List[Dict[str, Any]]:
    """Thu thập TẤT CẢ thông tin Lambda functions"""
    functions = []
    
    try:
        paginator = lambda_client.get_paginator('list_functions')
        for page in paginator.paginate():
            for func in page['Functions']:
                func_data = dict(func)
                
                # Convert datetime
                if 'LastModified' in func_data:
                    # LastModified is already a string in ISO format
                    pass
                
                func_name = func['FunctionName']
                
                # Get function configuration
                try:
                    config = lambda_client.get_function_configuration(FunctionName=func_name)
                    func_data['FullConfiguration'] = config
                except Exception as e:
                    logger.debug(f"Cannot get configuration for Lambda {func_name}: {str(e)}")
                
                # Get function policy
                try:
                    policy = lambda_client.get_policy(FunctionName=func_name)
                    func_data['Policy'] = json.loads(policy['Policy'])
                except Exception as e:
                    logger.debug(f"Cannot get policy for Lambda {func_name}: {str(e)}")
                
                # Get function tags
                try:
                    tags = lambda_client.list_tags(Resource=func['FunctionArn'])
                    func_data['Tags'] = tags.get('Tags', {})
                except Exception as e:
                    logger.debug(f"Cannot get tags for Lambda {func_name}: {str(e)}")
                
                func_data['_metadata'] = {
                    'resource_type': 'lambda_function',
                    'collected_at': datetime.now().isoformat()
                }
                functions.append(func_data)
                
    except Exception as e:
        logger.error(f"Error collecting Lambda functions: {str(e)}", exc_info=True)
    
    logger.info(f"Collected {len(functions)} Lambda functions")
    return functions


def collect_load_balancers() -> List[Dict[str, Any]]:
    """Thu thập TẤT CẢ thông tin Load Balancers (ALB/NLB)"""
    load_balancers = []
    
    try:
        paginator = elbv2_client.get_paginator('describe_load_balancers')
        for page in paginator.paginate():
            for lb in page['LoadBalancers']:
                lb_data = dict(lb)
                
                # Convert datetime
                if 'CreatedTime' in lb_data:
                    lb_data['CreatedTime'] = lb_data['CreatedTime'].isoformat()
                
                lb_arn = lb['LoadBalancerArn']
                
                # Get load balancer attributes
                try:
                    attributes = elbv2_client.describe_load_balancer_attributes(
                        LoadBalancerArn=lb_arn
                    )
                    lb_data['Attributes'] = attributes.get('Attributes', [])
                except Exception as e:
                    logger.debug(f"Cannot get attributes for LB {lb_arn}: {str(e)}")
                
                # Get target groups
                try:
                    target_groups = elbv2_client.describe_target_groups(
                        LoadBalancerArn=lb_arn
                    )
                    lb_data['TargetGroups'] = target_groups.get('TargetGroups', [])
                except Exception as e:
                    logger.debug(f"Cannot get target groups for LB {lb_arn}: {str(e)}")
                
                # Get listeners
                try:
                    listeners = elbv2_client.describe_listeners(
                        LoadBalancerArn=lb_arn
                    )
                    lb_data['Listeners'] = listeners.get('Listeners', [])
                except Exception as e:
                    logger.debug(f"Cannot get listeners for LB {lb_arn}: {str(e)}")
                
                # Get tags
                try:
                    tags = elbv2_client.describe_tags(ResourceArns=[lb_arn])
                    if tags.get('TagDescriptions'):
                        lb_data['Tags'] = tags['TagDescriptions'][0].get('Tags', [])
                except Exception as e:
                    logger.debug(f"Cannot get tags for LB {lb_arn}: {str(e)}")
                
                lb_data['_metadata'] = {
                    'resource_type': 'load_balancer',
                    'collected_at': datetime.now().isoformat()
                }
                load_balancers.append(lb_data)
                
    except Exception as e:
        logger.error(f"Error collecting Load Balancers: {str(e)}", exc_info=True)
    
    logger.info(f"Collected {len(load_balancers)} Load Balancers")
    return load_balancers


# For local testing
if __name__ == '__main__':
    # Mock event and context for local testing
    result = lambda_handler({}, None)
    print(json.dumps(result, indent=2, default=str))
