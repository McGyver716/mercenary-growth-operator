"""
Campaign Manager - Core orchestration for multi-channel marketing campaigns.

Handles campaign lifecycle management, resource allocation, and cross-channel coordination.
"""

import asyncio
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any
from dataclasses import dataclass, field
from enum import Enum
from uuid import uuid4

from ..utils.logging import get_logger
from ..utils.exceptions import CampaignError, ValidationError


class CampaignStatus(Enum):
    DRAFT = "draft"
    ACTIVE = "active"
    PAUSED = "paused"
    COMPLETED = "completed"
    FAILED = "failed"


class CampaignType(Enum):
    BOOK_LAUNCH = "book_launch"
    AUDIENCE_GROWTH = "audience_growth"
    REVENUE_OPTIMIZATION = "revenue_optimization"
    PR_OUTREACH = "pr_outreach"
    CONTENT_SERIES = "content_series"


@dataclass
class CampaignMetrics:
    """Metrics tracking for campaign performance"""
    impressions: int = 0
    clicks: int = 0
    conversions: int = 0
    revenue: float = 0.0
    cost: float = 0.0
    email_signups: int = 0
    social_follows: int = 0
    engagement_rate: float = 0.0
    
    @property
    def ctr(self) -> float:
        """Click-through rate"""
        return (self.clicks / self.impressions * 100) if self.impressions > 0 else 0.0
    
    @property
    def conversion_rate(self) -> float:
        """Conversion rate"""
        return (self.conversions / self.clicks * 100) if self.clicks > 0 else 0.0
    
    @property
    def roi(self) -> float:
        """Return on investment"""
        return ((self.revenue - self.cost) / self.cost * 100) if self.cost > 0 else 0.0
    
    @property
    def cost_per_conversion(self) -> float:
        """Cost per conversion"""
        return (self.cost / self.conversions) if self.conversions > 0 else 0.0


@dataclass
class Campaign:
    """Core campaign data structure"""
    id: str = field(default_factory=lambda: str(uuid4()))
    name: str = ""
    campaign_type: CampaignType = CampaignType.AUDIENCE_GROWTH
    status: CampaignStatus = CampaignStatus.DRAFT
    channels: List[str] = field(default_factory=list)
    start_date: datetime = field(default_factory=datetime.now)
    end_date: Optional[datetime] = None
    budget: float = 0.0
    target_audience: Dict[str, Any] = field(default_factory=dict)
    objectives: Dict[str, Any] = field(default_factory=dict)
    creative_assets: List[Dict[str, Any]] = field(default_factory=list)
    metrics: CampaignMetrics = field(default_factory=CampaignMetrics)
    notes: str = ""
    created_at: datetime = field(default_factory=datetime.now)
    updated_at: datetime = field(default_factory=datetime.now)


class CampaignManager:
    """
    Autonomous campaign management system for coordinating multi-channel marketing efforts.
    
    Capabilities:
    - Campaign lifecycle management
    - Resource allocation and budget tracking
    - Cross-channel coordination
    - Performance monitoring and optimization
    - A/B test integration
    """
    
    def __init__(self, config: Dict[str, Any] = None):
        self.config = config or {}
        self.logger = get_logger(__name__)
        self.campaigns: Dict[str, Campaign] = {}
        self.active_campaigns: List[str] = []
        self.campaign_history: List[Dict[str, Any]] = []
        
        # Performance thresholds for automatic optimization
        self.performance_thresholds = {
            'min_ctr': 1.0,  # Minimum 1% CTR
            'min_conversion_rate': 0.5,  # Minimum 0.5% conversion rate
            'max_cost_per_conversion': 50.0,  # Maximum $50 cost per conversion
            'min_roi': 100.0,  # Minimum 100% ROI
        }
        
        self.logger.info("Campaign Manager initialized")
    
    async def create_campaign(
        self, 
        name: str,
        campaign_type: CampaignType,
        channels: List[str],
        budget: float,
        duration_days: int = 30,
        objectives: Dict[str, Any] = None,
        target_audience: Dict[str, Any] = None
    ) -> Campaign:
        """Create a new marketing campaign"""
        
        if not name or not channels or budget <= 0:
            raise ValidationError("Campaign name, channels, and positive budget are required")
        
        campaign = Campaign(
            name=name,
            campaign_type=campaign_type,
            channels=channels,
            budget=budget,
            end_date=datetime.now() + timedelta(days=duration_days),
            objectives=objectives or {},
            target_audience=target_audience or {}
        )
        
        self.campaigns[campaign.id] = campaign
        
        self.logger.info(f"Created campaign: {name} ({campaign.id})")
        return campaign
    
    async def launch_campaign(self, campaign_id: str) -> bool:
        """Launch an active campaign"""
        
        campaign = self.campaigns.get(campaign_id)
        if not campaign:
            raise CampaignError(f"Campaign {campaign_id} not found")
        
        if campaign.status != CampaignStatus.DRAFT:
            raise CampaignError(f"Campaign {campaign_id} cannot be launched from {campaign.status.value} status")
        
        # Validate campaign readiness
        if not await self._validate_campaign_launch(campaign):
            raise CampaignError(f"Campaign {campaign_id} failed launch validation")
        
        campaign.status = CampaignStatus.ACTIVE
        campaign.start_date = datetime.now()
        campaign.updated_at = datetime.now()
        
        self.active_campaigns.append(campaign_id)
        
        # Initialize channel-specific campaigns
        await self._initialize_channel_campaigns(campaign)
        
        self.logger.info(f"Launched campaign: {campaign.name} ({campaign_id})")
        return True
    
    async def pause_campaign(self, campaign_id: str) -> bool:
        """Pause an active campaign"""
        
        campaign = self.campaigns.get(campaign_id)
        if not campaign:
            raise CampaignError(f"Campaign {campaign_id} not found")
        
        if campaign.status != CampaignStatus.ACTIVE:
            raise CampaignError(f"Only active campaigns can be paused")
        
        campaign.status = CampaignStatus.PAUSED
        campaign.updated_at = datetime.now()
        
        if campaign_id in self.active_campaigns:
            self.active_campaigns.remove(campaign_id)
        
        self.logger.info(f"Paused campaign: {campaign.name} ({campaign_id})")
        return True
    
    async def resume_campaign(self, campaign_id: str) -> bool:
        """Resume a paused campaign"""
        
        campaign = self.campaigns.get(campaign_id)
        if not campaign:
            raise CampaignError(f"Campaign {campaign_id} not found")
        
        if campaign.status != CampaignStatus.PAUSED:
            raise CampaignError(f"Only paused campaigns can be resumed")
        
        campaign.status = CampaignStatus.ACTIVE
        campaign.updated_at = datetime.now()
        
        self.active_campaigns.append(campaign_id)
        
        self.logger.info(f"Resumed campaign: {campaign.name} ({campaign_id})")
        return True
    
    async def update_campaign_metrics(
        self, 
        campaign_id: str, 
        metrics_update: Dict[str, Any]
    ) -> bool:
        """Update campaign performance metrics"""
        
        campaign = self.campaigns.get(campaign_id)
        if not campaign:
            raise CampaignError(f"Campaign {campaign_id} not found")
        
        # Update metrics
        for key, value in metrics_update.items():
            if hasattr(campaign.metrics, key):
                setattr(campaign.metrics, key, value)
        
        campaign.updated_at = datetime.now()
        
        # Check for automatic optimization triggers
        await self._check_optimization_triggers(campaign)
        
        self.logger.debug(f"Updated metrics for campaign: {campaign.name}")
        return True
    
    async def get_campaign_performance(self, campaign_id: str) -> Dict[str, Any]:
        """Get comprehensive campaign performance data"""
        
        campaign = self.campaigns.get(campaign_id)
        if not campaign:
            raise CampaignError(f"Campaign {campaign_id} not found")
        
        performance_data = {
            'campaign_id': campaign.id,
            'name': campaign.name,
            'status': campaign.status.value,
            'type': campaign.campaign_type.value,
            'channels': campaign.channels,
            'duration_days': (datetime.now() - campaign.start_date).days,
            'budget_used': campaign.metrics.cost,
            'budget_remaining': max(0, campaign.budget - campaign.metrics.cost),
            'metrics': {
                'impressions': campaign.metrics.impressions,
                'clicks': campaign.metrics.clicks,
                'conversions': campaign.metrics.conversions,
                'revenue': campaign.metrics.revenue,
                'cost': campaign.metrics.cost,
                'email_signups': campaign.metrics.email_signups,
                'social_follows': campaign.metrics.social_follows,
                'ctr': campaign.metrics.ctr,
                'conversion_rate': campaign.metrics.conversion_rate,
                'roi': campaign.metrics.roi,
                'cost_per_conversion': campaign.metrics.cost_per_conversion,
            },
            'objectives_progress': await self._calculate_objectives_progress(campaign),
        }
        
        return performance_data
    
    async def get_active_campaigns(self) -> List[Dict[str, Any]]:
        """Get all active campaigns with summary data"""
        
        active_campaigns = []
        
        for campaign_id in self.active_campaigns:
            campaign = self.campaigns.get(campaign_id)
            if campaign and campaign.status == CampaignStatus.ACTIVE:
                summary = {
                    'id': campaign.id,
                    'name': campaign.name,
                    'type': campaign.campaign_type.value,
                    'channels': campaign.channels,
                    'days_running': (datetime.now() - campaign.start_date).days,
                    'budget_used': campaign.metrics.cost,
                    'budget_remaining': max(0, campaign.budget - campaign.metrics.cost),
                    'roi': campaign.metrics.roi,
                    'conversions': campaign.metrics.conversions,
                }
                active_campaigns.append(summary)
        
        return active_campaigns
    
    async def optimize_campaigns(self) -> Dict[str, Any]:
        """Run automated optimization on all active campaigns"""
        
        optimization_results = {
            'campaigns_optimized': 0,
            'campaigns_paused': 0,
            'budget_redistributed': 0.0,
            'recommendations': []
        }
        
        for campaign_id in self.active_campaigns.copy():
            campaign = self.campaigns.get(campaign_id)
            if not campaign:
                continue
            
            # Check performance against thresholds
            if campaign.metrics.roi < self.performance_thresholds['min_roi']:
                if campaign.metrics.cost > campaign.budget * 0.8:  # 80% budget used
                    await self.pause_campaign(campaign_id)
                    optimization_results['campaigns_paused'] += 1
                    optimization_results['recommendations'].append(
                        f"Paused underperforming campaign: {campaign.name} (ROI: {campaign.metrics.roi:.1f}%)"
                    )
            
            # Budget reallocation for high-performing campaigns
            elif campaign.metrics.roi > self.performance_thresholds['min_roi'] * 2:
                if campaign.metrics.cost < campaign.budget * 0.6:  # Less than 60% budget used
                    # Suggest budget increase
                    optimization_results['recommendations'].append(
                        f"Consider increasing budget for high-performing campaign: {campaign.name} (ROI: {campaign.metrics.roi:.1f}%)"
                    )
        
        self.logger.info(f"Campaign optimization completed: {optimization_results}")
        return optimization_results
    
    async def _validate_campaign_launch(self, campaign: Campaign) -> bool:
        """Validate that a campaign is ready to launch"""
        
        # Check required fields
        if not campaign.name or not campaign.channels:
            return False
        
        # Check budget allocation
        if campaign.budget <= 0:
            return False
        
        # Check that objectives are set
        if not campaign.objectives:
            self.logger.warning(f"Campaign {campaign.name} launching without defined objectives")
        
        # Validate channel availability (would check API connections in real implementation)
        for channel in campaign.channels:
            if not await self._validate_channel_connection(channel):
                self.logger.error(f"Channel {channel} not available for campaign {campaign.name}")
                return False
        
        return True
    
    async def _validate_channel_connection(self, channel: str) -> bool:
        """Validate connection to a specific marketing channel"""
        # In a real implementation, this would test API connections
        # For now, we'll assume all channels are available
        return True
    
    async def _initialize_channel_campaigns(self, campaign: Campaign) -> bool:
        """Initialize campaign activities across all specified channels"""
        
        for channel in campaign.channels:
            try:
                # Initialize channel-specific campaign logic
                await self._setup_channel_campaign(campaign, channel)
                self.logger.info(f"Initialized {channel} campaign for {campaign.name}")
            except Exception as e:
                self.logger.error(f"Failed to initialize {channel} for campaign {campaign.name}: {e}")
                return False
        
        return True
    
    async def _setup_channel_campaign(self, campaign: Campaign, channel: str) -> bool:
        """Set up campaign activities for a specific channel"""
        
        # Channel-specific setup logic would go here
        # For now, we'll create a placeholder implementation
        
        channel_budget = campaign.budget / len(campaign.channels)
        
        self.logger.debug(f"Setting up {channel} campaign with ${channel_budget:.2f} budget")
        
        # In a real implementation, this would:
        # - Create ad campaigns in the channel's platform
        # - Set up tracking pixels and conversion events  
        # - Configure targeting and creative assets
        # - Initialize automated bidding strategies
        
        return True
    
    async def _check_optimization_triggers(self, campaign: Campaign) -> None:
        """Check if campaign performance triggers automated optimizations"""
        
        metrics = campaign.metrics
        
        # Check for poor performance triggers
        if metrics.ctr < self.performance_thresholds['min_ctr'] and metrics.impressions > 1000:
            self.logger.warning(f"Low CTR detected for campaign {campaign.name}: {metrics.ctr:.2f}%")
            # In a real implementation, this might automatically adjust creative assets
        
        if metrics.cost_per_conversion > self.performance_thresholds['max_cost_per_conversion'] and metrics.conversions > 10:
            self.logger.warning(f"High cost per conversion for campaign {campaign.name}: ${metrics.cost_per_conversion:.2f}")
            # In a real implementation, this might adjust bidding strategies
    
    async def _calculate_objectives_progress(self, campaign: Campaign) -> Dict[str, Any]:
        """Calculate progress toward campaign objectives"""
        
        progress = {}
        
        for objective, target in campaign.objectives.items():
            current_value = getattr(campaign.metrics, objective, 0)
            if isinstance(target, (int, float)) and target > 0:
                progress[objective] = {
                    'current': current_value,
                    'target': target,
                    'progress_percent': min(100, (current_value / target) * 100),
                    'on_track': current_value >= target * 0.8  # 80% threshold for "on track"
                }
        
        return progress