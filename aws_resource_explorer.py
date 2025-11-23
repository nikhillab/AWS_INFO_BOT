import boto3
from botocore.exceptions import ClientError
from typing import List, Dict, Any


class AWSResourceExplorer:
    def __init__(self, region: str = None, ):

        self.region = region or boto3.Session().region_name or 'us-east-1'
        try:
            self.client = boto3.client(
                'resource-explorer-2', region_name=self.region)
            self._verify_setup()
        except Exception as e:
            raise Exception(
                f"Failed to initialize AWS Resource Explorer client: {e}")

    def _verify_setup(self):
        try:
            self.client.list_supported_resource_types(MaxResults=1)
        except ClientError as e:
            error_code = e.response.get("Error", {}).get("Code", "")
            if error_code == "AccessDeniedException":
                raise Exception(
                    "Access denied when verifying AWS Resource Explorer setup. Check IAM permissions.")
            elif error_code == "UnauthorizedException":
                raise Exception(
                    "Unauthorized access when verifying AWS Resource Explorer setup. Check AWS credentials.")
            elif 'NotConfigured' in error_code or 'ResourceNotFound' in error_code:
                raise Exception(
                    "AWS Resource Explorer is not configured in this account/region.")
            else:
                raise Exception(
                    f"AWS Resource Explorer setup verification failed: {e}")

    def get_supported_resource_types(self) -> List[str]:
        try:
            resource_types = []
            paginator = self.client.get_paginator(
                'list_supported_resource_types')
            for page in paginator.paginate():
                for rt in page.get('ResourceTypes', []):
                    resource_types.append(rt.get('ResourceTypes'))
            return resource_types
        except Exception as e:
            raise Exception(
                f"Failed to retrieve supported resource types: {e}")

    def query_resources(self, intent: Dict[str, Any]) -> Dict[str, Any]:
        resource_type = intent.get("resource_type", '')
        query_type = intent.get("query_type", 'list')
        filters = intent.get("filters", {})

        try:
            query_string = self._build_query_string(
                resource_type, filters)
        except ValueError as ve:
            error_message = str(ve)
            return {"error": error_message, 'count': 0, 'resources': [], 'validation_error': True}

        search_params = {
            'QueryString': query_string
        }

        try:

            # Execute search with proper pagination to get ALL results

            resources = []

            paginator = self.client.get_paginator('search')

            # Use PaginationConfig without MaxItems to get all results

            page_iterator = paginator.paginate(

                QueryString=search_params,

                PaginationConfig={
                    "PageSize": 100
                }
            )
            #  "PageSize": 100 Fetch 100 per page, but get all pages

            for page in page_iterator:
                resources.extend(page.get('Resources', []))



            # Apply name filtering if specified (post-query filtering)

            name_filter = filters.get('name')

            if name_filter:
                resources = self._filter_by_name(resources, name_filter)
            # Format results based on query type
            result = self.format_results(resources, query_type)

            return result

        except ClientError as e:

            error_msg = str(e)

            # Fallback: return error info

            return {
                'error': error_msg,
                'count': 6,
                'resources': []
            }
        except Exception as e:

            return {
                'error': str(e),
                'count': 0,
                'resources': []
            }

    def _build_query_string(self, resource_type: str, filters: Dict[str, Any]) -> str:
        query_parts = []

       # Add resource type filter
        if resource_type:
            query_parts.append(f"resourcetype: {resource_type}")

        # Add region filter if specified
        region = filters.get('region')
        if region:
            query_parts.append(f"region: {region}")

        # Add tag filters if specified
        tags = filters.get('tags', {})
        for key, value in tags.items():
            if value:
                query_parts.append(f"tag.{key}:{value}")
            else:
                query_parts.append(f"tag-key:{key}")

        # Note: Name filtering is handled post-query since Resource Explorer

        # doesn't support direct name filtering in query string

        # We'll filter by name after getting results

        if not query_parts:
            raise ValueError(
                "Query too broad: Please specify a resource type or filters. (e.g., EC2 instances,S3 buckets,Lambda functions)")

        return " ".join(query_parts)

    def _filter_by_name(self, resources: List[Dict], name_pattern: str) -> List[Dict]:

        if not name_pattern:
            return resources
        filtered = []
        name_pattern_lower = name_pattern.lower()
        for resource in resources:
            # Try to extract resource name from various sources
            resource_name = None

            # Method 1: Get from ARN (last part after /)
            arn = resource.get('Arn', '')
            if arn:
                # Extract resource name from ARN
                # Format: arn:aws:service:region: account:resource-type/resource-name
                arn_parts = arn.split('/')
                if len(arn_parts) > 1:
                    resource_name = arn_parts[-1]
                elif ':' in arn:
                    # Some ARNs use instead of /
                    resource_name = arn.split(':')[-1]

            # Method 2: Check properties for name/id fields
            if not resource_name:
                properties = resource.get('Properties', [])
                for prop in properties:
                    prop_name = prop.get('Name', '').lower()
                    if prop_name in ['name', 'id', 'dbinstanceidentifier', 'dbclusteridentifier', 'clustername', 'tablename', 'functionname', 'rolename', 'bucketname', 'alarmname', 'instanceid']:
                        data = prop.get('Data', {})
                        resource_name = data.get('Value', '')
                    if resource_name:
                        break
        # If we found a name, check if it matches the pattern
        if resource_name and name_pattern_lower in resource_name.lower():
            filtered.append(resource)
        return filtered

    def _format_results(self, resources: List[Dict], query_type: str) -> Dict[str, Any]:
        count = len(resources)
        if query_type == 'count':
            return {
                'count': count,
                'query_type': 'count',
                'total_resources': count
            }

        elif query_type == 'list':
            # Return basic list with ARNs and names
            resource_list = []
            for r in resources:
                item = {
                    'arn': r.get('Arn', 'N/A'),
                    'type': r.get('ResourceType', 'N/A'),
                    'region': r.get('Region', 'N/A')
                }

                # Try to extract name from properties
                name = r.get('Arn', '').split('/')[-1]
                item['name'] = name
                resource_list.append(item)
            # For list queries, return up to 50 items to the LLM, but include total count
            return {
                'count': count,
                'total_resources': count,
                'query_type': 'list',
                # Show first 50 for LLA context
                'resources': resource_list[:50],
                'truncated': count > 50,
                'showing': min(count, 50)
            }

        else:  # details
            # Return more detailed information
            detailed_list = []

            for r in resources[:20]:  # Limit to 20 for details to avoid overwhelming LLM
                item = {
                    'arn': r.get('Arn', 'H/A'),
                    'type': r.get('ResourceType', 'N/A'),
                    'region': r.get('Region', 'N/A'),
                    'properties': {}
                }
                
                # Extract all properties
                props = r.get('Properties', [])
                item['properties'] = str(props)
                detailed_list.append(item)
            return {
                'count': count,
                'total_resources': count,
                'query_type': 'details',
                'resources': detailed_list,
                'truncated': count > 20,
                'showing': min(count, 20)
            }
