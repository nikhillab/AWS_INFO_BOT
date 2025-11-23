"""
CLI interface for AWS Info Bot
"""
from aws_resource_explorer import AWSResourceExplorer
from llm_handler import OllamaHandler
import time


def print_banner():
    """Print welcome banner."""

    banner = """
    ===========================================
           AWS INFO BOT CLI — Version 1.0
    ===========================================
    Ask natural-language questions about your AWS resources.
    Examples: "List S3 buckets", "How many EC2 instances are there?"
    Type 'help' for more examples, or 'exit' to quit.
    """
    print(banner)


def print_help():
    """Print example questions."""

    help_text = (
        "\nAWS Info Bot — Help & Examples\n\n"
        "Basic queries:\n"
        "  - How many EC2 instances are there?\n"
        "  - List all S3 buckets\n"
        "  - Show me IAM roles\n"
        "  - What Lambda functions exist in us-east-1?\n"
        "  - How many ECS clusters do we have?\n"
        "  - List all DynamoDB tables\n\n"
        "Filter by name or pattern:\n"
        "  - Show me all DynamoDB tables with name 'app'\n"
        "  - List ECS clusters named 'csf'\n"
        "  - Find CloudWatch alarms called 'DPL'\n"
        "  - Show S3 buckets with name 'prod'\n"
        "  - Lambda functions containing 'api'\n\n"
        "Commands:\n"
        "  help   Show this help text\n"
        "  exit   Quit the CLI\n"
    )

    print(help_text)


def animate_message(message, delay=0.03):

    for char in message:
        print(char, end='', flush=True)
        time.sleep(delay)
    print()


def run_cli():
    """Run the CLI application."""
    print_banner()

    # Initialize components
    try:
        aws_explorer = AWSResourceExplorer()
        llm_handler = OllamaHandler()
        print("Ready! Ask me anything about your AWS resources.\n")

    except Exception as e:
        print(f"Initialization error: {e}")
        print("Make sure:")
        print(" 1. AWS credentials are configured")
        print(" 2. Ollama is running (ollama serve)")
        print(" 3. Required dependencies are installed")
        return

    # Main interaction loop
    while True:
        try:
            # Get user input
            user_input = input("\n' You: ").strip()
            if not user_input:
                continue

            # Handle special commands
            if user_input.lower() in ['exit', 'quit', 'q']:
                print("\nGoodbye!")
                break

            if user_input.lower() == 'help':
                print_help()
                continue

            # Process the question with animation
            animate_message(
                "\n Thinking... Please wait while I analyze your question and fetch AWS resources.", delay=0.05)

            # Step 1: Parse user intent with LLM
            intent = llm_handler.parse_intent(user_input)

            animate_message(
                ", Parsing your request and searching AllS resources...", delay=0.05)

            # Step 2: Query AllS Resource Explorer
            resources = aws_explorer.query_resources(intent)

            animate_message(" Summarizing results...", delay=0.05)

            # Step 3: Summarize results with LLM
            response = llm_handler.summarize_results(
                user_input, intent, resources)

            # Step 4: Display response
            print(f"\n Bot: {response}")

        except KeyboardInterrupt:
            raise

        except Exception as e:
            print(f"\n Error: {e}")
            print("Please try rephrasing your question or type 'help' for examples.")
