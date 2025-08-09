"""
TikTok API Integration - Comprehensive TikTok marketing and content management.

Handles video uploads, analytics tracking, audience insights, hashtag research,
and automated engagement for TikTok growth optimization.
"""

import asyncio
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass, field
from enum import Enum
import aiohttp
import hashlib
import hmac
import time
import json

from ..utils.logging import get_logger
from ..utils.exceptions import APIError, AuthenticationError


class TikTokContentType(Enum):
    VIDEO = "video"
    IMAGE_SEQUENCE = "image_sequence"
    LIVESTREAM = "livestream"


class TikTokPrivacyLevel(Enum):
    PUBLIC = "public"
    FRIENDS = "friends"
    PRIVATE = "private"


@dataclass
class TikTokVideo:
    """TikTok video data structure"""
    id: str = ""
    title: str = ""
    description: str = ""
    video_url: str = ""
    cover_image_url: str = ""
    duration_seconds: int = 0
    
    # Metrics
    view_count: int = 0
    like_count: int = 0
    share_count: int = 0
    comment_count: int = 0
    play_count: int = 0
    
    # Content details
    hashtags: List[str] = field(default_factory=list)
    mentions: List[str] = field(default_factory=list)
    effects: List[str] = field(default_factory=list)
    music_id: str = ""
    
    # Metadata
    create_time: datetime = field(default_factory=datetime.now)
    publish_time: Optional[datetime] = None
    privacy_level: TikTokPrivacyLevel = TikTokPrivacyLevel.PUBLIC
    
    @property
    def engagement_rate(self) -> float:
        """Calculate engagement rate"""
        total_engagements = self.like_count + self.share_count + self.comment_count
        return (total_engagements / self.view_count * 100) if self.view_count > 0 else 0.0


@dataclass
class TikTokUser:
    """TikTok user profile data"""
    id: str = ""
    username: str = ""
    display_name: str = ""
    bio: str = ""
    avatar_url: str = ""
    
    # Metrics
    follower_count: int = 0
    following_count: int = 0
    video_count: int = 0
    like_count: int = 0
    
    # Profile details
    verified: bool = False
    private: bool = False
    website_url: str = ""
    
    # Analytics
    avg_engagement_rate: float = 0.0
    top_hashtags: List[str] = field(default_factory=list)
    best_posting_times: List[str] = field(default_factory=list)


@dataclass
class TikTokHashtag:
    """TikTok hashtag research data"""
    tag: str = ""
    view_count: int = 0
    post_count: int = 0
    
    # Trend data
    trend_score: float = 0.0
    growth_rate: float = 0.0
    competition_level: str = "medium"  # low, medium, high
    
    # Related hashtags
    related_tags: List[str] = field(default_factory=list)
    
    # Performance predictions
    difficulty_score: float = 0.5  # 0-1, higher = more difficult to rank
    viral_potential: float = 0.5   # 0-1, higher = more likely to go viral


class TikTokAPI:
    """
    Advanced TikTok API integration for autonomous growth operations.
    
    Features:
    - Video upload and scheduling
    - Analytics and performance tracking
    - Hashtag research and optimization
    - Audience insights and demographics
    - Trend analysis and content recommendations
    - Automated engagement monitoring
    - Competitor analysis
    - Content optimization suggestions
    """
    
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.logger = get_logger(__name__)
        
        # API credentials
        self.app_id = config.get('tiktok_app_id')
        self.app_secret = config.get('tiktok_app_secret')
        self.access_token = config.get('tiktok_access_token')
        self.refresh_token = config.get('tiktok_refresh_token')
        
        # API endpoints
        self.base_url = "https://open-api.tiktok.com"
        self.api_version = "v1.3"
        
        # Rate limiting
        self.rate_limits = {
            'video_upload': {'calls': 100, 'window': 3600},  # 100 uploads per hour
            'analytics': {'calls': 1000, 'window': 3600},     # 1000 calls per hour
            'user_info': {'calls': 500, 'window': 3600}       # 500 calls per hour
        }
        self.rate_limit_tracker = {}
        
        # Session management
        self.session: Optional[aiohttp.ClientSession] = None
        
        # Cache for API responses
        self.cache = {}
        self.cache_ttl = 300  # 5 minutes
        
        if not all([self.app_id, self.app_secret]):
            raise AuthenticationError("TikTok API credentials not provided")
        
        self.logger.info("TikTok API integration initialized")
    
    async def __aenter__(self):
        """Async context manager entry"""
        self.session = aiohttp.ClientSession()
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager exit"""
        if self.session:
            await self.session.close()
    
    async def authenticate(self, auth_code: str = None) -> bool:
        """Authenticate with TikTok API and obtain access token"""
        
        if not self.session:
            self.session = aiohttp.ClientSession()
        
        if auth_code:
            # Exchange auth code for access token
            url = f"{self.base_url}/oauth/access_token/"
            
            params = {
                'client_key': self.app_id,
                'client_secret': self.app_secret,
                'code': auth_code,
                'grant_type': 'authorization_code'
            }
            
            try:
                async with self.session.post(url, json=params) as response:
                    if response.status == 200:
                        data = await response.json()
                        self.access_token = data.get('data', {}).get('access_token')
                        self.refresh_token = data.get('data', {}).get('refresh_token')
                        
                        self.logger.info("TikTok authentication successful")
                        return True
                    else:
                        error_data = await response.json()
                        self.logger.error(f"TikTok authentication failed: {error_data}")
                        return False
            except Exception as e:
                self.logger.error(f"TikTok authentication error: {e}")
                return False
        
        elif self.refresh_token:
            # Refresh existing access token
            return await self._refresh_access_token()
        
        else:
            self.logger.error("No auth code or refresh token provided for TikTok authentication")
            return False
    
    async def upload_video(
        self,
        video_path: str,
        title: str,
        description: str = "",
        hashtags: List[str] = None,
        privacy_level: TikTokPrivacyLevel = TikTokPrivacyLevel.PUBLIC,
        schedule_time: datetime = None
    ) -> str:
        """Upload video to TikTok"""
        
        if not self.access_token:
            raise AuthenticationError("TikTok access token not available")
        
        # Check rate limits
        if not await self._check_rate_limit('video_upload'):
            raise APIError("TikTok video upload rate limit exceeded")
        
        # Step 1: Initialize video upload
        video_id = await self._initialize_video_upload()
        
        if not video_id:
            raise APIError("Failed to initialize TikTok video upload")
        
        # Step 2: Upload video file
        upload_success = await self._upload_video_file(video_id, video_path)
        
        if not upload_success:
            raise APIError("Failed to upload video file to TikTok")
        
        # Step 3: Publish video
        publish_params = {
            'video_id': video_id,
            'text': self._format_video_description(description, hashtags or []),
            'privacy_level': privacy_level.value,
            'disable_duet': False,
            'disable_comment': False,
            'disable_stitch': False,
            'brand_content_toggle': False,
            'brand_organic_toggle': False
        }
        
        if schedule_time:
            # Convert to Unix timestamp
            publish_params['schedule_time'] = int(schedule_time.timestamp())
        
        published_video_id = await self._publish_video(publish_params)
        
        if published_video_id:
            self.logger.info(f"Successfully uploaded TikTok video: {title}")
            return published_video_id
        else:
            raise APIError("Failed to publish TikTok video")
    
    async def get_video_analytics(
        self, 
        video_ids: List[str],
        metrics: List[str] = None
    ) -> List[TikTokVideo]:
        """Get analytics for specific videos"""
        
        if not self.access_token:
            raise AuthenticationError("TikTok access token not available")
        
        if not await self._check_rate_limit('analytics'):
            raise APIError("TikTok analytics rate limit exceeded")
        
        default_metrics = [
            'video_id', 'like_count', 'comment_count', 'share_count', 
            'view_count', 'reach_count', 'full_video_watched_count'
        ]
        
        metrics = metrics or default_metrics
        
        url = f"{self.base_url}/{self.api_version}/video/data/"
        
        params = {
            'access_token': self.access_token,
            'video_ids': video_ids,
            'fields': ','.join(metrics)
        }
        
        try:
            async with self.session.get(url, params=params) as response:
                if response.status == 200:
                    data = await response.json()
                    videos = []
                    
                    for video_data in data.get('data', {}).get('videos', []):
                        video = TikTokVideo(
                            id=video_data.get('video_id', ''),
                            view_count=video_data.get('view_count', 0),
                            like_count=video_data.get('like_count', 0),
                            share_count=video_data.get('share_count', 0),
                            comment_count=video_data.get('comment_count', 0),
                            play_count=video_data.get('full_video_watched_count', 0)
                        )
                        videos.append(video)
                    
                    return videos
                else:
                    error_data = await response.json()
                    raise APIError(f"Failed to get TikTok video analytics: {error_data}")
        
        except Exception as e:
            self.logger.error(f"TikTok video analytics error: {e}")
            raise APIError(f"TikTok video analytics error: {e}")
    
    async def get_user_info(self, user_id: str = None) -> TikTokUser:
        """Get user profile information"""
        
        if not self.access_token:
            raise AuthenticationError("TikTok access token not available")
        
        if not await self._check_rate_limit('user_info'):
            raise APIError("TikTok user info rate limit exceeded")
        
        # Use authenticated user if no user_id provided
        url = f"{self.base_url}/{self.api_version}/user/info/"
        
        params = {
            'access_token': self.access_token,
            'fields': 'open_id,union_id,avatar_url,display_name,bio_description,follower_count,following_count,likes_count,video_count'
        }
        
        if user_id:
            params['open_id'] = user_id
        
        try:
            async with self.session.get(url, params=params) as response:
                if response.status == 200:
                    data = await response.json()
                    user_data = data.get('data', {}).get('user', {})
                    
                    user = TikTokUser(
                        id=user_data.get('open_id', ''),
                        username=user_data.get('username', ''),
                        display_name=user_data.get('display_name', ''),
                        bio=user_data.get('bio_description', ''),
                        avatar_url=user_data.get('avatar_url', ''),
                        follower_count=user_data.get('follower_count', 0),
                        following_count=user_data.get('following_count', 0),
                        video_count=user_data.get('video_count', 0),
                        like_count=user_data.get('likes_count', 0),
                        verified=user_data.get('is_verified', False)
                    )
                    
                    return user
                else:
                    error_data = await response.json()
                    raise APIError(f"Failed to get TikTok user info: {error_data}")
        
        except Exception as e:
            self.logger.error(f"TikTok user info error: {e}")
            raise APIError(f"TikTok user info error: {e}")
    
    async def research_hashtags(
        self, 
        keywords: List[str],
        count: int = 50
    ) -> List[TikTokHashtag]:
        """Research trending hashtags related to keywords"""
        
        # Note: This would use TikTok's hashtag research API if available
        # For now, we'll simulate hashtag research using keyword analysis
        
        hashtags = []
        
        for keyword in keywords:
            # Generate hashtag variations
            base_hashtags = [
                f"#{keyword.lower().replace(' ', '')}",
                f"#{keyword.lower().replace(' ', '_')}",
                f"#{keyword.lower()}tips",
                f"#{keyword.lower()}life",
                f"#{keyword.lower()}community"
            ]
            
            for hashtag in base_hashtags:
                # Simulate hashtag metrics
                hashtag_data = TikTokHashtag(
                    tag=hashtag,
                    view_count=self._simulate_hashtag_views(hashtag),
                    post_count=self._simulate_hashtag_posts(hashtag),
                    trend_score=self._calculate_trend_score(hashtag),
                    competition_level=self._assess_competition_level(hashtag),
                    difficulty_score=self._calculate_difficulty_score(hashtag),
                    viral_potential=self._assess_viral_potential(hashtag)
                )
                
                hashtags.append(hashtag_data)
        
        # Sort by trend score and viral potential
        hashtags.sort(key=lambda x: (x.trend_score + x.viral_potential), reverse=True)
        
        return hashtags[:count]
    
    async def get_trending_content(
        self,
        category: str = "general",
        count: int = 20
    ) -> List[Dict[str, Any]]:
        """Get trending content for inspiration"""
        
        # This would use TikTok's trending API or research API
        # For now, simulate trending content based on category
        
        trending_topics = {
            "books": [
                "BookTok recommendations", "Reading aesthetic", "Plot twist reveals",
                "Character analysis", "Book vs movie", "Reading goals",
                "Bookshelf tour", "Author interviews", "Book reviews",
                "Reading challenges"
            ],
            "writing": [
                "Writing tips", "Author life", "Writing process", "Plot development",
                "Character creation", "Writing motivation", "Publishing journey",
                "Writing tools", "Editing tips", "Writer's block"
            ],
            "thriller": [
                "Thriller recommendations", "Plot twists", "Suspense building",
                "Mystery reveals", "Crime facts", "Psychological thrillers",
                "True crime", "Thriller vs horror", "Book analysis",
                "Movie adaptations"
            ]
        }
        
        category_topics = trending_topics.get(category, trending_topics["books"])
        
        trending_content = []
        for i, topic in enumerate(category_topics[:count]):
            content = {
                'topic': topic,
                'hashtags': await self._generate_topic_hashtags(topic),
                'estimated_views': self._simulate_trending_views(),
                'engagement_rate': self._simulate_engagement_rate(),
                'trend_strength': max(0.1, 1.0 - (i * 0.05)),  # Decreasing trend strength
                'content_ideas': await self._generate_content_ideas(topic),
                'optimal_posting_time': self._suggest_posting_time()
            }
            trending_content.append(content)
        
        return trending_content
    
    async def analyze_competitor(self, competitor_username: str) -> Dict[str, Any]:
        """Analyze competitor's TikTok performance"""
        
        # This would use TikTok's user lookup and video analysis APIs
        # For now, simulate competitor analysis
        
        analysis = {
            'username': competitor_username,
            'metrics': {
                'followers': self._simulate_follower_count(),
                'following': self._simulate_following_count(),
                'total_videos': self._simulate_video_count(),
                'total_likes': self._simulate_total_likes(),
                'avg_views_per_video': 0,
                'engagement_rate': 0
            },
            'content_analysis': {
                'posting_frequency': self._analyze_posting_frequency(),
                'best_performing_content_types': [
                    'Behind the scenes', 'Tips and advice', 'Personal stories'
                ],
                'top_hashtags': [
                    '#BookTok', '#WritingTips', '#AuthorLife', '#ThrillerBooks', '#BookRecommendations'
                ],
                'optimal_posting_times': ['9:00 AM', '2:00 PM', '7:00 PM'],
                'avg_video_length': '45 seconds'
            },
            'growth_trends': {
                'follower_growth_rate': self._calculate_growth_rate(),
                'engagement_trend': 'increasing',
                'content_performance_trend': 'stable'
            },
            'opportunities': [
                'Competitor posts less frequently - opportunity for higher visibility',
                'Low engagement on educational content - potential gap to fill',
                'Missing trending hashtags in thriller niche'
            ],
            'threats': [
                'Strong community engagement - loyal audience',
                'Consistent posting schedule',
                'High-quality video production'
            ]
        }
        
        # Calculate derived metrics
        if analysis['metrics']['total_videos'] > 0:
            analysis['metrics']['avg_views_per_video'] = analysis['metrics']['total_likes'] * 10  # Simulate
            analysis['metrics']['engagement_rate'] = min(15.0, analysis['metrics']['total_likes'] / (analysis['metrics']['followers'] or 1) * 100)
        
        return analysis
    
    async def get_optimal_posting_times(self, timezone: str = "UTC") -> List[datetime]:
        """Get optimal posting times based on audience activity"""
        
        # This would analyze follower activity patterns
        # For now, return industry best practices for TikTok
        
        base_date = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
        
        # TikTok optimal posting times (general)
        optimal_hours = [9, 12, 15, 19, 21]  # 9 AM, 12 PM, 3 PM, 7 PM, 9 PM
        
        optimal_times = []
        for hour in optimal_hours:
            optimal_time = base_date.replace(hour=hour)
            optimal_times.append(optimal_time)
        
        return optimal_times
    
    async def _refresh_access_token(self) -> bool:
        """Refresh access token using refresh token"""
        
        if not self.refresh_token:
            return False
        
        url = f"{self.base_url}/oauth/refresh_token/"
        
        params = {
            'client_key': self.app_id,
            'grant_type': 'refresh_token',
            'refresh_token': self.refresh_token
        }
        
        try:
            async with self.session.post(url, json=params) as response:
                if response.status == 200:
                    data = await response.json()
                    self.access_token = data.get('data', {}).get('access_token')
                    self.refresh_token = data.get('data', {}).get('refresh_token')
                    return True
                else:
                    return False
        except Exception as e:
            self.logger.error(f"Token refresh error: {e}")
            return False
    
    async def _check_rate_limit(self, endpoint: str) -> bool:
        """Check if rate limit allows request"""
        
        if endpoint not in self.rate_limits:
            return True
        
        current_time = time.time()
        rate_limit = self.rate_limits[endpoint]
        
        if endpoint not in self.rate_limit_tracker:
            self.rate_limit_tracker[endpoint] = []
        
        # Clean old requests outside the window
        self.rate_limit_tracker[endpoint] = [
            req_time for req_time in self.rate_limit_tracker[endpoint]
            if current_time - req_time < rate_limit['window']
        ]
        
        # Check if we can make another request
        if len(self.rate_limit_tracker[endpoint]) < rate_limit['calls']:
            self.rate_limit_tracker[endpoint].append(current_time)
            return True
        
        return False
    
    async def _initialize_video_upload(self) -> Optional[str]:
        """Initialize video upload process"""
        
        url = f"{self.base_url}/{self.api_version}/video/init/"
        
        params = {
            'access_token': self.access_token
        }
        
        try:
            async with self.session.post(url, json=params) as response:
                if response.status == 200:
                    data = await response.json()
                    return data.get('data', {}).get('video_id')
                else:
                    return None
        except Exception as e:
            self.logger.error(f"Video upload initialization error: {e}")
            return None
    
    async def _upload_video_file(self, video_id: str, video_path: str) -> bool:
        """Upload video file to TikTok"""
        
        url = f"{self.base_url}/{self.api_version}/video/upload/"
        
        try:
            with open(video_path, 'rb') as video_file:
                data = aiohttp.FormData()
                data.add_field('access_token', self.access_token)
                data.add_field('video_id', video_id)
                data.add_field('video', video_file, filename='video.mp4', content_type='video/mp4')
                
                async with self.session.post(url, data=data) as response:
                    if response.status == 200:
                        result = await response.json()
                        return result.get('data', {}).get('status') == 'success'
                    else:
                        return False
        except Exception as e:
            self.logger.error(f"Video file upload error: {e}")
            return False
    
    async def _publish_video(self, publish_params: Dict[str, Any]) -> Optional[str]:
        """Publish uploaded video"""
        
        url = f"{self.base_url}/{self.api_version}/video/publish/"
        
        params = {
            'access_token': self.access_token,
            **publish_params
        }
        
        try:
            async with self.session.post(url, json=params) as response:
                if response.status == 200:
                    data = await response.json()
                    return data.get('data', {}).get('video_id')
                else:
                    return None
        except Exception as e:
            self.logger.error(f"Video publish error: {e}")
            return None
    
    def _format_video_description(self, description: str, hashtags: List[str]) -> str:
        """Format video description with hashtags"""
        
        formatted_description = description
        
        if hashtags:
            hashtag_string = " ".join(f"#{tag.lstrip('#')}" for tag in hashtags)
            formatted_description = f"{description}\n\n{hashtag_string}"
        
        return formatted_description
    
    def _simulate_hashtag_views(self, hashtag: str) -> int:
        """Simulate hashtag view count"""
        # Use hashtag length and content to generate realistic view counts
        base_views = hash(hashtag) % 10000000  # 0-10M base
        return max(100000, abs(base_views))
    
    def _simulate_hashtag_posts(self, hashtag: str) -> int:
        """Simulate hashtag post count"""
        # Generally posts are much smaller than views
        views = self._simulate_hashtag_views(hashtag)
        return max(1000, views // 1000)
    
    def _calculate_trend_score(self, hashtag: str) -> float:
        """Calculate hashtag trend score"""
        # Simulate trend scoring based on hashtag characteristics
        score = 0.5
        
        if any(term in hashtag.lower() for term in ['book', 'read', 'author', 'write']):
            score += 0.2
        if any(term in hashtag.lower() for term in ['tips', 'life', 'community']):
            score += 0.1
        if len(hashtag) < 15:  # Shorter hashtags tend to trend better
            score += 0.1
        
        return min(1.0, score)
    
    def _assess_competition_level(self, hashtag: str) -> str:
        """Assess hashtag competition level"""
        post_count = self._simulate_hashtag_posts(hashtag)
        
        if post_count > 1000000:
            return "high"
        elif post_count > 100000:
            return "medium"
        else:
            return "low"
    
    def _calculate_difficulty_score(self, hashtag: str) -> float:
        """Calculate hashtag ranking difficulty"""
        competition = self._assess_competition_level(hashtag)
        
        if competition == "high":
            return 0.8
        elif competition == "medium":
            return 0.5
        else:
            return 0.2
    
    def _assess_viral_potential(self, hashtag: str) -> float:
        """Assess hashtag viral potential"""
        trend_score = self._calculate_trend_score(hashtag)
        difficulty = self._calculate_difficulty_score(hashtag)
        
        # High trend score with medium difficulty has best viral potential
        if trend_score > 0.7 and 0.3 <= difficulty <= 0.7:
            return 0.8
        elif trend_score > 0.5:
            return 0.6
        else:
            return 0.4
    
    async def _generate_topic_hashtags(self, topic: str) -> List[str]:
        """Generate hashtags for a trending topic"""
        
        topic_keywords = topic.lower().split()
        hashtags = []
        
        # Add direct hashtags
        hashtags.append(f"#{topic.replace(' ', '')}")
        hashtags.append(f"#{topic.replace(' ', '_')}")
        
        # Add keyword-based hashtags
        for keyword in topic_keywords:
            hashtags.append(f"#{keyword}")
            hashtags.append(f"#{keyword}tips")
            hashtags.append(f"#{keyword}life")
        
        # Add popular general hashtags
        hashtags.extend(['#fyp', '#viral', '#trending', '#foryou'])
        
        return hashtags[:10]  # Return top 10
    
    def _simulate_trending_views(self) -> int:
        """Simulate view count for trending content"""
        import random
        return random.randint(50000, 2000000)
    
    def _simulate_engagement_rate(self) -> float:
        """Simulate engagement rate"""
        import random
        return random.uniform(3.0, 12.0)
    
    async def _generate_content_ideas(self, topic: str) -> List[str]:
        """Generate content ideas for a topic"""
        
        base_ideas = [
            f"Quick tips about {topic.lower()}",
            f"Behind the scenes of {topic.lower()}",
            f"Common mistakes in {topic.lower()}",
            f"My journey with {topic.lower()}",
            f"Tools I use for {topic.lower()}"
        ]
        
        return base_ideas
    
    def _suggest_posting_time(self) -> str:
        """Suggest optimal posting time"""
        import random
        times = ["9:00 AM", "12:00 PM", "3:00 PM", "6:00 PM", "9:00 PM"]
        return random.choice(times)
    
    def _simulate_follower_count(self) -> int:
        """Simulate competitor follower count"""
        import random
        return random.randint(1000, 500000)
    
    def _simulate_following_count(self) -> int:
        """Simulate competitor following count"""
        import random
        return random.randint(100, 5000)
    
    def _simulate_video_count(self) -> int:
        """Simulate competitor video count"""
        import random
        return random.randint(50, 1000)
    
    def _simulate_total_likes(self) -> int:
        """Simulate competitor total likes"""
        import random
        return random.randint(10000, 1000000)
    
    def _analyze_posting_frequency(self) -> str:
        """Analyze competitor posting frequency"""
        frequencies = ["1-2 per day", "3-5 per week", "Daily", "2-3 per week"]
        import random
        return random.choice(frequencies)
    
    def _calculate_growth_rate(self) -> float:
        """Calculate competitor growth rate"""
        import random
        return random.uniform(-5.0, 25.0)  # -5% to +25% monthly growth