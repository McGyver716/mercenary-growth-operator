"""
Unit tests for the Campaign Manager module.
"""

import pytest
import pytest_asyncio
from datetime import datetime, timedelta
from typing import Dict, Any

from src.core.campaign_manager import CampaignManager, CampaignType, CampaignStatus
from src.utils.exceptions import CampaignError, ValidationError


@pytest.mark.unit
@pytest_asyncio.fixture
async def campaign_manager():
    """Create campaign manager for testing"""
    return CampaignManager({'test_mode': True})


@pytest.mark.unit
class TestCampaignManager:
    """Test suite for Campaign Manager"""
    
    async def test_create_campaign_success(self, campaign_manager: CampaignManager, sample_campaign_data: Dict[str, Any]):
        """Test successful campaign creation"""
        campaign = await campaign_manager.create_campaign(
            name=sample_campaign_data['name'],
            campaign_type=CampaignType.BOOK_LAUNCH,
            channels=sample_campaign_data['channels'],
            budget=sample_campaign_data['budget'],
            duration_days=sample_campaign_data['duration_days'],
            objectives=sample_campaign_data['objectives'],
            target_audience=sample_campaign_data['target_audience']
        )
        
        assert campaign.name == sample_campaign_data['name']
        assert campaign.campaign_type == CampaignType.BOOK_LAUNCH
        assert campaign.channels == sample_campaign_data['channels']
        assert campaign.budget == sample_campaign_data['budget']
        assert campaign.status == CampaignStatus.DRAFT
        assert campaign.id in campaign_manager.campaigns
    
    async def test_create_campaign_validation_error(self, campaign_manager: CampaignManager):
        """Test campaign creation with invalid data"""
        with pytest.raises(ValidationError):
            await campaign_manager.create_campaign(
                name="",  # Empty name should fail
                campaign_type=CampaignType.BOOK_LAUNCH,
                channels=['tiktok'],
                budget=1000.0
            )
        
        with pytest.raises(ValidationError):
            await campaign_manager.create_campaign(
                name="Test Campaign",
                campaign_type=CampaignType.BOOK_LAUNCH,
                channels=[],  # Empty channels should fail
                budget=1000.0
            )
        
        with pytest.raises(ValidationError):
            await campaign_manager.create_campaign(
                name="Test Campaign",
                campaign_type=CampaignType.BOOK_LAUNCH,
                channels=['tiktok'],
                budget=0.0  # Zero budget should fail
            )
    
    async def test_launch_campaign_success(self, campaign_manager: CampaignManager, sample_campaign_data: Dict[str, Any]):
        """Test successful campaign launch"""
        # Create campaign
        campaign = await campaign_manager.create_campaign(
            name=sample_campaign_data['name'],
            campaign_type=CampaignType.BOOK_LAUNCH,
            channels=sample_campaign_data['channels'],
            budget=sample_campaign_data['budget']
        )
        
        # Launch campaign
        success = await campaign_manager.launch_campaign(campaign.id)
        
        assert success is True
        assert campaign.status == CampaignStatus.ACTIVE
        assert campaign.start_date is not None
        assert campaign.id in campaign_manager.active_campaigns
    
    async def test_launch_campaign_not_found(self, campaign_manager: CampaignManager):
        """Test launching non-existent campaign"""
        with pytest.raises(CampaignError, match="Campaign .* not found"):
            await campaign_manager.launch_campaign("non-existent-id")
    
    async def test_launch_campaign_invalid_status(self, campaign_manager: CampaignManager, sample_campaign_data: Dict[str, Any]):
        """Test launching campaign with invalid status"""
        # Create and launch campaign
        campaign = await campaign_manager.create_campaign(
            name=sample_campaign_data['name'],
            campaign_type=CampaignType.BOOK_LAUNCH,
            channels=sample_campaign_data['channels'],
            budget=sample_campaign_data['budget']
        )
        await campaign_manager.launch_campaign(campaign.id)
        
        # Try to launch again (should fail)
        with pytest.raises(CampaignError, match="cannot be launched from"):
            await campaign_manager.launch_campaign(campaign.id)
    
    async def test_pause_campaign(self, campaign_manager: CampaignManager, sample_campaign_data: Dict[str, Any]):
        """Test pausing active campaign"""
        # Create and launch campaign
        campaign = await campaign_manager.create_campaign(
            name=sample_campaign_data['name'],
            campaign_type=CampaignType.BOOK_LAUNCH,
            channels=sample_campaign_data['channels'],
            budget=sample_campaign_data['budget']
        )
        await campaign_manager.launch_campaign(campaign.id)
        
        # Pause campaign
        success = await campaign_manager.pause_campaign(campaign.id)
        
        assert success is True
        assert campaign.status == CampaignStatus.PAUSED
        assert campaign.id not in campaign_manager.active_campaigns
    
    async def test_resume_campaign(self, campaign_manager: CampaignManager, sample_campaign_data: Dict[str, Any]):
        """Test resuming paused campaign"""
        # Create, launch, and pause campaign
        campaign = await campaign_manager.create_campaign(
            name=sample_campaign_data['name'],
            campaign_type=CampaignType.BOOK_LAUNCH,
            channels=sample_campaign_data['channels'],
            budget=sample_campaign_data['budget']
        )
        await campaign_manager.launch_campaign(campaign.id)
        await campaign_manager.pause_campaign(campaign.id)
        
        # Resume campaign
        success = await campaign_manager.resume_campaign(campaign.id)
        
        assert success is True
        assert campaign.status == CampaignStatus.ACTIVE
        assert campaign.id in campaign_manager.active_campaigns
    
    async def test_update_campaign_metrics(self, campaign_manager: CampaignManager, sample_campaign_data: Dict[str, Any]):
        """Test updating campaign metrics"""
        # Create campaign
        campaign = await campaign_manager.create_campaign(
            name=sample_campaign_data['name'],
            campaign_type=CampaignType.BOOK_LAUNCH,
            channels=sample_campaign_data['channels'],
            budget=sample_campaign_data['budget']
        )
        
        # Update metrics
        metrics_update = {
            'impressions': 10000,
            'clicks': 500,
            'conversions': 25,
            'revenue': 625.0,
            'cost': 200.0
        }
        
        success = await campaign_manager.update_campaign_metrics(campaign.id, metrics_update)
        
        assert success is True
        assert campaign.metrics.impressions == 10000
        assert campaign.metrics.clicks == 500
        assert campaign.metrics.conversions == 25
        assert campaign.metrics.revenue == 625.0
        assert campaign.metrics.cost == 200.0
        
        # Verify calculated metrics
        assert campaign.metrics.ctr == 5.0  # 500/10000 * 100
        assert campaign.metrics.conversion_rate == 5.0  # 25/500 * 100
        assert campaign.metrics.roi == 212.5  # (625-200)/200 * 100
    
    async def test_get_campaign_performance(self, campaign_manager: CampaignManager, sample_campaign_data: Dict[str, Any]):
        """Test getting campaign performance data"""
        # Create campaign with metrics
        campaign = await campaign_manager.create_campaign(
            name=sample_campaign_data['name'],
            campaign_type=CampaignType.BOOK_LAUNCH,
            channels=sample_campaign_data['channels'],
            budget=sample_campaign_data['budget']
        )
        
        metrics_update = {
            'impressions': 10000,
            'clicks': 500,
            'conversions': 25,
            'revenue': 625.0,
            'cost': 200.0
        }
        await campaign_manager.update_campaign_metrics(campaign.id, metrics_update)
        
        # Get performance data
        performance = await campaign_manager.get_campaign_performance(campaign.id)
        
        assert performance['campaign_id'] == campaign.id
        assert performance['name'] == sample_campaign_data['name']
        assert performance['status'] == CampaignStatus.DRAFT.value
        assert performance['budget_used'] == 200.0
        assert performance['budget_remaining'] == 800.0
        assert performance['metrics']['ctr'] == 5.0
        assert performance['metrics']['roi'] == 212.5
    
    async def test_get_active_campaigns(self, campaign_manager: CampaignManager, sample_campaign_data: Dict[str, Any]):
        """Test getting active campaigns list"""
        # Create and launch multiple campaigns
        campaign1 = await campaign_manager.create_campaign(
            name="Campaign 1",
            campaign_type=CampaignType.BOOK_LAUNCH,
            channels=['tiktok'],
            budget=1000.0
        )
        campaign2 = await campaign_manager.create_campaign(
            name="Campaign 2",
            campaign_type=CampaignType.AUDIENCE_GROWTH,
            channels=['youtube'],
            budget=500.0
        )
        
        await campaign_manager.launch_campaign(campaign1.id)
        await campaign_manager.launch_campaign(campaign2.id)
        
        # Get active campaigns
        active_campaigns = await campaign_manager.get_active_campaigns()
        
        assert len(active_campaigns) == 2
        assert all(camp['name'] in ['Campaign 1', 'Campaign 2'] for camp in active_campaigns)
        assert all('budget_remaining' in camp for camp in active_campaigns)
    
    async def test_optimize_campaigns(self, campaign_manager: CampaignManager, sample_campaign_data: Dict[str, Any]):
        """Test campaign optimization"""
        # Create campaigns with different performance
        good_campaign = await campaign_manager.create_campaign(
            name="Good Campaign",
            campaign_type=CampaignType.BOOK_LAUNCH,
            channels=['tiktok'],
            budget=1000.0
        )
        poor_campaign = await campaign_manager.create_campaign(
            name="Poor Campaign",
            campaign_type=CampaignType.AUDIENCE_GROWTH,
            channels=['youtube'],
            budget=1000.0
        )
        
        await campaign_manager.launch_campaign(good_campaign.id)
        await campaign_manager.launch_campaign(poor_campaign.id)
        
        # Set different performance metrics
        await campaign_manager.update_campaign_metrics(good_campaign.id, {
            'revenue': 2000.0, 'cost': 800.0  # 150% ROI
        })
        await campaign_manager.update_campaign_metrics(poor_campaign.id, {
            'revenue': 500.0, 'cost': 900.0  # -44% ROI
        })
        
        # Run optimization
        results = await campaign_manager.optimize_campaigns()
        
        assert 'campaigns_optimized' in results
        assert 'campaigns_paused' in results
        assert 'recommendations' in results
        
        # Poor performing campaign should be paused if over budget threshold
        if poor_campaign.metrics.cost > poor_campaign.budget * 0.8:
            assert poor_campaign.status == CampaignStatus.PAUSED