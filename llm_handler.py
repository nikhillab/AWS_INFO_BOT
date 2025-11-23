
"""LLM Handler Manages interaction with Ollama
"""
import json
import ollama
import time
from typing import Dict, Any


class OllamaHandler:
    """Handler for Ollama LLM interactions."""

    def __init__(self, model: str = "llama", host: str = None):
        """    
        Initialize Ollama handler.
        Args:
            model: Ollama model to use (default: llama)
            host: Ollama host URL (default: None, uses Ollama's default)
        """
        self.model = model
        self.host = host
        # Initialize client
        if host:
            self.client = ollama.Client(host=host)
        else:
            self.client = ollama.Client()
        # Test connection
        self._test_connection()

    def _test_connection(self):
        """Test connection to Ollama."""
        try:
            # List available models to verify connection
            self.client.list()
        except Exception as e:
            raise ConnectionError(
                f"Cannot connect to Ollama. Is Ollama running? Error: {e}")

    def _generate(self, prompt: str, system: str = None) -> str:
        """
            Generate response from Ollama.
            Args:
                prompt: User prompt
                system: System prompt (optional)
            Returns:
                Generated text response
        """
        try:
            # Build messages or use options
            options = {}
            messages = []
            if system:
                messages.append({'role': 'system', 'content': system})
            messages.append({
                'role': 'user', 'content': prompt
            })
            # Use chat API for better results
            response = self.client.chat(model=self.model, messages=messages)
            result = response['message']['content'].strip()
            # Log response
            return result
        except Exception as e:
            # Log error
            raise Exception(f"Ollama API error: {e}")

    def parse_intent(self, user_question: str) -> Dict[str, Any]:
        """ 
            Parse user question to extract intent for AWS Resource Explorer query.
            Args:
                user_question: Natural language question from user
            Returns:
                Dictionary with parsed intent (resource_type, query_type, filters)

        """
        system_prompt = """
        You are an AWS resource query parser. Extract structured information from user questions about AWS resources.

        Response format (JSON only):
            {
                "resource_type": "service:resource" (e.g., "ec2:instance", "s3:bucket", "lambda:function"),
                "query_type": "count" or "list" or "details",
                "filters": {
                    "region": "region-name or null",
                    "name": "resource-name-pattern or null",
                    "tags": {},
                    "other_filters": {}
                }
            }

        IMPORTANT RULES:
            - ALWAYS specify a resource_type - never leave it empty or null
            - If the question is vague, infer the most likely resource type from context
            - Extract name patterns from questions like "with name X", "named X", "called X"
            - Name can be partial (e.g., "app" matches "app-db", "my-app", "application")
            - Common resource types: ec2:instance, s3: bucket, lambda: function, iam:role, ecs:cluster, dynamodb:table, rds: cluster, rds: db, cloudwatch:alarm, etc.
            - If you absolutely cannot determine the resource type, use "ec2:instance" as default

        Examples:
            - "show me all dynamodb tables with name app" resource_type: "dynamodb:table", filters: {"name": "app"}
            - "list ecs clusters named demo-app" resource_type: "ecs:cluster", filters: {"name": "demo-app"}
            - "cloudwatch alarms called test-alarm" resource_type: "cloudwatch: alarm", filters: {"name": "test-alarm"}
            - "s3 buckets in us-east-1" resource_type: "s3:bucket", filters: ("region": "us-east-1"}

        Return ONLY valid JSON, no explanations.
        
        """

        prompt = f"""Parse this AWS resource question into structured query parameters:
        Question: "{user_question}"
        JSON response:"""

        response = self._generate(prompt, system_prompt)
        # Try to extract JSON from response
        try:
            # Find JSON in response (handle cases where LLM adds extra text)
            start_idx = response.find('{')
            end_idx = response.rfind('}') + 1
            if start_idx != 1 and end_idx > start_idx:
                json_str = response[start_idx:end_idx]
                intent = json.loads(json_str)
            else:
                intent = json.loads(response)

            # Validate required fields
            if "resource_type" not in intent or not intent["resource_type"]:
                # If no resource type, this is an error don't default
                intent["resource_type"] = ""  # Will cause validation error
                intent["error"] = "Could not determine resource type from question"
            if "query_type" not in intent:
                intent["query_type"] = "list"  # default
            if "filters" not in intent:
                intent["filters"] = {}
            return intent

        except json.JSONDecodeError:
            # Fallback to simple intent if JSON parsing fails
            return {
                "resource_type": "ec2:instance",
                "query_type": "count",
                "filters": {},
                "raw_question": user_question
            }

    def summarize_results(self, user_question: str, intent: Dict[str, Any], resources: Dict[str, Any]) -> str:
        """
            Summarize AWS Resource Explorer results in natural language.
            Args:
                user_question: Original user question
                intent: Parsed intent
                resources: Results from AWS Resource Explorer
            Returns:
                Natural language summary
        """
        system_prompt = """
            You are a helpful AWS assistant. Summarize AWS resource query results in a clear, concise, and friendly way.
            Keep responses brief and to the point. Format lists nicely. Include relevant details.
        """
        # Prepare context
        resource_summary = json.dumps(resources, indent=2)
        prompt = f"""
            User asked: "{user_question}"
            Query results:
            {resource_summary}

            Provide a helpful, concise answer to the user's question based on these results.
        """
        return self.generate(prompt, system_prompt)
