# Project Structure Overview

## Directory Structure

```
hackerthon/
├── .agent_profile.md                    # AI Agent configuration & context
├── docs/
│   ├── glue-crawler-implementation.md   # Glue Crawler detailed guide
│   ├── architecture-overview.md         # High-level architecture
│   └── prompt-engineering.md            # Claude 3.5 prompt templates
├── lambda/
│   ├── aws_state_collector/             # Lambda: collect AWS state
│   ├── embedding_pipeline/              # Lambda: create embeddings
│   ├── drift_detection_engine/          # Lambda: CI/CD drift detection
│   └── weekly_drift_job/                # Lambda: scheduled drift analysis
├── terraform/
│   ├── glue.tf                          # Glue Crawler & Data Catalog
│   ├── eventbridge.tf                   # EventBridge rules & schedules
│   ├── lambda.tf                        # Lambda functions
│   ├── s3.tf                            # S3 buckets
│   ├── opensearch.tf                    # OpenSearch cluster
│   └── iam.tf                           # IAM roles & policies
├── scripts/
│   ├── terraform_parser.py              # Parse Terraform files to JSON
│   ├── driftctl_runner.py               # Run driftctl and process output
│   └── test_bedrock_connection.py       # Test Claude 3.5 API
├── tests/
│   └── integration/                     # Integration tests
└── README.md                            # Project documentation
```

## Key Components

### 1. AWS Glue Crawler Integration

- **Location**: `docs/glue-crawler-implementation.md`, `terraform/glue.tf`
- **Purpose**: Auto-crawl and catalog AWS infrastructure desired state
- **Tech**: Glue Crawler, Glue Data Catalog, Athena

### 2. Lambda Functions

- `aws_state_collector`: Collect AWS resources via boto3 → S3
- `embedding_pipeline`: Athena query → Titan embeddings → OpenSearch
- `drift_detection_engine`: CI/CD triggered drift detection
- `weekly_drift_job`: Scheduled drift analysis & reporting

### 3. Infrastructure as Code

- **Terraform**: Define all AWS resources (Glue, Lambda, S3, OpenSearch, EventBridge)
- **Location**: `terraform/`

### 4. Vector DB & LLM

- **OpenSearch**: Store embeddings for IaC configs & desired state
- **Bedrock**: Titan Embeddings + Claude 3.5 for drift analysis

### 5. CI/CD Integration

- **GitHub Actions** or **CodePipeline**: Pre-merge drift checks
- **EventBridge**: Schedule triggers for weekly scans

## Workflow Summary

1. **IaC Ingestion**: Clone repo → parse Terraform → JSON → S3 → embed → OpenSearch
2. **Desired State Collection**: Lambda → boto3 APIs → JSON → S3 → Glue Crawler → Glue Catalog → embed → OpenSearch
3. **Drift Detection**: Driftctl scan → list drifted resources → query OpenSearch → Claude 3.5 analysis
4. **Reporting**: Combined report → S3 → QuickSight / Web UI → Notifications (SNS/Slack)

## Next Steps

User can request:

- Generate specific Lambda function code
- Create Terraform templates for infrastructure
- Design Claude 3.5 prompts for drift analysis
- Setup CI/CD pipeline configurations
- Build demo scenarios
