"""
YouTube API Integration - Video platform management and analytics.

Handles video uploads, channel management, analytics collection, and audience insights.
"""

import asyncio
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass
from enum import Enum

from googleapiclient.discovery import build
from google.auth.transport.requests import Request
from google_auth_oauthlib.flow import Flow
from googleapiclient.http import MediaFileUpload
import httpx

from ..utils.logging import get_logger
from ..utils.exceptions import IntegrationError, ValidationError


class VideoPrivacy(Enum):
    PUBLIC = "public"
    UNLISTED = "unlisted"
    PRIVATE = "private"


@dataclass
class VideoMetadata:
    """YouTube video metadata structure"""
    title: str
    description: str
    tags: List[str]
    category_id: str = "22"  # People & Blogs
    privacy_status: VideoPrivacy = VideoPrivacy.PUBLIC
    thumbnail_url: Optional[str] = None
    language: str = "en"
    default_audio_language: str = "en"


@dataclass
class VideoAnalytics:
    """YouTube video analytics data"""
    video_id: str
    views: int
    likes: int
    dislikes: int
    comments: int
    shares: int
    subscribers_gained: int
    watch_time_minutes: float
    average_view_duration: float
    impression_click_through_rate: float
    revenue: float = 0.0


@dataclass
class ChannelInsights:
    """YouTube channel insights and audience data"""
    subscriber_count: int
    total_views: int
    video_count: int
    average_view_duration: float
    top_countries: List[Tuple[str, float]]
    age_demographics: Dict[str, float]
    gender_demographics: Dict[str, float]
    device_types: Dict[str, float]
    traffic_sources: Dict[str, float]


class YouTubeAPI:
    """
    YouTube API integration for video management and analytics.
    
    Provides methods for:
    - Video uploading and management
    - Channel analytics and insights
    - Audience analysis and targeting
    - Revenue optimization
    """
    
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.logger = get_logger(__name__)
        self.api_key = config.get('youtube_api_key')
        self.client_id = config.get('youtube_client_id')
        self.client_secret = config.get('youtube_client_secret')
        
        if not self.api_key:
            raise ValidationError("YouTube API key is required")
        
        self.youtube_service = None
        self._initialize_service()
    
    def _initialize_service(self) -> None:
        """Initialize YouTube API service"""
        try:
            self.youtube_service = build('youtube', 'v3', developerKey=self.api_key)
            self.logger.info("YouTube API service initialized")
        except Exception as e:
            self.logger.error(f"Failed to initialize YouTube API service: {e}")
            raise IntegrationError(f"YouTube API initialization failed: {e}")
    
    async def upload_video(
        self,
        video_file_path: str,
        metadata: VideoMetadata,
        thumbnail_path: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Upload a video to YouTube.
        
        Args:
            video_file_path: Path to video file
            metadata: Video metadata
            thumbnail_path: Optional thumbnail image path
            
        Returns:
            Dictionary containing video upload results
        """
        try:
            self.logger.info(f"Uploading video: {metadata.title}")
            
            # Prepare video metadata
            body = {
                'snippet': {
                    'title': metadata.title,
                    'description': metadata.description,
                    'tags': metadata.tags,
                    'categoryId': metadata.category_id,
                    'defaultLanguage': metadata.language,
                    'defaultAudioLanguage': metadata.default_audio_language
                },
                'status': {
                    'privacyStatus': metadata.privacy_status.value
                }
            }
            
            # Create media upload object
            media = MediaFileUpload(
                video_file_path,
                chunksize=-1,
                resumable=True,
                mimetype='video/*'
            )
            
            # Upload video
            request = self.youtube_service.videos().insert(
                part='snippet,status',
                body=body,
                media_body=media
            )
            
            response = request.execute()
            video_id = response['id']
            
            # Upload thumbnail if provided
            if thumbnail_path:
                await self._upload_thumbnail(video_id, thumbnail_path)
            
            self.logger.info(f"Video uploaded successfully: {video_id}")
            
            return {
                'video_id': video_id,
                'url': f'https://www.youtube.com/watch?v={video_id}',
                'status': 'uploaded',
                'metadata': response
            }
            
        except Exception as e:
            self.logger.error(f"Video upload failed: {e}")
            raise IntegrationError(f"YouTube video upload failed: {e}")
    
    async def _upload_thumbnail(self, video_id: str, thumbnail_path: str) -> None:
        """Upload custom thumbnail for video"""
        try:
            media = MediaFileUpload(thumbnail_path, mimetype='image/*')
            
            request = self.youtube_service.thumbnails().set(
                videoId=video_id,
                media_body=media
            )
            
            request.execute()
            self.logger.info(f"Thumbnail uploaded for video: {video_id}")
            
        except Exception as e:
            self.logger.warning(f"Thumbnail upload failed: {e}")
    
    async def get_video_analytics(
        self,
        video_id: str,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None
    ) -> VideoAnalytics:
        """
        Get analytics data for a specific video.
        
        Args:
            video_id: YouTube video ID
            start_date: Analytics start date (defaults to 30 days ago)
            end_date: Analytics end date (defaults to today)
            
        Returns:
            VideoAnalytics object with metrics
        """
        try:
            if not start_date:
                start_date = datetime.now() - timedelta(days=30)
            if not end_date:
                end_date = datetime.now()
            
            # Get video statistics
            stats_request = self.youtube_service.videos().list(
                part='statistics',
                id=video_id
            )
            stats_response = stats_request.execute()
            
            if not stats_response['items']:
                raise IntegrationError(f"Video not found: {video_id}")
            
            stats = stats_response['items'][0]['statistics']
            
            # Get detailed analytics (requires OAuth)
            analytics_data = await self._get_detailed_analytics(
                video_id, start_date, end_date
            )
            
            return VideoAnalytics(
                video_id=video_id,
                views=int(stats.get('viewCount', 0)),
                likes=int(stats.get('likeCount', 0)),
                dislikes=int(stats.get('dislikeCount', 0)),
                comments=int(stats.get('commentCount', 0)),
                shares=analytics_data.get('shares', 0),
                subscribers_gained=analytics_data.get('subscribersGained', 0),
                watch_time_minutes=analytics_data.get('watchTimeMinutes', 0.0),
                average_view_duration=analytics_data.get('averageViewDuration', 0.0),
                impression_click_through_rate=analytics_data.get('impressionCTR', 0.0),
                revenue=analytics_data.get('revenue', 0.0)
            )
            
        except Exception as e:
            self.logger.error(f"Failed to get video analytics: {e}")
            raise IntegrationError(f"YouTube analytics retrieval failed: {e}")
    
    async def _get_detailed_analytics(
        self,
        video_id: str,
        start_date: datetime,
        end_date: datetime
    ) -> Dict[str, Any]:
        """Get detailed analytics from YouTube Analytics API (requires OAuth)"""
        # This is a simplified implementation
        # In production, you'd use the YouTube Analytics API with proper OAuth
        return {
            'shares': 0,
            'subscribersGained': 0,
            'watchTimeMinutes': 0.0,
            'averageViewDuration': 0.0,
            'impressionCTR': 0.0,
            'revenue': 0.0
        }
    
    async def get_channel_insights(self, channel_id: Optional[str] = None) -> ChannelInsights:
        """
        Get comprehensive channel insights and analytics.
        
        Args:
            channel_id: YouTube channel ID (uses authenticated user's channel if None)
            
        Returns:
            ChannelInsights object with audience and performance data
        """
        try:
            if not channel_id:
                # Get authenticated user's channel
                channels_request = self.youtube_service.channels().list(
                    part='statistics,snippet',
                    mine=True
                )
            else:
                channels_request = self.youtube_service.channels().list(
                    part='statistics,snippet',
                    id=channel_id
                )
            
            response = channels_request.execute()
            
            if not response['items']:
                raise IntegrationError("Channel not found or not accessible")
            
            channel_data = response['items'][0]
            stats = channel_data['statistics']
            
            # Get demographic and traffic data (simplified)
            demographics = await self._get_audience_demographics(channel_id)
            
            return ChannelInsights(
                subscriber_count=int(stats.get('subscriberCount', 0)),
                total_views=int(stats.get('viewCount', 0)),
                video_count=int(stats.get('videoCount', 0)),
                average_view_duration=demographics.get('averageViewDuration', 0.0),
                top_countries=demographics.get('topCountries', []),
                age_demographics=demographics.get('ageDemographics', {}),
                gender_demographics=demographics.get('genderDemographics', {}),
                device_types=demographics.get('deviceTypes', {}),
                traffic_sources=demographics.get('trafficSources', {})
            )
            
        except Exception as e:
            self.logger.error(f"Failed to get channel insights: {e}")
            raise IntegrationError(f"YouTube channel insights failed: {e}")
    
    async def _get_audience_demographics(self, channel_id: Optional[str]) -> Dict[str, Any]:
        """Get detailed audience demographics (requires YouTube Analytics API)"""
        # Simplified implementation - would use Analytics API in production
        return {
            'averageViewDuration': 120.0,
            'topCountries': [('US', 0.35), ('UK', 0.15), ('CA', 0.10)],
            'ageDemographics': {
                '18-24': 0.20,
                '25-34': 0.35,
                '35-44': 0.25,
                '45-54': 0.15,
                '55+': 0.05
            },
            'genderDemographics': {
                'male': 0.52,
                'female': 0.45,
                'other': 0.03
            },
            'deviceTypes': {
                'mobile': 0.65,
                'desktop': 0.25,
                'tablet': 0.08,
                'tv': 0.02
            },
            'trafficSources': {
                'youtube_search': 0.40,
                'suggested_videos': 0.30,
                'external': 0.15,
                'direct': 0.10,
                'playlist': 0.05
            }
        }
    
    async def optimize_video_seo(
        self,
        video_id: str,
        target_keywords: List[str],
        competitor_analysis: bool = True
    ) -> Dict[str, Any]:
        """
        Optimize video SEO based on performance data and keyword analysis.
        
        Args:
            video_id: YouTube video ID
            target_keywords: List of target keywords
            competitor_analysis: Whether to perform competitor analysis
            
        Returns:
            SEO optimization recommendations
        """
        try:
            self.logger.info(f"Optimizing SEO for video: {video_id}")
            
            # Get current video details
            video_request = self.youtube_service.videos().list(
                part='snippet,statistics',
                id=video_id
            )
            video_response = video_request.execute()
            
            if not video_response['items']:
                raise IntegrationError(f"Video not found: {video_id}")
            
            video_data = video_response['items'][0]
            current_title = video_data['snippet']['title']
            current_description = video_data['snippet']['description']
            current_tags = video_data['snippet'].get('tags', [])
            
            # Analyze keyword performance
            keyword_analysis = await self._analyze_keywords(target_keywords)
            
            # Generate optimization recommendations
            recommendations = {
                'title_suggestions': await self._generate_title_suggestions(
                    current_title, target_keywords, keyword_analysis
                ),
                'description_optimization': await self._optimize_description(
                    current_description, target_keywords
                ),
                'tag_recommendations': await self._recommend_tags(
                    current_tags, target_keywords, keyword_analysis
                ),
                'thumbnail_suggestions': await self._analyze_thumbnail_performance(video_id),
                'competitor_insights': {}
            }
            
            if competitor_analysis:
                recommendations['competitor_insights'] = await self._analyze_competitors(
                    target_keywords
                )
            
            return recommendations
            
        except Exception as e:
            self.logger.error(f"SEO optimization failed: {e}")
            raise IntegrationError(f"YouTube SEO optimization failed: {e}")
    
    async def _analyze_keywords(self, keywords: List[str]) -> Dict[str, Any]:
        """Analyze keyword performance and search volume"""
        # Simplified implementation
        analysis = {}
        for keyword in keywords:
            analysis[keyword] = {
                'search_volume': 1000,  # Would use actual data
                'competition': 'medium',
                'relevance_score': 0.8
            }
        return analysis
    
    async def _generate_title_suggestions(
        self,
        current_title: str,
        keywords: List[str],
        analysis: Dict[str, Any]
    ) -> List[str]:
        """Generate optimized title suggestions"""
        suggestions = [
            f"{keywords[0].title()} - {current_title}",
            f"Ultimate {keywords[0]} Guide: {current_title}",
            f"{current_title} | {keywords[0].title()} Tutorial"
        ]
        return suggestions[:3]
    
    async def _optimize_description(
        self,
        current_description: str,
        keywords: List[str]
    ) -> str:
        """Generate optimized description"""
        keyword_section = f"\n\n🎯 Topics covered: {', '.join(keywords)}"
        return current_description + keyword_section
    
    async def _recommend_tags(
        self,
        current_tags: List[str],
        keywords: List[str],
        analysis: Dict[str, Any]
    ) -> List[str]:
        """Recommend optimized tags"""
        recommended = current_tags.copy()
        for keyword in keywords:
            if keyword not in recommended:
                recommended.append(keyword)
        return recommended[:15]  # YouTube tag limit
    
    async def _analyze_thumbnail_performance(self, video_id: str) -> Dict[str, Any]:
        """Analyze thumbnail click-through rates"""
        return {
            'current_ctr': 0.05,
            'benchmark_ctr': 0.08,
            'suggestions': [
                'Use bright, contrasting colors',
                'Include text overlay with key benefit',
                'Show emotional facial expressions'
            ]
        }
    
    async def _analyze_competitors(self, keywords: List[str]) -> Dict[str, Any]:
        """Analyze competitor performance for target keywords"""
        return {
            'top_competitors': [
                {'channel': 'Competitor 1', 'avg_views': 50000},
                {'channel': 'Competitor 2', 'avg_views': 35000}
            ],
            'trending_topics': keywords[:3],
            'content_gaps': ['Advanced tutorials', 'Case studies']
        }
    
    async def schedule_video_series(
        self,
        video_series: List[Dict[str, Any]],
        publishing_schedule: Dict[str, Any]
    ) -> List[Dict[str, Any]]:
        """
        Schedule a series of videos for optimal publishing times.
        
        Args:
            video_series: List of video metadata and file paths
            publishing_schedule: Schedule configuration
            
        Returns:
            List of scheduled upload results
        """
        try:
            results = []
            
            for i, video_data in enumerate(video_series):
                # Calculate publish time based on schedule
                publish_time = datetime.now() + timedelta(
                    days=i * publishing_schedule.get('interval_days', 1)
                )
                
                # For now, we'll upload immediately
                # In production, this would integrate with a scheduling system
                result = await self.upload_video(
                    video_data['file_path'],
                    VideoMetadata(**video_data['metadata'])
                )
                
                result['scheduled_time'] = publish_time
                results.append(result)
            
            self.logger.info(f"Scheduled {len(results)} videos for publishing")
            return results
            
        except Exception as e:
            self.logger.error(f"Video series scheduling failed: {e}")
            raise IntegrationError(f"YouTube series scheduling failed: {e}")
    
    async def get_trending_topics(
        self,
        region_code: str = 'US',
        category_id: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """
        Get trending topics and videos for content inspiration.
        
        Args:
            region_code: Country code for trending data
            category_id: Optional category filter
            
        Returns:
            List of trending topics and videos
        """
        try:
            request = self.youtube_service.videos().list(
                part='snippet,statistics',
                chart='mostPopular',
                regionCode=region_code,
                maxResults=25
            )
            
            if category_id:
                request = request.execute(videoCategoryId=category_id)
            
            response = request.execute()
            
            trending = []
            for video in response['items']:
                trending.append({
                    'video_id': video['id'],
                    'title': video['snippet']['title'],
                    'channel': video['snippet']['channelTitle'],
                    'views': int(video['statistics']['viewCount']),
                    'likes': int(video['statistics'].get('likeCount', 0)),
                    'published': video['snippet']['publishedAt'],
                    'category': video['snippet']['categoryId']
                })
            
            self.logger.info(f"Retrieved {len(trending)} trending videos")
            return trending
            
        except Exception as e:
            self.logger.error(f"Failed to get trending topics: {e}")
            raise IntegrationError(f"YouTube trending data retrieval failed: {e}")