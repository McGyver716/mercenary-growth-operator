"""
Mercenary Growth Operator - Autonomous Multi-Channel Growth Agent

A production-ready system for autonomous growth operations including:
- Multi-channel marketing campaigns (TikTok, YouTube, Email)
- A/B testing and experimentation framework
- KPI tracking and revenue optimization
- Content scheduling and automation
- Real-time analytics and reporting
"""

__version__ = "1.0.0"
__author__ = "Mercenary Growth Team"

from .core import *
from .integrations import *
from .utils import *

__all__ = [
    "CampaignManager",
    "ABTester", 
    "KPITracker",
    "ContentScheduler",
    "RevenueOptimizer",
    "TikTokAPI",
    "YouTubeAPI", 
    "EmailMarketing",
    "Analytics",
]