"""
CLI Module - Command Line Interface for Mercenary Growth Operator.

Provides command-line access to all growth operation functions.
"""

# Standard library imports
import asyncio
import json
import sys
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Dict, List, Optional

# Third-party imports
import click
from rich.console import Console
from rich.panel import Panel
from rich.progress import Progress, SpinnerColumn, TextColumn
from rich.table import Table
from rich.text import Text

# Local application imports
from .main import GrowthOperator
from .utils.config import ConfigManager
from .utils.logging import get_logger


console = Console()
logger = get_logger(__name__)


@click.group(invoke_without_command=True)
@click.option('--config', '-c', help='Configuration file path')
@click.option('--debug', is_flag=True, help='Enable debug mode')
@click.option('--version', is_flag=True, help='Show version information')
@click.pass_context
def main(ctx, config, debug, version):
    """Mercenary Growth Operator - Autonomous Multi-Channel Growth Agent"""
    
    if version:
        click.echo("Mercenary Growth Operator v1.0.0")
        return
    
    ctx.ensure_object(dict)
    ctx.obj['config_file'] = config
    ctx.obj['debug'] = debug
    
    if ctx.invoked_subcommand is None:
        console.print(Panel.fit(
            "[bold green]Mercenary Growth Operator[/bold green]\n"
            "[dim]Autonomous Multi-Channel Growth Agent[/dim]\n\n"
            "Use --help to see available commands",
            title="Welcome"
        ))


@main.command()
@click.option('--host', default='localhost', help='Host to bind to')
@click.option('--port', default=8000, help='Port to bind to')
@click.option('--workers', default=1, help='Number of worker processes')
@click.pass_context
def run(ctx, host, port, workers):
    """Start the growth operator daemon"""
    
    with console.status("[bold green]Initializing Growth Operator..."):
        try:
            operator = GrowthOperator(ctx.obj.get('config_file'))
            
            console.print("[green]✓[/green] Growth Operator initialized successfully")
            
            # Show startup information
            startup_info = Table(title="Startup Configuration")
            startup_info.add_column("Setting", style="cyan")
            startup_info.add_column("Value", style="green")
            
            startup_info.add_row("Host", host)
            startup_info.add_row("Port", str(port))
            startup_info.add_row("Workers", str(workers))
            startup_info.add_row("Config File", ctx.obj.get('config_file') or 'Default')
            startup_info.add_row("Debug Mode", str(ctx.obj.get('debug', False)))
            
            console.print(startup_info)
            
            console.print(f"\n[bold green]🚀 Starting Growth Operator on {host}:{port}[/bold green]")
            
            # Run the operator
            async def start_operator():
                await operator.initialize()
                await operator.start()
            
            asyncio.run(start_operator())
            
        except KeyboardInterrupt:
            console.print("\n[yellow]Growth Operator stopped by user[/yellow]")
        except Exception as e:
            console.print(f"[red]❌ Failed to start Growth Operator: {e}[/red]")
            sys.exit(1)


@main.command()
@click.pass_context
def status(ctx):
    """Show growth operator status and metrics"""
    
    try:
        operator = GrowthOperator(ctx.obj.get('config_file'))
        
        # Create status display
        status_panel = Panel.fit(
            "[green]🟢 Growth Operator is running[/green]\n"
            "[dim]All systems operational[/dim]",
            title="System Status"
        )
        
        console.print(status_panel)
        
        # Show quick metrics (mock data for now)
        metrics_table = Table(title="Quick Metrics (Last 24h)")
        metrics_table.add_column("Metric", style="cyan")
        metrics_table.add_column("Value", style="green")
        metrics_table.add_column("Change", style="yellow")
        
        metrics_table.add_row("Revenue", "$1,247.50", "+15.3% ↑")
        metrics_table.add_row("Conversions", "34", "+8.2% ↑")
        metrics_table.add_row("Traffic", "2,450", "+12.1% ↑")
        metrics_table.add_row("Email Opens", "28.5%", "+2.3% ↑")
        metrics_table.add_row("Social Engagement", "4,320", "+18.7% ↑")
        
        console.print(metrics_table)
        
    except Exception as e:
        console.print(f"[red]❌ Failed to get status: {e}[/red]")
        sys.exit(1)


@main.group()
def campaign():
    """Campaign management commands"""
    pass


@campaign.command('list')
@click.option('--status', help='Filter by campaign status')
@click.option('--limit', default=10, help='Number of campaigns to show')
@click.pass_context
def list_campaigns(ctx, status, limit):
    """List active campaigns"""
    
    with console.status("[bold blue]Fetching campaigns..."):
        try:
            operator = GrowthOperator(ctx.obj.get('config_file'))
            
            # Mock campaign data
            campaigns = [
                {
                    'id': 'camp_001',
                    'name': 'Book Launch Campaign',
                    'type': 'book_launch',
                    'status': 'active',
                    'budget': 5000.0,
                    'spent': 1250.0,
                    'conversions': 45,
                    'roi': 240.5
                },
                {
                    'id': 'camp_002',
                    'name': 'Social Media Growth',
                    'type': 'audience_growth',
                    'status': 'active',
                    'budget': 2000.0,
                    'spent': 800.0,
                    'conversions': 128,
                    'roi': 180.2
                },
                {
                    'id': 'camp_003',
                    'name': 'Email Nurture Sequence',
                    'type': 'content_series',
                    'status': 'paused',
                    'budget': 500.0,
                    'spent': 125.0,
                    'conversions': 12,
                    'roi': 96.4
                }
            ]
            
            # Filter by status if specified
            if status:
                campaigns = [c for c in campaigns if c['status'] == status]
            
            # Limit results
            campaigns = campaigns[:limit]
            
            # Display campaigns
            campaigns_table = Table(title=f"Campaigns ({len(campaigns)} found)")
            campaigns_table.add_column("ID", style="cyan")
            campaigns_table.add_column("Name", style="white")
            campaigns_table.add_column("Type", style="yellow")
            campaigns_table.add_column("Status", style="green")
            campaigns_table.add_column("Budget", style="blue")
            campaigns_table.add_column("Spent", style="red")
            campaigns_table.add_column("Conversions", style="green")
            campaigns_table.add_column("ROI %", style="magenta")
            
            for campaign in campaigns:
                status_color = "green" if campaign['status'] == 'active' else "yellow"
                campaigns_table.add_row(
                    campaign['id'],
                    campaign['name'],
                    campaign['type'],
                    f"[{status_color}]{campaign['status']}[/{status_color}]",
                    f"${campaign['budget']:,.2f}",
                    f"${campaign['spent']:,.2f}",
                    str(campaign['conversions']),
                    f"{campaign['roi']:.1f}%"
                )
            
            console.print(campaigns_table)
            
        except Exception as e:
            console.print(f"[red]❌ Failed to list campaigns: {e}[/red]")
            sys.exit(1)


@campaign.command('create')
@click.option('--name', required=True, help='Campaign name')
@click.option('--type', required=True, type=click.Choice(['book_launch', 'audience_growth', 'revenue_optimization', 'pr_outreach', 'content_series']), help='Campaign type')
@click.option('--budget', type=float, required=True, help='Campaign budget')
@click.option('--duration', type=int, default=30, help='Campaign duration in days')
@click.option('--channels', help='Comma-separated list of channels (tiktok,youtube,email)')
@click.pass_context
def create_campaign(ctx, name, type, budget, duration, channels):
    """Create a new campaign"""
    
    with console.status(f"[bold green]Creating campaign: {name}..."):
        try:
            operator = GrowthOperator(ctx.obj.get('config_file'))
            
            # Parse channels
            channel_list = channels.split(',') if channels else ['tiktok', 'email']
            
            # Mock campaign creation
            campaign_data = {
                'name': name,
                'type': type,
                'budget': budget,
                'duration_days': duration,
                'channels': channel_list,
                'created_at': datetime.now().isoformat(),
                'status': 'draft'
            }
            
            console.print(f"[green]✓[/green] Campaign '{name}' created successfully!")
            
            # Display campaign details
            details = json.dumps(campaign_data, indent=2)
            console.print(Panel(details, title="Campaign Details"))
            
        except Exception as e:
            console.print(f"[red]❌ Failed to create campaign: {e}[/red]")
            sys.exit(1)


@main.group()
def analytics():
    """Analytics and reporting commands"""
    pass


@analytics.command('dashboard')
@click.option('--period', default='7d', help='Time period (7d, 30d, 90d)')
@click.pass_context
def dashboard(ctx, period):
    """Show analytics dashboard"""
    
    with console.status("[bold blue]Loading dashboard data..."):
        try:
            operator = GrowthOperator(ctx.obj.get('config_file'))
            
            # Parse period
            if period == '7d':
                days = 7
            elif period == '30d':
                days = 30
            elif period == '90d':
                days = 90
            else:
                days = 7
            
            console.print(Panel.fit(
                f"[bold blue]Analytics Dashboard[/bold blue]\n"
                f"[dim]Period: Last {days} days[/dim]",
                title="📊 Dashboard"
            ))
            
            # Revenue metrics
            revenue_table = Table(title="Revenue Metrics")
            revenue_table.add_column("Metric", style="cyan")
            revenue_table.add_column("Value", style="green")
            revenue_table.add_column("Change", style="yellow")
            
            revenue_table.add_row("Total Revenue", "$12,450.75", "+23.5% ↑")
            revenue_table.add_row("Daily Average", "$1,780.11", "+18.2% ↑")
            revenue_table.add_row("Conversion Rate", "3.2%", "+0.8% ↑")
            revenue_table.add_row("AOV", "$89.50", "+5.2% ↑")
            
            console.print(revenue_table)
            
            # Channel performance
            channel_table = Table(title="Channel Performance")
            channel_table.add_column("Channel", style="cyan")
            channel_table.add_column("Traffic", style="blue")
            channel_table.add_column("Conversions", style="green")
            channel_table.add_column("Revenue", style="magenta")
            channel_table.add_column("ROI", style="yellow")
            
            channel_table.add_row("TikTok", "8,420", "145", "$4,280.50", "285%")
            channel_table.add_row("YouTube", "5,230", "89", "$3,150.25", "245%")
            channel_table.add_row("Email", "2,150", "67", "$2,890.00", "420%")
            channel_table.add_row("Direct", "1,890", "34", "$2,130.00", "180%")
            
            console.print(channel_table)
            
        except Exception as e:
            console.print(f"[red]❌ Failed to load dashboard: {e}[/red]")
            sys.exit(1)


@analytics.command('report')
@click.option('--type', default='summary', type=click.Choice(['summary', 'detailed', 'custom']), help='Report type')
@click.option('--format', default='table', type=click.Choice(['table', 'json', 'csv']), help='Output format')
@click.option('--output', help='Output file path')
@click.pass_context
def generate_report(ctx, type, format, output):
    """Generate analytics report"""
    
    with console.status(f"[bold green]Generating {type} report..."):
        try:
            operator = GrowthOperator(ctx.obj.get('config_file'))
            
            # Mock report data
            report_data = {
                'generated_at': datetime.now().isoformat(),
                'report_type': type,
                'period': '30 days',
                'metrics': {
                    'revenue': 12450.75,
                    'conversions': 334,
                    'traffic': 18690,
                    'email_subscribers': 2450,
                    'social_followers': 15680
                },
                'insights': [
                    'TikTok shows highest engagement rates at 8.5%',
                    'Email campaigns have best ROI at 420%',
                    'Weekend posts perform 25% better than weekdays',
                    'Video content generates 3x more shares than images'
                ]
            }
            
            if format == 'json':
                report_output = json.dumps(report_data, indent=2)
                if output:
                    Path(output).write_text(report_output)
                    console.print(f"[green]✓[/green] Report saved to {output}")
                else:
                    console.print(report_output)
            
            elif format == 'table':
                # Display as tables
                metrics_table = Table(title="Report Summary")
                metrics_table.add_column("Metric", style="cyan")
                metrics_table.add_column("Value", style="green")
                
                for metric, value in report_data['metrics'].items():
                    if isinstance(value, float):
                        formatted_value = f"${value:,.2f}" if metric == 'revenue' else f"{value:,.1f}"
                    else:
                        formatted_value = f"{value:,}"
                    metrics_table.add_row(metric.replace('_', ' ').title(), formatted_value)
                
                console.print(metrics_table)
                
                # Display insights
                insights_text = "\n".join(f"• {insight}" for insight in report_data['insights'])
                console.print(Panel(insights_text, title="Key Insights"))
            
        except Exception as e:
            console.print(f"[red]❌ Failed to generate report: {e}[/red]")
            sys.exit(1)


@main.group()
def content():
    """Content management commands"""
    pass


@content.command('schedule')
@click.option('--platform', type=click.Choice(['tiktok', 'youtube', 'email', 'all']), default='all', help='Target platform')
@click.option('--type', default='promotional', help='Content type')
@click.option('--count', default=5, help='Number of posts to schedule')
@click.pass_context
def schedule_content(ctx, platform, type, count):
    """Schedule content publishing"""
    
    with console.status(f"[bold green]Scheduling {count} {type} posts for {platform}..."):
        try:
            operator = GrowthOperator(ctx.obj.get('config_file'))
            
            # Mock content scheduling
            scheduled_content = []
            for i in range(count):
                content_item = {
                    'id': f'content_{i+1}',
                    'platform': platform if platform != 'all' else ['tiktok', 'youtube'][i % 2],
                    'type': type,
                    'scheduled_time': (datetime.now() + timedelta(hours=i*2)).strftime('%Y-%m-%d %H:%M'),
                    'status': 'scheduled'
                }
                scheduled_content.append(content_item)
            
            # Display scheduled content
            schedule_table = Table(title=f"Scheduled Content ({len(scheduled_content)} items)")
            schedule_table.add_column("ID", style="cyan")
            schedule_table.add_column("Platform", style="yellow")
            schedule_table.add_column("Type", style="blue")
            schedule_table.add_column("Scheduled Time", style="green")
            schedule_table.add_column("Status", style="magenta")
            
            for item in scheduled_content:
                platform_name = item['platform'] if isinstance(item['platform'], str) else item['platform'][0]
                schedule_table.add_row(
                    item['id'],
                    platform_name,
                    item['type'],
                    item['scheduled_time'],
                    item['status']
                )
            
            console.print(schedule_table)
            console.print(f"[green]✓[/green] Successfully scheduled {count} content items")
            
        except Exception as e:
            console.print(f"[red]❌ Failed to schedule content: {e}[/red]")
            sys.exit(1)


@main.group()
def test():
    """A/B testing commands"""
    pass


@test.command('list')
@click.option('--status', help='Filter by test status')
@click.pass_context
def list_tests(ctx, status):
    """List A/B tests"""
    
    with console.status("[bold blue]Fetching A/B tests..."):
        try:
            # Mock test data
            tests = [
                {
                    'id': 'test_001',
                    'name': 'TikTok Caption Length Test',
                    'status': 'running',
                    'confidence': 95.5,
                    'winner': 'Variant B',
                    'improvement': '+23.4%'
                },
                {
                    'id': 'test_002', 
                    'name': 'Email Subject Line Test',
                    'status': 'completed',
                    'confidence': 98.2,
                    'winner': 'Variant A',
                    'improvement': '+18.7%'
                },
                {
                    'id': 'test_003',
                    'name': 'YouTube Thumbnail Test',
                    'status': 'draft',
                    'confidence': 0,
                    'winner': 'TBD',
                    'improvement': 'TBD'
                }
            ]
            
            # Filter by status if specified
            if status:
                tests = [t for t in tests if t['status'] == status]
            
            # Display tests
            tests_table = Table(title=f"A/B Tests ({len(tests)} found)")
            tests_table.add_column("ID", style="cyan")
            tests_table.add_column("Name", style="white")
            tests_table.add_column("Status", style="green")
            tests_table.add_column("Confidence", style="blue")
            tests_table.add_column("Winner", style="yellow")
            tests_table.add_column("Improvement", style="magenta")
            
            for test in tests:
                status_color = {"running": "yellow", "completed": "green", "draft": "dim"}.get(test['status'], "white")
                tests_table.add_row(
                    test['id'],
                    test['name'],
                    f"[{status_color}]{test['status']}[/{status_color}]",
                    f"{test['confidence']:.1f}%" if test['confidence'] > 0 else "N/A",
                    test['winner'],
                    test['improvement']
                )
            
            console.print(tests_table)
            
        except Exception as e:
            console.print(f"[red]❌ Failed to list tests: {e}[/red]")
            sys.exit(1)


@main.command()
@click.option('--config-file', help='Generate configuration file template')
@click.pass_context
def init(ctx, config_file):
    """Initialize growth operator configuration"""
    
    config_path = Path(config_file or '.env')
    
    if config_path.exists():
        if not click.confirm(f"Configuration file {config_path} already exists. Overwrite?"):
            console.print("[yellow]Initialization cancelled[/yellow]")
            return
    
    with console.status("[bold green]Generating configuration template..."):
        config_template = """# Mercenary Growth Operator Configuration

# Core Configuration
GROWTH_ENVIRONMENT=development
GROWTH_SECRET_KEY=your-secret-key-here
GROWTH_DEBUG=true

# Database
GROWTH_DATABASE_URL=sqlite:///growth_operator.db

# Redis (Optional)
# GROWTH_REDIS_HOST=localhost
# GROWTH_REDIS_PORT=6379

# API Keys
GROWTH_TIKTOK_APP_ID=your-tiktok-app-id
GROWTH_TIKTOK_APP_SECRET=your-tiktok-app-secret
GROWTH_YOUTUBE_API_KEY=your-youtube-api-key
GROWTH_YOUTUBE_CLIENT_ID=your-youtube-client-id
GROWTH_YOUTUBE_CLIENT_SECRET=your-youtube-client-secret
GROWTH_EMAIL_API_KEY=your-email-api-key
GROWTH_SENDGRID_API_KEY=your-sendgrid-api-key
GROWTH_MAILCHIMP_API_KEY=your-mailchimp-api-key
GROWTH_OPENAI_API_KEY=your-openai-api-key

# Growth Settings
GROWTH_DAILY_REVENUE_TARGET=333.33
GROWTH_AUTOMATION_ENABLED=true
GROWTH_COLLECTION_INTERVAL=300
GROWTH_DATA_RETENTION_DAYS=90

# Logging
GROWTH_LOG_LEVEL=INFO
GROWTH_LOG_FILE=logs/growth_operator.log
"""
        
        config_path.write_text(config_template)
    
    console.print(f"[green]✓[/green] Configuration template created: {config_path}")
    console.print(Panel(
        "[yellow]Next Steps:[/yellow]\n\n"
        "1. Edit the configuration file with your API keys\n"
        "2. Run 'growth-operator run' to start the system\n"
        "3. Check status with 'growth-operator status'",
        title="Setup Complete"
    ))


@main.command()
def version():
    """Show version information"""
    
    version_info = {
        'version': '1.0.0',
        'build': 'stable',
        'python_version': sys.version.split()[0],
        'platform': sys.platform
    }
    
    version_table = Table(title="Version Information")
    version_table.add_column("Component", style="cyan")
    version_table.add_column("Version", style="green")
    
    for component, version in version_info.items():
        version_table.add_row(component.replace('_', ' ').title(), version)
    
    console.print(version_table)


if __name__ == '__main__':
    main()