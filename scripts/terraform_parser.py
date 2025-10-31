#!/usr/bin/env python3
"""
Terraform Parser
Parse Terraform files (.tf) và chuyển thành JSON chunks để embedding
"""

import json
import os
import sys
import hashlib
from pathlib import Path
from typing import Dict, List, Any
import hcl2
import click


def parse_terraform_file(file_path: Path) -> Dict[str, Any]:
    """
    Parse một file Terraform và trả về dict
    """
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
            
        # Parse HCL to dict
        parsed = hcl2.loads(content)
        
        return {
            'file_path': str(file_path),
            'file_name': file_path.name,
            'content_hash': hashlib.sha256(content.encode()).hexdigest(),
            'parsed_content': parsed,
            'raw_content': content
        }
    except Exception as e:
        print(f"❌ Error parsing {file_path}: {str(e)}", file=sys.stderr)
        return None


def extract_resources(parsed_tf: Dict[str, Any], file_path: str) -> List[Dict[str, Any]]:
    """
    Extract individual resources từ parsed Terraform
    """
    resources = []
    
    # Extract 'resource' blocks
    for resource_type_dict in parsed_tf.get('resource', []):
        for resource_type, resources_dict in resource_type_dict.items():
            for resource_name, resource_config in resources_dict.items():
                resources.append({
                    'type': 'resource',
                    'resource_type': resource_type,
                    'resource_name': resource_name,
                    'file_path': file_path,
                    'configuration': resource_config
                })
    
    # Extract 'data' blocks
    for data_type_dict in parsed_tf.get('data', []):
        for data_type, data_dict in data_type_dict.items():
            for data_name, data_config in data_dict.items():
                resources.append({
                    'type': 'data',
                    'resource_type': data_type,
                    'resource_name': data_name,
                    'file_path': file_path,
                    'configuration': data_config
                })
    
    # Extract 'module' blocks
    for module_dict in parsed_tf.get('module', []):
        for module_name, module_config in module_dict.items():
            resources.append({
                'type': 'module',
                'resource_type': 'module',
                'resource_name': module_name,
                'file_path': file_path,
                'configuration': module_config
            })
    
    return resources


def create_json_chunks(resources: List[Dict[str, Any]], metadata: Dict[str, Any]) -> List[Dict[str, Any]]:
    """
    Tạo JSON chunks từ resources để lưu vào S3 và embedding
    """
    chunks = []
    
    for resource in resources:
        chunk = {
            'metadata': {
                'repo': metadata.get('repo', 'unknown'),
                'branch': metadata.get('branch', 'main'),
                'commit_hash': metadata.get('commit_hash', 'unknown'),
                'file_path': resource['file_path'],
                'resource_address': f"{resource['type']}.{resource['resource_type']}.{resource['resource_name']}",
                'resource_type': resource['resource_type'],
                'resource_name': resource['resource_name'],
                'collection_timestamp': metadata.get('timestamp')
            },
            'content': {
                'type': resource['type'],
                'configuration': resource['configuration']
            }
        }
        chunks.append(chunk)
    
    return chunks


@click.command()
@click.argument('terraform_dir', type=click.Path(exists=True))
@click.option('--output', '-o', default='iac_chunks.json', help='Output JSON file')
@click.option('--repo', default='local', help='Repository name')
@click.option('--branch', default='main', help='Branch name')
@click.option('--commit', default='local', help='Commit hash')
def main(terraform_dir: str, output: str, repo: str, branch: str, commit: str):
    """
    Parse Terraform files từ thư mục và tạo JSON chunks
    
    Example:
        python terraform_parser.py ./sample_terraform -o output.json
    """
    from datetime import datetime
    
    print(f"🔍 Scanning Terraform directory: {terraform_dir}")
    
    terraform_path = Path(terraform_dir)
    tf_files = list(terraform_path.glob('**/*.tf'))
    
    if not tf_files:
        print("❌ No .tf files found!")
        sys.exit(1)
    
    print(f"📁 Found {len(tf_files)} Terraform files")
    
    all_resources = []
    
    for tf_file in tf_files:
        print(f"  Parsing: {tf_file.relative_to(terraform_path)}", end=" ")
        parsed = parse_terraform_file(tf_file)
        
        if parsed:
            resources = extract_resources(
                parsed['parsed_content'],
                str(tf_file.relative_to(terraform_path))
            )
            all_resources.extend(resources)
            print(f"✓ ({len(resources)} resources)")
        else:
            print("✗")
    
    print(f"\n📦 Total resources extracted: {len(all_resources)}")
    
    # Create metadata
    metadata = {
        'repo': repo,
        'branch': branch,
        'commit_hash': commit,
        'timestamp': datetime.now().isoformat(),
        'total_files': len(tf_files),
        'total_resources': len(all_resources)
    }
    
    # Create JSON chunks
    chunks = create_json_chunks(all_resources, metadata)
    
    # Save to file
    output_path = Path(output)
    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump({
            'metadata': metadata,
            'chunks': chunks
        }, f, indent=2)
    
    print(f"\n✅ Saved {len(chunks)} chunks to: {output_path}")
    print(f"📊 File size: {output_path.stat().st_size / 1024:.2f} KB")
    
    # Show sample chunk
    if chunks:
        print("\n📝 Sample chunk:")
        print(json.dumps(chunks[0], indent=2)[:500] + "...")


if __name__ == '__main__':
    main()
