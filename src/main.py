"""
Feedback Analysis System - Main Entry Point
===========================================
Command-line interface for the Intelligent User Feedback Analysis System.

Usage:
    python main.py process --reviews data/input/app_store_reviews.csv \\
                          --emails data/input/support_emails.csv \\
                          --output data/output
    
    python main.py ui
    
    python main.py validate --tickets data/output/generated_tickets.csv
"""

import os
import sys
import argparse
import logging
from pathlib import Path

# Add src to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from agents.feedback_agents import FeedbackAnalysisCrew
from providers.llm_provider import LLMProviderFactory, get_llm
from utils.helpers import load_csv_safe, calculate_statistics, format_datetime

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler('feedback_analysis.log')
    ]
)
logger = logging.getLogger(__name__)


def setup_environment():
    """Setup environment variables and directories."""
    # Create output directories
    base_dir = Path(__file__).parent.parent
    output_dir = base_dir / "data" / "output"
    output_dir.mkdir(parents=True, exist_ok=True)
    
    # Set default environment variables if not set
    if not os.getenv("LLM_PROVIDER"):
        os.environ["LLM_PROVIDER"] = "ollama"
    if not os.getenv("LLM_MODEL"):
        os.environ["LLM_MODEL"] = "llama3.2"
    
    logger.info(f"Environment setup complete. Output directory: {output_dir}")


def cmd_process(args):
    """Process feedback command."""
    logger.info("Starting feedback processing")
    
    # Validate input files
    if not os.path.exists(args.reviews):
        logger.error(f"Reviews file not found: {args.reviews}")
        return 1
    
    if not os.path.exists(args.emails):
        logger.error(f"Emails file not found: {args.emails}")
        return 1
    
    # Create output directory
    os.makedirs(args.output, exist_ok=True)
    
    # Initialize crew
    try:
        crew = FeedbackAnalysisCrew()
        logger.info("CrewAI agents initialized successfully")
    except Exception as e:
        logger.error(f"Failed to initialize agents: {e}")
        return 1
    
    # Process feedback
    try:
        results = crew.process_feedback(
            app_reviews_path=args.reviews,
            support_emails_path=args.emails,
            output_dir=args.output
        )
        
        logger.info("Processing complete!")
        logger.info(f"Total feedback items: {results.get('total_feedback', 0)}")
        logger.info(f"Total tickets generated: {results.get('total_tickets', 0)}")
        logger.info(f"Duration: {results.get('duration_seconds', 0):.2f} seconds")
        
        # Print summary
        print("\n" + "=" * 60)
        print("PROCESSING COMPLETE")
        print("=" * 60)
        print(f"Total Feedback Items: {results.get('total_feedback', 0)}")
        print(f"Tickets Generated: {results.get('total_tickets', 0)}")
        print(f"Duration: {results.get('duration_seconds', 0):.2f} seconds")
        print(f"Output Directory: {args.output}")
        print("=" * 60)
        
        # Show statistics if verbose
        if args.verbose:
            stats = crew.get_statistics()
            print("\nStatistics:")
            print(f"  By Category: {stats.get('by_category', {})}")
            print(f"  By Priority: {stats.get('by_priority', {})}")
        
        return 0
        
    except Exception as e:
        logger.error(f"Processing failed: {e}")
        import traceback
        logger.error(traceback.format_exc())
        return 1


def cmd_ui(args):
    """Launch Streamlit UI."""
    logger.info("Launching Streamlit UI")
    
    import subprocess
    
    ui_file = Path(__file__).parent / "ui" / "streamlit_app.py"
    
    if not ui_file.exists():
        logger.error(f"UI file not found: {ui_file}")
        return 1
    
    cmd = ["streamlit", "run", str(ui_file)]
    
    if args.port:
        cmd.extend(["--server.port", str(args.port)])
    
    if args.no_browser:
        cmd.append("--server.headless=true")
    
    try:
        subprocess.run(cmd)
        return 0
    except KeyboardInterrupt:
        logger.info("UI stopped by user")
        return 0
    except Exception as e:
        logger.error(f"Failed to launch UI: {e}")
        return 1


def cmd_validate(args):
    """Validate generated tickets."""
    logger.info(f"Validating tickets: {args.tickets}")
    
    df = load_csv_safe(args.tickets)
    
    if df is None:
        logger.error(f"Failed to load tickets file: {args.tickets}")
        return 1
    
    print("\n" + "=" * 60)
    print("TICKET VALIDATION REPORT")
    print("=" * 60)
    print(f"File: {args.tickets}")
    print(f"Total Tickets: {len(df)}")
    
    # Calculate statistics
    tickets_list = df.to_dict('records')
    stats = calculate_statistics(tickets_list)
    
    print(f"\nBy Category:")
    for cat, count in stats.get('by_category', {}).items():
        print(f"  {cat}: {count}")
    
    print(f"\nBy Priority:")
    for pri, count in stats.get('by_priority', {}).items():
        print(f"  {pri}: {count}")
    
    print(f"\nBy Status:")
    for status, count in stats.get('by_status', {}).items():
        print(f"  {status}: {count}")
    
    if 'reviewed' in df.columns:
        reviewed_pct = stats.get('reviewed_percentage', 0)
        print(f"\nReviewed: {reviewed_pct:.1f}%")
    
    print("=" * 60)
    
    return 0


def cmd_test_provider(args):
    """Test LLM provider connection."""
    provider = args.provider or os.getenv("LLM_PROVIDER", "ollama")
    
    print("\n" + "=" * 60)
    print(f"TESTING LLM PROVIDER: {provider.upper()}")
    print("=" * 60)
    
    try:
        llm = get_llm(provider)
        print(f"✓ Provider initialized: {provider}")
        
        # Test generation
        print("\nTesting text generation...")
        response = llm.generate("What is 2+2? Answer in one word.")
        
        if response.success:
            print(f"✓ Generation successful")
            print(f"  Model: {response.model}")
            print(f"  Response: {response.content}")
            print(f"  Usage: {response.usage}")
        else:
            print(f"✗ Generation failed: {response.error_message}")
            return 1
        
        print("\n" + "=" * 60)
        print("ALL TESTS PASSED")
        print("=" * 60)
        return 0
        
    except Exception as e:
        print(f"✗ Provider test failed: {e}")
        return 1


def cmd_demo(args):
    """Run demo with sample data."""
    logger.info("Running demo with sample data")
    
    base_dir = Path(__file__).parent.parent
    
    reviews_path = base_dir / "data" / "input" / "app_store_reviews.csv"
    emails_path = base_dir / "data" / "input" / "support_emails.csv"
    output_path = base_dir / "data" / "output"
    
    if not reviews_path.exists():
        logger.error(f"Demo reviews file not found: {reviews_path}")
        return 1
    
    if not emails_path.exists():
        logger.error(f"Demo emails file not found: {emails_path}")
        return 1
    
    print("\n" + "=" * 60)
    print("RUNNING DEMO")
    print("=" * 60)
    print(f"Reviews: {reviews_path}")
    print(f"Emails: {emails_path}")
    print(f"Output: {output_path}")
    print("=" * 60 + "\n")
    
    # Create mock args
    class MockArgs:
        reviews = str(reviews_path)
        emails = str(emails_path)
        output = str(output_path)
        verbose = True
    
    return cmd_process(MockArgs())


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description="Intelligent User Feedback Analysis System",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Process feedback files
  python main.py process --reviews data/input/reviews.csv --emails data/input/emails.csv
  
  # Launch UI
  python main.py ui --port 8501
  
  # Validate tickets
  python main.py validate --tickets data/output/generated_tickets.csv
  
  # Test provider
  python main.py test-provider --provider ollama
  
  # Run demo
  python main.py demo
        """
    )
    
    subparsers = parser.add_subparsers(dest='command', help='Available commands')
    
    # Process command
    process_parser = subparsers.add_parser('process', help='Process feedback files')
    process_parser.add_argument('--reviews', required=True, help='Path to app reviews CSV')
    process_parser.add_argument('--emails', required=True, help='Path to support emails CSV')
    process_parser.add_argument('--output', default='data/output', help='Output directory')
    process_parser.add_argument('-v', '--verbose', action='store_true', help='Verbose output')
    
    # UI command
    ui_parser = subparsers.add_parser('ui', help='Launch Streamlit UI')
    ui_parser.add_argument('--port', type=int, help='Port number')
    ui_parser.add_argument('--no-browser', action='store_true', help='Don\'t open browser')
    
    # Validate command
    validate_parser = subparsers.add_parser('validate', help='Validate generated tickets')
    validate_parser.add_argument('--tickets', required=True, help='Path to tickets CSV')
    
    # Test provider command
    test_parser = subparsers.add_parser('test-provider', help='Test LLM provider')
    test_parser.add_argument('--provider', help='Provider name (gemini, gpt, ollama, lm_studio)')
    
    # Demo command
    demo_parser = subparsers.add_parser('demo', help='Run demo with sample data')
    
    args = parser.parse_args()
    
    # Setup environment
    setup_environment()
    
    # Route to command handler
    if args.command == 'process':
        return cmd_process(args)
    elif args.command == 'ui':
        return cmd_ui(args)
    elif args.command == 'validate':
        return cmd_validate(args)
    elif args.command == 'test-provider':
        return cmd_test_provider(args)
    elif args.command == 'demo':
        return cmd_demo(args)
    else:
        parser.print_help()
        return 0


if __name__ == "__main__":
    sys.exit(main())
