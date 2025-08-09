"""
Pytest configuration and fixtures for the growth operator test suite.
"""

import asyncio
import pytest
import pytest_asyncio
from typing import Dict, Any, AsyncGenerator
from unittest.mock import AsyncMock, MagicMock

from src.core.campaign_manager import CampaignManager
from src.core.ab_testing import ABTester
from src.core.kpi_tracker import KPITracker
from src.core.content_scheduler import ContentScheduler
from src.core.revenue_optimizer import RevenueOptimizer
from src.utils.config import ConfigManager, AppConfig


@pytest.fixture(scope="session")
def event_loop():
    """Create an instance of the default event loop for the test session."""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()


@pytest.fixture
def test_config() -> AppConfig:
    """Provide test configuration"""
    config_manager = ConfigManager()
    config = config_manager.load_config()
    
    # Override with test settings
    config.environment = "test"
    config.debug = True
    config.database.url = "sqlite:///test_growth_operator.db"
    config.redis.db = 1  # Use different Redis DB for tests
    
    return config


@pytest.fixture
def mock_api_responses() -> Dict[str, Any]:
    """Mock API responses for external services"""
    return {
        'tiktok': {
            'video_upload': {
                'data': {'video_id': 'test_video_123', 'status': 'success'}
            },
            'user_info': {
                'data': {
                    'user': {
                        'open_id': 'test_user_123',
                        'display_name': 'Test User',
                        'follower_count': 10000,
                        'following_count': 500,
                        'video_count': 100,
                        'likes_count': 50000
                    }
                }
            },
            'video_analytics': {
                'data': {
                    'videos': [
                        {
                            'video_id': 'test_video_123',
                            'view_count': 1000,
                            'like_count': 50,
                            'share_count': 10,
                            'comment_count': 5
                        }
                    ]
                }
            }
        },
        'youtube': {
            'video_upload': {
                'id': 'youtube_video_123',
                'status': {'uploadStatus': 'uploaded'}
            },
            'channel_analytics': {
                'kind': 'youtube#channelStatistics',
                'statistics': {
                    'viewCount': 50000,
                    'subscriberCount': 1000,
                    'videoCount': 25
                }
            }
        },
        'email': {
            'send_campaign': {
                'id': 'campaign_123',
                'status': 'sent',
                'emails_sent': 1000
            },
            'list_stats': {
                'member_count': 5000,
                'open_rate': 0.25,
                'click_rate': 0.05
            }
        }
    }


@pytest_asyncio.fixture
async def campaign_manager(test_config: AppConfig) -> AsyncGenerator[CampaignManager, None]:
    """Provide campaign manager instance"""
    manager = CampaignManager(test_config.dict())
    yield manager
    # Cleanup if needed


@pytest_asyncio.fixture
async def ab_tester(test_config: AppConfig) -> AsyncGenerator[ABTester, None]:
    """Provide A/B tester instance"""
    tester = ABTester(test_config.dict())
    yield tester


@pytest_asyncio.fixture
async def kpi_tracker(test_config: AppConfig) -> AsyncGenerator[KPITracker, None]:
    """Provide KPI tracker instance"""
    tracker = KPITracker(test_config.dict())
    yield tracker


@pytest_asyncio.fixture
async def content_scheduler(test_config: AppConfig) -> AsyncGenerator[ContentScheduler, None]:
    """Provide content scheduler instance"""
    scheduler = ContentScheduler(test_config.dict())
    yield scheduler


@pytest_asyncio.fixture
async def revenue_optimizer(test_config: AppConfig) -> AsyncGenerator[RevenueOptimizer, None]:
    """Provide revenue optimizer instance"""
    optimizer = RevenueOptimizer(test_config.dict())
    yield optimizer


@pytest.fixture
def mock_tiktok_api():
    """Mock TikTok API"""
    mock = MagicMock()
    mock.authenticate = AsyncMock(return_value=True)
    mock.upload_video = AsyncMock(return_value="test_video_123")
    mock.get_video_analytics = AsyncMock(return_value=[])
    mock.get_user_info = AsyncMock(return_value=MagicMock())
    return mock


@pytest.fixture
def mock_youtube_api():
    """Mock YouTube API"""
    mock = MagicMock()
    mock.authenticate = AsyncMock(return_value=True)
    mock.upload_video = AsyncMock(return_value="youtube_video_123")
    mock.get_channel_analytics = AsyncMock(return_value={})
    return mock


@pytest.fixture
def mock_email_api():
    """Mock Email API"""
    mock = MagicMock()
    mock.send_campaign = AsyncMock(return_value="campaign_123")
    mock.get_list_stats = AsyncMock(return_value={})
    mock.add_subscriber = AsyncMock(return_value=True)
    return mock


@pytest.fixture
def sample_campaign_data() -> Dict[str, Any]:
    """Sample campaign data for testing"""
    return {
        'name': 'Test Book Launch Campaign',
        'campaign_type': 'book_launch',
        'channels': ['tiktok', 'instagram', 'youtube'],
        'budget': 1000.0,
        'duration_days': 30,
        'objectives': {
            'conversions': 100,
            'revenue': 2500.0,
            'email_signups': 500
        },
        'target_audience': {
            'age_range': '25-45',
            'interests': ['books', 'thriller', 'reading'],
            'location': 'US'
        }
    }


@pytest.fixture
def sample_ab_test_data() -> Dict[str, Any]:
    """Sample A/B test data for testing"""
    return {
        'name': 'TikTok Caption Test',
        'hypothesis': 'Short captions with emojis will increase engagement',
        'test_type': 'click_through_rate',
        'variants_config': [
            {
                'name': 'Control - Long Caption',
                'content': {'caption': 'This is a detailed explanation of the book and why you should read it...'},
                'traffic_allocation': 0.5
            },
            {
                'name': 'Treatment - Short Caption with Emojis',
                'content': {'caption': 'New thriller drop! 🔥📚 Link in bio 👆'},
                'traffic_allocation': 0.5
            }
        ],
        'minimum_sample_size': 1000,
        'confidence_level': 0.95,
        'channel': 'tiktok'
    }


@pytest.fixture
def sample_content_data() -> Dict[str, Any]:
    """Sample content data for testing"""
    return {
        'title': 'Behind the Scenes: Writing My Thriller',
        'content_type': 'tiktok_video',
        'platform': 'tiktok',
        'theme': 'behind_scenes',
        'caption': 'Ever wonder how a thriller comes together? Here\'s my process! 📝⚡',
        'hashtags': ['#WritingProcess', '#ThrillerBooks', '#AuthorLife', '#BehindTheScenes'],
        'scheduled_time': None
    }


@pytest.fixture
def sample_offer_data() -> Dict[str, Any]:
    """Sample offer data for testing"""
    return {
        'name': 'The Mercenary Project - Paperback',
        'offer_type': 'core_product',
        'base_price': 15.99,
        'cost': 5.00,
        'description': 'Main thriller novel in paperback format',
        'tags': ['book', 'thriller', 'paperback']
    }


# Pytest marks for test categorization
pytest.mark.unit = pytest.mark.unit
pytest.mark.integration = pytest.mark.integration
pytest.mark.e2e = pytest.mark.e2e
pytest.mark.slow = pytest.mark.slow