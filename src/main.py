"""
Main entry point for the Mercenary Growth Operator.

This module initializes and runs the autonomous growth operations agent.
"""

# Standard library imports
import asyncio
import logging
import signal
import sys
from datetime import datetime
from typing import Any, Dict, Optional

# Third-party imports  
import click

# Local application imports
from .core.ab_testing import ABTester
from .core.campaign_manager import CampaignManager
from .core.content_scheduler import ContentScheduler
from .core.kpi_tracker import KPITracker
from .core.revenue_optimizer import RevenueOptimizer
from .integrations.analytics import Analytics
from .integrations.email_marketing import EmailMarketing
from .integrations.tiktok_api import TikTokAPI
from .integrations.youtube_api import YouTubeAPI
from .utils.config import ConfigManager
from .utils.logging import configure_logging, get_logger


class GrowthOperator:
    """
    Main growth operator orchestrator class.
    
    Coordinates all growth operations modules and manages the autonomous
    growth strategy execution.
    """
    
    def __init__(self, config_file: Optional[str] = None):
        # Load configuration
        self.config_manager = ConfigManager(config_file)
        self.config = self.config_manager.load_config()
        
        # Configure logging
        configure_logging(
            level=self.config.logging.level,
            log_format=self.config.logging.format,
            log_file=self.config.logging.file,
            max_file_size=self.config.logging.max_file_size,
            backup_count=self.config.logging.backup_count
        )
        
        self.logger = get_logger(__name__)
        self.running = False
        
        # Core modules
        self.campaign_manager: Optional[CampaignManager] = None
        self.ab_tester: Optional[ABTester] = None
        self.kpi_tracker: Optional[KPITracker] = None
        self.content_scheduler: Optional[ContentScheduler] = None
        self.revenue_optimizer: Optional[RevenueOptimizer] = None
        
        # Integration modules
        self.tiktok_api: Optional[TikTokAPI] = None
        self.youtube_api: Optional[YouTubeAPI] = None
        self.email_marketing: Optional[EmailMarketing] = None
        self.analytics: Optional[Analytics] = None
        
        # Background tasks
        self.background_tasks = []
    
    async def initialize(self) -> None:
        """Initialize all growth operator modules"""
        
        self.logger.info("Initializing Mercenary Growth Operator...")
        
        try:
            # Initialize core modules
            self.campaign_manager = CampaignManager(self.config.dict())
            self.ab_tester = ABTester(self.config.dict())
            self.kpi_tracker = KPITracker(self.config.dict())
            self.content_scheduler = ContentScheduler(self.config.dict())
            self.revenue_optimizer = RevenueOptimizer(self.config.dict())
            
            # Initialize integrations
            if self.config.api.tiktok_app_id:
                self.tiktok_api = TikTokAPI(self.config.api.dict())
            
            if self.config.api.youtube_api_key:
                self.youtube_api = YouTubeAPI(self.config.api.dict())
            
            if self.config.api.email_api_key:
                self.email_marketing = EmailMarketing(self.config.api.dict())
            
            self.analytics = Analytics(self.config.dict())
            
            self.logger.info("Growth operator modules initialized successfully")
            
        except Exception as e:
            self.logger.error(f"Failed to initialize growth operator: {e}")
            raise
    
    async def start(self) -> None:
        """Start the autonomous growth operations"""
        
        if self.running:
            self.logger.warning("Growth operator is already running")
            return
        
        self.logger.info("Starting autonomous growth operations...")
        self.running = True
        
        try:
            # Start background tasks
            if self.config.growth.automation_enabled:
                await self._start_background_tasks()
            
            # Start main operation loop
            await self._run_main_loop()
            
        except Exception as e:
            self.logger.error(f"Error during growth operations: {e}")
            await self.stop()
            raise
    
    async def stop(self) -> None:
        """Stop the growth operations gracefully"""
        
        if not self.running:
            return
        
        self.logger.info("Stopping growth operations...")
        self.running = False
        
        # Cancel background tasks
        for task in self.background_tasks:
            if not task.done():
                task.cancel()
        
        # Wait for tasks to complete
        if self.background_tasks:
            await asyncio.gather(*self.background_tasks, return_exceptions=True)
        
        self.logger.info("Growth operations stopped")
    
    async def _start_background_tasks(self) -> None:
        """Start background automation tasks"""
        
        # Campaign optimization task
        self.background_tasks.append(
            asyncio.create_task(self._campaign_optimization_loop())
        )
        
        # A/B test management task
        self.background_tasks.append(
            asyncio.create_task(self._ab_test_management_loop())
        )
        
        # Content publishing task
        self.background_tasks.append(
            asyncio.create_task(self._content_publishing_loop())
        )
        
        # KPI monitoring task
        self.background_tasks.append(
            asyncio.create_task(self._kpi_monitoring_loop())
        )
        
        # Revenue optimization task
        self.background_tasks.append(
            asyncio.create_task(self._revenue_optimization_loop())
        )
        
        self.logger.info(f"Started {len(self.background_tasks)} background automation tasks")
    
    async def _run_main_loop(self) -> None:
        """Main operation loop"""
        
        while self.running:
            try:
                # Execute daily growth strategy
                await self._execute_daily_strategy()
                
                # Generate daily report
                await self._generate_daily_report()
                
                # Sleep until next execution
                await asyncio.sleep(3600)  # 1 hour intervals
                
            except Exception as e:
                self.logger.error(f"Error in main loop: {e}")
                await asyncio.sleep(300)  # 5 minute delay on error
    
    async def _execute_daily_strategy(self) -> None:
        """Execute the daily growth strategy"""
        
        self.logger.info("Executing daily growth strategy...")
        
        # Check and optimize active campaigns
        if self.campaign_manager:
            await self.campaign_manager.optimize_campaigns()
        
        # Process content publishing queue
        if self.content_scheduler:
            await self.content_scheduler.process_publishing_queue()
        
        # Update KPI metrics
        if self.kpi_tracker and self.analytics:
            # Collect latest metrics from all sources
            await self._update_kpi_metrics()
        
        # Check for revenue optimization opportunities
        if self.revenue_optimizer:
            # Analyze pricing and offers for optimization
            await self._check_revenue_optimization()
    
    async def _campaign_optimization_loop(self) -> None:
        """Background task for campaign optimization"""
        
        while self.running:
            try:
                if self.campaign_manager:
                    results = await self.campaign_manager.optimize_campaigns()
                    if results.get('campaigns_paused', 0) > 0 or results.get('campaigns_optimized', 0) > 0:
                        self.logger.info(f"Campaign optimization: {results}")
                
                await asyncio.sleep(1800)  # 30 minutes
                
            except Exception as e:
                self.logger.error(f"Campaign optimization error: {e}")
                await asyncio.sleep(600)  # 10 minutes on error
    
    async def _ab_test_management_loop(self) -> None:
        """Background task for A/B test management"""
        
        while self.running:
            try:
                if self.ab_tester:
                    results = await self.ab_tester.run_automated_analysis()
                    if results.get('tests_completed', 0) > 0:
                        self.logger.info(f"A/B test analysis: {results}")
                
                await asyncio.sleep(3600)  # 1 hour
                
            except Exception as e:
                self.logger.error(f"A/B test management error: {e}")
                await asyncio.sleep(600)
    
    async def _content_publishing_loop(self) -> None:
        """Background task for content publishing"""
        
        while self.running:
            try:
                if self.content_scheduler:
                    results = await self.content_scheduler.process_publishing_queue()
                    if results.get('published_count', 0) > 0:
                        self.logger.info(f"Content publishing: {results}")
                
                await asyncio.sleep(900)  # 15 minutes
                
            except Exception as e:
                self.logger.error(f"Content publishing error: {e}")
                await asyncio.sleep(300)
    
    async def _kpi_monitoring_loop(self) -> None:
        """Background task for KPI monitoring"""
        
        while self.running:
            try:
                if self.kpi_tracker:
                    # Generate dashboard data
                    dashboard = await self.kpi_tracker.get_dashboard_data()
                    
                    # Check for alerts
                    alerts = dashboard.get('alerts', [])
                    if alerts:
                        self.logger.warning(f"KPI alerts detected: {len(alerts)} active alerts")
                
                await asyncio.sleep(600)  # 10 minutes
                
            except Exception as e:
                self.logger.error(f"KPI monitoring error: {e}")
                await asyncio.sleep(300)
    
    async def _revenue_optimization_loop(self) -> None:
        """Background task for revenue optimization"""
        
        while self.running:
            try:
                if self.revenue_optimizer:
                    # Generate revenue forecast
                    forecast = await self.revenue_optimizer.generate_revenue_forecast()
                    
                    # Log progress toward targets
                    summary = forecast.get('summary', {})
                    if summary:
                        self.logger.info(f"Revenue forecast: ${summary.get('total_projected_revenue', 0):,.2f} projected")
                
                await asyncio.sleep(86400)  # 24 hours
                
            except Exception as e:
                self.logger.error(f"Revenue optimization error: {e}")
                await asyncio.sleep(3600)
    
    async def _update_kpi_metrics(self) -> None:
        """Update KPI metrics from all sources"""
        
        # This would collect metrics from:
        # - TikTok analytics
        # - YouTube analytics  
        # - Email marketing stats
        # - Revenue data
        # - Website analytics
        
        # Placeholder implementation
        self.logger.debug("Updating KPI metrics from all sources...")
    
    async def _check_revenue_optimization(self) -> None:
        """Check for revenue optimization opportunities"""
        
        # This would:
        # - Analyze pricing performance
        # - Check conversion funnels
        # - Identify upselling opportunities
        # - Optimize offer ladder
        
        self.logger.debug("Checking revenue optimization opportunities...")
    
    async def _generate_daily_report(self) -> None:
        """Generate and send daily performance report"""
        
        try:
            report_data = {
                'date': datetime.now().strftime('%Y-%m-%d'),
                'campaigns': {},
                'ab_tests': {},
                'kpis': {},
                'revenue': {},
                'content': {}
            }
            
            # Collect data from all modules
            if self.campaign_manager:
                report_data['campaigns'] = await self.campaign_manager.get_active_campaigns()
            
            if self.ab_tester:
                report_data['ab_tests'] = await self.ab_tester.get_active_tests()
            
            if self.kpi_tracker:
                report_data['kpis'] = await self.kpi_tracker.get_dashboard_data()
            
            # Log daily summary
            self.logger.info(f"Daily report generated: {len(report_data['campaigns'])} active campaigns, "
                           f"{len(report_data['ab_tests'])} active tests")
            
        except Exception as e:
            self.logger.error(f"Failed to generate daily report: {e}")
    
    def _setup_signal_handlers(self) -> None:
        """Setup signal handlers for graceful shutdown"""
        
        def signal_handler(signum, frame):
            self.logger.info(f"Received signal {signum}, initiating graceful shutdown...")
            asyncio.create_task(self.stop())
        
        signal.signal(signal.SIGINT, signal_handler)
        signal.signal(signal.SIGTERM, signal_handler)


@click.group()
@click.option('--config', '-c', help='Configuration file path')
@click.option('--debug', is_flag=True, help='Enable debug mode')
@click.pass_context
def cli(ctx, config, debug):
    """Mercenary Growth Operator - Autonomous Multi-Channel Growth Agent"""
    ctx.ensure_object(dict)
    ctx.obj['config'] = config
    ctx.obj['debug'] = debug


@cli.command()
@click.option('--host', default='localhost', help='Host to bind to')
@click.option('--port', default=8000, help='Port to bind to')
@click.pass_context
def run(ctx, host, port):
    """Run the growth operator"""
    
    async def main():
        operator = GrowthOperator(ctx.obj.get('config'))
        operator._setup_signal_handlers()
        
        try:
            await operator.initialize()
            await operator.start()
        except KeyboardInterrupt:
            await operator.stop()
        except Exception as e:
            logging.error(f"Growth operator failed: {e}")
            return 1
        
        return 0
    
    # Run the async main function
    exit_code = asyncio.run(main())
    sys.exit(exit_code)


@cli.command()
@click.pass_context
def status(ctx):
    """Check growth operator status"""
    click.echo("Growth operator status checking not implemented yet")


@cli.command()
@click.option('--campaign-id', help='Campaign ID to analyze')
@click.pass_context  
def analyze(ctx, campaign_id):
    """Analyze campaign performance"""
    click.echo(f"Analyzing campaign: {campaign_id}")


if __name__ == '__main__':
    cli()