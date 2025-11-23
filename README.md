# aws info bot

A small utility that uses an LLM to explore and report on AWS resources.

## Overview

- **Purpose**: Provide a simple AWS resource explorer backed by an LLM to summarize and query resources programmatically.
- **Primary scripts**: `main.py`, `cli.py`, `aws_resource_explorer.py`, `llm_handler.py`.

## Prerequisites

- Python 3.8+ installed.
- AWS credentials configured (see below).
- Install dependencies from `requirements.txt`.

## Quick Setup (PowerShell)

```powershell
# create and activate virtual env
python -m venv .venv
.\.venv\Scripts\Activate.ps1

# install dependencies
pip install -r requirements.txt
```

## AWS Credentials

The project interacts with AWS APIs. Provide credentials via one of these methods:

- Configure the AWS CLI: `aws configure` (recommended).
- Environment variables:

```powershell
$env:AWS_ACCESS_KEY_ID = 'your_key'
$env:AWS_SECRET_ACCESS_KEY = 'your_secret'
$env:AWS_DEFAULT_REGION = 'us-west-2'
```

## Usage

- Run the main application:

```powershell
python main.py
```

- Use the CLI (if available):

```powershell
python cli.py --help
```

Adjust commands depending on how the project expects arguments; `--help` will show options.

## Files

- `main.py`: entry point for the application.
- `cli.py`: command-line interface wrappers and utilities.
- `aws_resource_explorer.py`: logic to enumerate and query AWS resources.
- `llm_handler.py`: code to interact with the LLM and format responses.
- `requirements.txt`: Python dependencies.

## Usage Examples

Here are concrete example queries (copied from the CLI help):

- Basic queries:
	- `How many EC2 instances are there?`
	- `List all S3 buckets`
	- `Show me IAM roles`
	- `What Lambda functions exist in us-east-1?`
	- `How many ECS clusters do we have?`
	- `List all DynamoDB tables`

- Filtering examples:
	- `Show me all DynamoDB tables with name 'app'`
	- `List ECS clusters named 'csf'`
	- `Find CloudWatch alarms called 'DPL'`
	- `Show S3 buckets with name 'prod'`
	- `Lambda functions containing 'api'`

- CLI commands:
	- `help` — show help and examples inside the interactive CLI
	- `exit` — quit the CLI

Start the interactive CLI with `python main.py` and ask natural-language questions.

## Troubleshooting

- If you get AWS errors, ensure credentials and region are valid and that your credentials have correct permissions.
- If the LLM request fails, check network connectivity and any API keys / config expected by `llm_handler.py`.

## Contributing

Open an issue or submit a PR with improvements or bug fixes. Keep changes focused and include tests where appropriate.
