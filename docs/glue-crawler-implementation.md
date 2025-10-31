# AWS Glue Crawler Implementation Guide

## Overview

AWS Glue Crawler được sử dụng để tự động crawl và catalog desired state của AWS infrastructure, tạo schema trong Glue Data Catalog để dễ dàng query và phân tích.

## Architecture Workflow

```
┌─────────────────────────────────────────────────────────────────┐
│  EventBridge Schedule (Daily/Hourly)                            │
└────────────────┬────────────────────────────────────────────────┘
                 ↓
┌─────────────────────────────────────────────────────────────────┐
│  Lambda: AWS State Collector                                    │
│  - boto3 describe_* APIs for EC2, S3, RDS, VPC, IAM, etc.     │
│  - Extract full resource metadata, policies, tags              │
│  - Format: JSON or Parquet                                      │
└────────────────┬────────────────────────────────────────────────┘
                 ↓
┌─────────────────────────────────────────────────────────────────┐
│  S3 Bucket: s3://drift-analyzer-data/desired-state/            │
│  └─ YYYY-MM-DD/                                                 │
│     ├─ ec2_instances/                                           │
│     ├─ s3_buckets/                                              │
│     ├─ rds_instances/                                           │
│     ├─ vpc_resources/                                           │
│     └─ iam_resources/                                           │
└────────────────┬────────────────────────────────────────────────┘
                 ↓
┌─────────────────────────────────────────────────────────────────┐
│  AWS Glue Crawler: drift-analyzer-crawler                       │
│  - Trigger: EventBridge after Lambda completion                │
│  - Crawl S3 paths → Auto-detect schema                         │
│  - Create/Update Glue Data Catalog tables                      │
└────────────────┬────────────────────────────────────────────────┘
                 ↓
┌─────────────────────────────────────────────────────────────────┐
│  Glue Data Catalog                                              │
│  Database: drift_analyzer_db                                    │
│  Tables:                                                         │
│    - ec2_instances (instance_id, type, state, tags, sg, ...)   │
│    - s3_buckets (name, region, encryption, versioning, ...)    │
│    - rds_instances (db_id, engine, version, backup, ...)       │
│    - vpc_resources (vpc_id, subnets, route_tables, ...)        │
│    - iam_resources (role_name, policies, trust_policy, ...)    │
└────────────────┬────────────────────────────────────────────────┘
                 ↓
         ┌───────┴────────┐
         ↓                ↓
┌────────────────┐  ┌─────────────────────────────────────────┐
│ Athena Queries │  │ Lambda: Embedding Pipeline              │
│ - SQL filter   │  │ - Read from S3 or Athena results        │
│ - Aggregate    │  │ - Transform to JSON chunks              │
│ - Join tables  │  │ - LangChain + Titan Embeddings          │
└────────────────┘  │ - Store in OpenSearch Vector DB         │
                    └─────────────────────────────────────────┘
```

## Implementation Details

### 1. Lambda: AWS State Collector

**Purpose**: Extract current AWS infrastructure state using boto3.

**Script**: `lambda/aws_state_collector.py`

```python
import boto3
import json
from datetime import datetime
import os

s3_client = boto3.client('s3')
bucket_name = os.environ['DRIFT_BUCKET']

def lambda_handler(event, context):
    date_prefix = datetime.now().strftime('%Y-%m-%d')

    # Collect EC2 instances
    ec2_data = collect_ec2_instances()
    upload_to_s3(ec2_data, f'desired-state/{date_prefix}/ec2_instances/')

    # Collect S3 buckets
    s3_data = collect_s3_buckets()
    upload_to_s3(s3_data, f'desired-state/{date_prefix}/s3_buckets/')

    # Collect RDS instances
    rds_data = collect_rds_instances()
    upload_to_s3(rds_data, f'desired-state/{date_prefix}/rds_instances/')

    # Collect VPC resources
    vpc_data = collect_vpc_resources()
    upload_to_s3(vpc_data, f'desired-state/{date_prefix}/vpc_resources/')

    # Collect IAM resources
    iam_data = collect_iam_resources()
    upload_to_s3(iam_data, f'desired-state/{date_prefix}/iam_resources/')

    return {
        'statusCode': 200,
        'body': json.dumps('AWS state collection completed')
    }

def collect_ec2_instances():
    ec2 = boto3.client('ec2')
    instances = []

    paginator = ec2.get_paginator('describe_instances')
    for page in paginator.paginate():
        for reservation in page['Reservations']:
            for instance in reservation['Instances']:
                instances.append({
                    'instance_id': instance['InstanceId'],
                    'instance_type': instance['InstanceType'],
                    'state': instance['State']['Name'],
                    'availability_zone': instance['Placement']['AvailabilityZone'],
                    'vpc_id': instance.get('VpcId'),
                    'subnet_id': instance.get('SubnetId'),
                    'security_groups': [sg['GroupId'] for sg in instance.get('SecurityGroups', [])],
                    'tags': {tag['Key']: tag['Value'] for tag in instance.get('Tags', [])},
                    'iam_instance_profile': instance.get('IamInstanceProfile', {}).get('Arn'),
                    'public_ip': instance.get('PublicIpAddress'),
                    'private_ip': instance.get('PrivateIpAddress'),
                    'launch_time': instance['LaunchTime'].isoformat(),
                    'collected_at': datetime.now().isoformat()
                })

    return instances

def collect_s3_buckets():
    s3 = boto3.client('s3')
    buckets = []

    response = s3.list_buckets()
    for bucket in response['Buckets']:
        bucket_name = bucket['Name']

        # Get bucket location
        try:
            location = s3.get_bucket_location(Bucket=bucket_name)
            region = location['LocationConstraint'] or 'us-east-1'
        except:
            region = 'unknown'

        # Get bucket encryption
        try:
            encryption = s3.get_bucket_encryption(Bucket=bucket_name)
            encryption_config = encryption['ServerSideEncryptionConfiguration']
        except:
            encryption_config = None

        # Get bucket versioning
        try:
            versioning = s3.get_bucket_versioning(Bucket=bucket_name)
            versioning_status = versioning.get('Status', 'Disabled')
        except:
            versioning_status = 'Unknown'

        # Get bucket policy
        try:
            policy = s3.get_bucket_policy(Bucket=bucket_name)
            policy_document = policy['Policy']
        except:
            policy_document = None

        # Get bucket tags
        try:
            tags_response = s3.get_bucket_tagging(Bucket=bucket_name)
            tags = {tag['Key']: tag['Value'] for tag in tags_response['TagSet']}
        except:
            tags = {}

        buckets.append({
            'bucket_name': bucket_name,
            'region': region,
            'creation_date': bucket['CreationDate'].isoformat(),
            'encryption': encryption_config,
            'versioning': versioning_status,
            'policy': policy_document,
            'tags': tags,
            'collected_at': datetime.now().isoformat()
        })

    return buckets

def collect_rds_instances():
    rds = boto3.client('rds')
    instances = []

    paginator = rds.get_paginator('describe_db_instances')
    for page in paginator.paginate():
        for db in page['DBInstances']:
            instances.append({
                'db_instance_identifier': db['DBInstanceIdentifier'],
                'db_instance_class': db['DBInstanceClass'],
                'engine': db['Engine'],
                'engine_version': db['EngineVersion'],
                'availability_zone': db.get('AvailabilityZone'),
                'multi_az': db['MultiAZ'],
                'vpc_id': db.get('DBSubnetGroup', {}).get('VpcId'),
                'security_groups': [sg['VpcSecurityGroupId'] for sg in db.get('VpcSecurityGroups', [])],
                'backup_retention_period': db.get('BackupRetentionPeriod'),
                'storage_encrypted': db.get('StorageEncrypted'),
                'kms_key_id': db.get('KmsKeyId'),
                'tags': db.get('TagList', []),
                'collected_at': datetime.now().isoformat()
            })

    return instances

def collect_vpc_resources():
    ec2 = boto3.client('ec2')
    vpc_resources = {
        'vpcs': [],
        'subnets': [],
        'route_tables': [],
        'security_groups': [],
        'network_acls': []
    }

    # VPCs
    vpcs = ec2.describe_vpcs()
    for vpc in vpcs['Vpcs']:
        vpc_resources['vpcs'].append({
            'vpc_id': vpc['VpcId'],
            'cidr_block': vpc['CidrBlock'],
            'state': vpc['State'],
            'is_default': vpc.get('IsDefault', False),
            'tags': {tag['Key']: tag['Value'] for tag in vpc.get('Tags', [])},
            'collected_at': datetime.now().isoformat()
        })

    # Subnets
    subnets = ec2.describe_subnets()
    for subnet in subnets['Subnets']:
        vpc_resources['subnets'].append({
            'subnet_id': subnet['SubnetId'],
            'vpc_id': subnet['VpcId'],
            'cidr_block': subnet['CidrBlock'],
            'availability_zone': subnet['AvailabilityZone'],
            'map_public_ip_on_launch': subnet.get('MapPublicIpOnLaunch', False),
            'tags': {tag['Key']: tag['Value'] for tag in subnet.get('Tags', [])},
            'collected_at': datetime.now().isoformat()
        })

    # Security Groups
    security_groups = ec2.describe_security_groups()
    for sg in security_groups['SecurityGroups']:
        vpc_resources['security_groups'].append({
            'group_id': sg['GroupId'],
            'group_name': sg['GroupName'],
            'vpc_id': sg.get('VpcId'),
            'description': sg['Description'],
            'ingress_rules': sg.get('IpPermissions', []),
            'egress_rules': sg.get('IpPermissionsEgress', []),
            'tags': {tag['Key']: tag['Value'] for tag in sg.get('Tags', [])},
            'collected_at': datetime.now().isoformat()
        })

    return vpc_resources

def collect_iam_resources():
    iam = boto3.client('iam')
    iam_resources = {
        'roles': [],
        'policies': [],
        'users': []
    }

    # Roles
    paginator = iam.get_paginator('list_roles')
    for page in paginator.paginate():
        for role in page['Roles']:
            # Get role policies
            attached_policies = iam.list_attached_role_policies(RoleName=role['RoleName'])
            inline_policies = iam.list_role_policies(RoleName=role['RoleName'])

            iam_resources['roles'].append({
                'role_name': role['RoleName'],
                'role_id': role['RoleId'],
                'arn': role['Arn'],
                'path': role['Path'],
                'assume_role_policy': role['AssumeRolePolicyDocument'],
                'attached_policies': [p['PolicyArn'] for p in attached_policies['AttachedPolicies']],
                'inline_policies': inline_policies['PolicyNames'],
                'created_date': role['CreateDate'].isoformat(),
                'collected_at': datetime.now().isoformat()
            })

    return iam_resources

def upload_to_s3(data, prefix):
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    key = f'{prefix}{timestamp}.json'

    s3_client.put_object(
        Bucket=bucket_name,
        Key=key,
        Body=json.dumps(data, indent=2),
        ContentType='application/json'
    )
```

### 2. Glue Crawler Configuration

**Terraform/CloudFormation to create Glue Crawler**:

```hcl
resource "aws_glue_crawler" "drift_analyzer_crawler" {
  name          = "drift-analyzer-crawler"
  role          = aws_iam_role.glue_crawler_role.arn
  database_name = aws_glue_catalog_database.drift_analyzer_db.name

  schedule = "cron(0 2 * * ? *)"  # Run daily at 2 AM

  s3_target {
    path = "s3://${aws_s3_bucket.drift_data.bucket}/desired-state/"
  }

  schema_change_policy {
    delete_behavior = "LOG"
    update_behavior = "UPDATE_IN_DATABASE"
  }

  configuration = jsonencode({
    Version = 1.0
    CrawlerOutput = {
      Partitions = {
        AddOrUpdateBehavior = "InheritFromTable"
      }
      Tables = {
        AddOrUpdateBehavior = "MergeNewColumns"
      }
    }
  })

  tags = {
    Project     = "LLM-IaC-Drift-Analyzer"
    Environment = "production"
  }
}

resource "aws_glue_catalog_database" "drift_analyzer_db" {
  name        = "drift_analyzer_db"
  description = "Database for IaC drift analysis - AWS infrastructure state"
}

resource "aws_iam_role" "glue_crawler_role" {
  name = "drift-analyzer-glue-crawler-role"

  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Action = "sts:AssumeRole"
      Effect = "Allow"
      Principal = {
        Service = "glue.amazonaws.com"
      }
    }]
  })
}

resource "aws_iam_role_policy_attachment" "glue_service_policy" {
  role       = aws_iam_role.glue_crawler_role.name
  policy_arn = "arn:aws:iam::aws:policy/service-role/AWSGlueServiceRole"
}

resource "aws_iam_role_policy" "glue_s3_access" {
  name = "drift-analyzer-glue-s3-access"
  role = aws_iam_role.glue_crawler_role.id

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect = "Allow"
        Action = [
          "s3:GetObject",
          "s3:PutObject",
          "s3:ListBucket"
        ]
        Resource = [
          "${aws_s3_bucket.drift_data.arn}",
          "${aws_s3_bucket.drift_data.arn}/*"
        ]
      }
    ]
  })
}
```

### 3. EventBridge Orchestration

**Trigger sequence**: State Collection → Glue Crawler → Embedding Pipeline

```hcl
# Daily schedule to collect AWS state
resource "aws_cloudwatch_event_rule" "daily_state_collection" {
  name                = "drift-analyzer-daily-state-collection"
  description         = "Trigger AWS state collection daily"
  schedule_expression = "cron(0 1 * * ? *)"  # 1 AM daily
}

resource "aws_cloudwatch_event_target" "state_collector_lambda" {
  rule      = aws_cloudwatch_event_rule.daily_state_collection.name
  target_id = "StateCollectorLambda"
  arn       = aws_lambda_function.state_collector.arn
}

# Trigger Glue Crawler after Lambda completes
resource "aws_cloudwatch_event_rule" "trigger_crawler" {
  name        = "drift-analyzer-trigger-crawler"
  description = "Trigger Glue Crawler after state collection"

  event_pattern = jsonencode({
    source      = ["aws.lambda"]
    detail-type = ["Lambda Function Invocation Result - Success"]
    detail = {
      requestContext = {
        functionArn = [aws_lambda_function.state_collector.arn]
      }
    }
  })
}

resource "aws_cloudwatch_event_target" "glue_crawler_target" {
  rule      = aws_cloudwatch_event_rule.trigger_crawler.name
  target_id = "GlueCrawlerTarget"
  arn       = "arn:aws:glue:${var.region}:${data.aws_caller_identity.current.account_id}:crawler/${aws_glue_crawler.drift_analyzer_crawler.name}"
  role_arn  = aws_iam_role.eventbridge_glue_role.arn
}

# Trigger embedding pipeline after Glue Crawler completes
resource "aws_cloudwatch_event_rule" "trigger_embedding" {
  name        = "drift-analyzer-trigger-embedding"
  description = "Trigger embedding pipeline after Glue Crawler"

  event_pattern = jsonencode({
    source      = ["aws.glue"]
    detail-type = ["Glue Crawler State Change"]
    detail = {
      crawlerName = [aws_glue_crawler.drift_analyzer_crawler.name]
      state       = ["Succeeded"]
    }
  })
}

resource "aws_cloudwatch_event_target" "embedding_lambda" {
  rule      = aws_cloudwatch_event_rule.trigger_embedding.name
  target_id = "EmbeddingPipelineLambda"
  arn       = aws_lambda_function.embedding_pipeline.arn
}
```

### 4. Athena Queries for Data Analysis

**Example queries on Glue tables**:

```sql
-- Query EC2 instances by environment
SELECT
    instance_id,
    instance_type,
    state,
    tags['Environment'] as environment,
    tags['Application'] as application
FROM drift_analyzer_db.ec2_instances
WHERE tags['Environment'] = 'production'
AND state = 'running';

-- Find S3 buckets without encryption
SELECT
    bucket_name,
    region,
    versioning,
    tags
FROM drift_analyzer_db.s3_buckets
WHERE encryption IS NULL
OR encryption = '';

-- RDS instances without backup
SELECT
    db_instance_identifier,
    engine,
    backup_retention_period
FROM drift_analyzer_db.rds_instances
WHERE backup_retention_period = 0
OR backup_retention_period IS NULL;

-- Security groups with overly permissive rules
SELECT
    group_id,
    group_name,
    vpc_id,
    ingress_rules
FROM drift_analyzer_db.security_groups
WHERE ingress_rules LIKE '%0.0.0.0/0%';
```

### 5. Lambda: Embedding Pipeline

**Purpose**: Read Glue catalog data and create embeddings for OpenSearch.

```python
import boto3
import json
from langchain.embeddings import BedrockEmbeddings
from langchain.vectorstores import OpenSearchVectorSearch
from opensearchpy import OpenSearch, RequestsHttpConnection
import os

athena_client = boto3.client('athena')
s3_client = boto3.client('s3')
bedrock_runtime = boto3.client('bedrock-runtime')

def lambda_handler(event, context):
    # Query Glue tables via Athena
    ec2_data = query_athena("SELECT * FROM drift_analyzer_db.ec2_instances")
    s3_data = query_athena("SELECT * FROM drift_analyzer_db.s3_buckets")
    rds_data = query_athena("SELECT * FROM drift_analyzer_db.rds_instances")
    vpc_data = query_athena("SELECT * FROM drift_analyzer_db.security_groups")
    iam_data = query_athena("SELECT * FROM drift_analyzer_db.roles")

    # Create embeddings and store in OpenSearch
    embeddings = BedrockEmbeddings(
        client=bedrock_runtime,
        model_id="amazon.titan-embed-text-v1"
    )

    opensearch_client = OpenSearch(
        hosts=[{'host': os.environ['OPENSEARCH_ENDPOINT'], 'port': 443}],
        http_auth=(os.environ['OPENSEARCH_USER'], os.environ['OPENSEARCH_PASSWORD']),
        use_ssl=True,
        verify_certs=True,
        connection_class=RequestsHttpConnection
    )

    # Process and embed each resource type
    process_resources(ec2_data, 'desired_state_ec2', embeddings, opensearch_client)
    process_resources(s3_data, 'desired_state_s3', embeddings, opensearch_client)
    process_resources(rds_data, 'desired_state_rds', embeddings, opensearch_client)
    process_resources(vpc_data, 'desired_state_vpc', embeddings, opensearch_client)
    process_resources(iam_data, 'desired_state_iam', embeddings, opensearch_client)

    return {'statusCode': 200, 'body': 'Embedding pipeline completed'}

def query_athena(query):
    response = athena_client.start_query_execution(
        QueryString=query,
        QueryExecutionContext={'Database': 'drift_analyzer_db'},
        ResultConfiguration={
            'OutputLocation': f's3://{os.environ["ATHENA_OUTPUT_BUCKET"]}/athena-results/'
        }
    )

    query_execution_id = response['QueryExecutionId']

    # Wait for query to complete
    import time
    while True:
        result = athena_client.get_query_execution(QueryExecutionId=query_execution_id)
        state = result['QueryExecution']['Status']['State']

        if state in ['SUCCEEDED', 'FAILED', 'CANCELLED']:
            break
        time.sleep(1)

    if state == 'SUCCEEDED':
        results = athena_client.get_query_results(QueryExecutionId=query_execution_id)
        return parse_athena_results(results)

    return []

def parse_athena_results(results):
    # Parse Athena result set into list of dicts
    columns = [col['Label'] for col in results['ResultSet']['ResultSetMetadata']['ColumnInfo']]
    rows = []

    for row in results['ResultSet']['Rows'][1:]:  # Skip header row
        values = [field.get('VarCharValue', '') for field in row['Data']]
        rows.append(dict(zip(columns, values)))

    return rows

def process_resources(resources, index_name, embeddings, opensearch_client):
    for resource in resources:
        # Create text representation for embedding
        text_content = json.dumps(resource, indent=2)

        # Generate embedding
        embedding_vector = embeddings.embed_query(text_content)

        # Store in OpenSearch
        document = {
            'content': text_content,
            'metadata': resource,
            'source_type': 'desired_state',
            'resource_type': index_name.replace('desired_state_', ''),
            'embedding': embedding_vector
        }

        opensearch_client.index(
            index=index_name,
            body=document
        )
```

## Benefits of Glue Crawler Approach

1. **Schema Management**:

   - Automatic schema inference and versioning
   - Handles schema evolution over time
   - No manual schema definitions needed

2. **Query Flexibility**:

   - SQL queries via Athena for filtering/aggregation
   - Easy data exploration before embedding
   - Join multiple resource types for correlation analysis

3. **Scalability**:

   - Handles large-scale infrastructure (thousands of resources)
   - Partitioning by date for efficient queries
   - Parallel processing with Athena

4. **Integration**:

   - QuickSight dashboards directly from Glue tables
   - EMR/Spark jobs for advanced analytics
   - Data lake architecture for long-term storage

5. **Cost Optimization**:
   - Query only needed data via Athena
   - Compress data in S3 (Parquet format)
   - Pay-per-query pricing model

## Demo Scenarios

1. **Live State Collection**: Trigger Lambda manually → watch S3 populate → Glue Crawler runs → Athena query results
2. **Drift Visualization**: QuickSight dashboard showing resources by type, region, compliance status
3. **LLM Analysis**: Show how Claude 3.5 receives both IaC config and Glue-cataloged desired state for comparison
4. **Weekly Report**: Automated email with drift summary, generated from Glue + Athena queries + LLM analysis
