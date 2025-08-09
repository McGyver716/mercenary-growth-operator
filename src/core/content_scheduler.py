"""
Content Scheduler - Advanced content planning, scheduling, and optimization system.

Handles content calendar management, multi-platform scheduling, performance optimization,
and automated content generation workflows.
"""

import asyncio
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass, field
from enum import Enum
from uuid import uuid4
import hashlib
import random

from ..utils.logging import get_logger
from ..utils.exceptions import ContentError, SchedulingError


class ContentType(Enum):
    TIKTOK_VIDEO = "tiktok_video"
    INSTAGRAM_POST = "instagram_post"
    INSTAGRAM_REEL = "instagram_reel"
    INSTAGRAM_STORY = "instagram_story"
    YOUTUBE_VIDEO = "youtube_video"
    YOUTUBE_SHORT = "youtube_short"
    EMAIL_NEWSLETTER = "email_newsletter"
    BLOG_POST = "blog_post"
    TWITTER_THREAD = "twitter_thread"
    LINKEDIN_POST = "linkedin_post"


class ContentStatus(Enum):
    DRAFT = "draft"
    SCHEDULED = "scheduled"
    PUBLISHED = "published"
    FAILED = "failed"
    ARCHIVED = "archived"


class PlatformType(Enum):
    TIKTOK = "tiktok"
    INSTAGRAM = "instagram"
    YOUTUBE = "youtube"
    EMAIL = "email"
    BLOG = "blog"
    TWITTER = "twitter"
    LINKEDIN = "linkedin"


class ContentTheme(Enum):
    BOOK_PROMOTION = "book_promotion"
    BEHIND_SCENES = "behind_scenes"
    WRITING_TIPS = "writing_tips"
    AUTHOR_LIFE = "author_life"
    CHARACTER_INSIGHTS = "character_insights"
    THRILLER_FACTS = "thriller_facts"
    INDUSTRY_NEWS = "industry_news"
    PERSONAL_STORY = "personal_story"
    ENGAGEMENT = "engagement"
    EDUCATIONAL = "educational"


@dataclass
class ContentAsset:
    """Content asset (video, image, text, etc.)"""
    id: str = field(default_factory=lambda: str(uuid4()))
    asset_type: str = "text"  # text, image, video, audio
    file_path: Optional[str] = None
    content: str = ""
    metadata: Dict[str, Any] = field(default_factory=dict)
    file_size: int = 0
    duration_seconds: int = 0  # For video/audio
    dimensions: Tuple[int, int] = (0, 0)  # width, height for images/videos


@dataclass
class ContentPiece:
    """Individual piece of content"""
    id: str = field(default_factory=lambda: str(uuid4())
    title: str = ""
    content_type: ContentType = ContentType.TIKTOK_VIDEO
    theme: ContentTheme = ContentTheme.BOOK_PROMOTION
    status: ContentStatus = ContentStatus.DRAFT
    
    # Content data
    caption: str = ""
    hashtags: List[str] = field(default_factory=list)
    assets: List[ContentAsset] = field(default_factory=list)
    
    # Scheduling
    scheduled_time: Optional[datetime] = None
    published_time: Optional[datetime] = None
    platform: PlatformType = PlatformType.TIKTOK
    
    # Performance tracking
    views: int = 0
    likes: int = 0
    shares: int = 0
    comments: int = 0
    clicks: int = 0
    conversions: int = 0
    
    # Campaign association
    campaign_id: Optional[str] = None
    ab_test_id: Optional[str] = None
    variant_id: Optional[str] = None
    
    # Metadata
    created_at: datetime = field(default_factory=datetime.now)
    updated_at: datetime = field(default_factory=datetime.now)
    created_by: str = "system"
    notes: str = ""
    
    @property
    def engagement_rate(self) -> float:
        """Calculate engagement rate"""
        total_engagements = self.likes + self.shares + self.comments
        return (total_engagements / self.views * 100) if self.views > 0 else 0.0
    
    @property
    def click_through_rate(self) -> float:
        """Calculate click-through rate"""
        return (self.clicks / self.views * 100) if self.views > 0 else 0.0
    
    @property
    def conversion_rate(self) -> float:
        """Calculate conversion rate"""
        return (self.conversions / self.clicks * 100) if self.clicks > 0 else 0.0


@dataclass
class ContentTemplate:
    """Template for generating content"""
    id: str = field(default_factory=lambda: str(uuid4())
    name: str = ""
    content_type: ContentType = ContentType.TIKTOK_VIDEO
    theme: ContentTheme = ContentTheme.BOOK_PROMOTION
    
    # Template structure
    title_templates: List[str] = field(default_factory=list)
    caption_templates: List[str] = field(default_factory=list)
    hashtag_groups: List[List[str]] = field(default_factory=list)
    
    # Performance data
    usage_count: int = 0
    avg_engagement_rate: float = 0.0
    avg_conversion_rate: float = 0.0
    
    # Metadata
    created_at: datetime = field(default_factory=datetime.now)
    is_active: bool = True


@dataclass
class ContentCalendar:
    """Content calendar for planning and scheduling"""
    id: str = field(default_factory=lambda: str(uuid4())
    name: str = ""
    start_date: datetime = field(default_factory=datetime.now)
    end_date: datetime = field(default_factory=lambda: datetime.now() + timedelta(days=30))
    
    # Calendar configuration
    platforms: List[PlatformType] = field(default_factory=list)
    posting_schedule: Dict[str, Any] = field(default_factory=dict)  # Platform-specific schedules
    content_themes: Dict[str, float] = field(default_factory=dict)  # Theme distribution percentages
    
    # Content planning
    planned_content: List[str] = field(default_factory=list)  # Content piece IDs
    content_goals: Dict[str, Any] = field(default_factory=dict)
    
    # Metadata
    created_at: datetime = field(default_factory=datetime.now)
    updated_at: datetime = field(default_factory=datetime.now)
    is_active: bool = True


class ContentScheduler:
    """
    Advanced content scheduling and optimization system for multi-platform growth.
    
    Features:
    - Multi-platform content calendar management
    - Automated content generation from templates
    - Optimal timing analysis and scheduling
    - Performance-based content optimization
    - A/B testing integration for content variants
    - Cross-platform content repurposing
    - Automated hashtag and SEO optimization
    """
    
    def __init__(self, config: Dict[str, Any] = None):
        self.config = config or {}
        self.logger = get_logger(__name__)
        
        # Content storage
        self.content_pieces: Dict[str, ContentPiece] = {}
        self.templates: Dict[str, ContentTemplate] = {}
        self.calendars: Dict[str, ContentCalendar] = {}
        
        # Scheduling queues
        self.scheduled_queue: List[ContentPiece] = []
        self.publishing_queue: List[ContentPiece] = []
        
        # Performance analytics
        self.performance_data: Dict[str, Dict[str, Any]] = {}
        self.optimal_times: Dict[PlatformType, List[datetime]] = {}
        
        # Content generation
        self.content_generators: Dict[ContentType, Any] = {}
        self.hashtag_pools: Dict[ContentTheme, List[str]] = {}
        
        # Configuration
        self.auto_scheduling_enabled = True
        self.performance_optimization_enabled = True
        self.batch_processing_size = 10
        
        # Initialize default templates and hashtag pools
        self._initialize_default_data()
        
        self.logger.info("Content Scheduler initialized")
    
    async def create_content_piece(
        self,
        title: str,
        content_type: ContentType,
        platform: PlatformType,
        theme: ContentTheme,
        caption: str = "",
        hashtags: List[str] = None,
        scheduled_time: datetime = None,
        campaign_id: str = None
    ) -> ContentPiece:
        """Create a new content piece"""
        
        content = ContentPiece(
            title=title,
            content_type=content_type,
            platform=platform,
            theme=theme,
            caption=caption,
            hashtags=hashtags or [],
            scheduled_time=scheduled_time,
            campaign_id=campaign_id
        )
        
        # Auto-generate hashtags if not provided
        if not content.hashtags:
            content.hashtags = await self._generate_hashtags(content.theme, platform)
        
        # Optimize caption if needed
        if content.caption:
            content.caption = await self._optimize_caption(content.caption, platform)
        
        self.content_pieces[content.id] = content
        
        # Add to scheduling queue if scheduled
        if content.scheduled_time:
            content.status = ContentStatus.SCHEDULED
            self.scheduled_queue.append(content)
            self.scheduled_queue.sort(key=lambda x: x.scheduled_time or datetime.max)
        
        self.logger.info(f"Created content piece: {title} ({content.id})")
        return content
    
    async def create_content_from_template(
        self,
        template_id: str,
        platform: PlatformType,
        scheduled_time: datetime = None,
        variables: Dict[str, str] = None
    ) -> ContentPiece:
        """Generate content from a template"""
        
        template = self.templates.get(template_id)
        if not template:
            raise ContentError(f"Template {template_id} not found")
        
        variables = variables or {}
        
        # Generate title from template
        title_template = random.choice(template.title_templates) if template.title_templates else "Generated Content"
        title = self._apply_template_variables(title_template, variables)
        
        # Generate caption from template
        caption_template = random.choice(template.caption_templates) if template.caption_templates else ""
        caption = self._apply_template_variables(caption_template, variables)
        
        # Select hashtag group
        hashtags = random.choice(template.hashtag_groups) if template.hashtag_groups else []
        
        content = await self.create_content_piece(
            title=title,
            content_type=template.content_type,
            platform=platform,
            theme=template.theme,
            caption=caption,
            hashtags=hashtags,
            scheduled_time=scheduled_time
        )
        
        # Update template usage
        template.usage_count += 1
        
        self.logger.info(f"Generated content from template: {template.name}")
        return content
    
    async def create_content_calendar(
        self,
        name: str,
        start_date: datetime,
        duration_days: int,
        platforms: List[PlatformType],
        posting_frequency: Dict[PlatformType, int],  # Posts per day per platform
        theme_distribution: Dict[ContentTheme, float] = None
    ) -> ContentCalendar:
        """Create a comprehensive content calendar"""
        
        calendar = ContentCalendar(
            name=name,
            start_date=start_date,
            end_date=start_date + timedelta(days=duration_days),
            platforms=platforms,
            content_themes=theme_distribution or {}
        )
        
        # Generate posting schedule
        for platform in platforms:
            daily_posts = posting_frequency.get(platform, 1)
            optimal_times = await self._get_optimal_posting_times(platform)
            
            calendar.posting_schedule[platform.value] = {
                'posts_per_day': daily_posts,
                'optimal_times': [t.time().isoformat() for t in optimal_times[:daily_posts]],
                'timezone': 'UTC'
            }
        
        # Auto-generate content plan
        await self._generate_content_plan(calendar)
        
        self.calendars[calendar.id] = calendar
        
        self.logger.info(f"Created content calendar: {name} with {len(calendar.planned_content)} pieces")
        return calendar
    
    async def schedule_content_batch(
        self,
        content_ids: List[str],
        start_time: datetime,
        platform: PlatformType,
        interval_hours: int = 24
    ) -> List[str]:
        """Schedule multiple content pieces with optimal timing"""
        
        scheduled_ids = []
        optimal_times = await self._get_optimal_posting_times(platform)
        
        for i, content_id in enumerate(content_ids):
            content = self.content_pieces.get(content_id)
            if not content:
                continue
            
            # Calculate next optimal time
            days_ahead = i // len(optimal_times)
            time_slot = i % len(optimal_times)
            
            schedule_date = start_time.date() + timedelta(days=days_ahead)
            schedule_time = optimal_times[time_slot].time()
            scheduled_datetime = datetime.combine(schedule_date, schedule_time)
            
            # Update content
            content.scheduled_time = scheduled_datetime
            content.status = ContentStatus.SCHEDULED
            content.platform = platform
            content.updated_at = datetime.now()
            
            self.scheduled_queue.append(content)
            scheduled_ids.append(content_id)
        
        # Sort scheduling queue
        self.scheduled_queue.sort(key=lambda x: x.scheduled_time or datetime.max)
        
        self.logger.info(f"Scheduled {len(scheduled_ids)} content pieces for {platform.value}")
        return scheduled_ids
    
    async def process_publishing_queue(self) -> Dict[str, Any]:
        """Process content ready for publishing"""
        
        current_time = datetime.now()
        published_count = 0
        failed_count = 0
        published_content = []
        
        # Find content ready to publish
        ready_content = [
            content for content in self.scheduled_queue
            if content.scheduled_time and content.scheduled_time <= current_time
        ]
        
        for content in ready_content[:self.batch_processing_size]:
            try:
                # Attempt to publish content
                success = await self._publish_content(content)
                
                if success:
                    content.status = ContentStatus.PUBLISHED
                    content.published_time = current_time
                    published_count += 1
                    published_content.append({
                        'id': content.id,
                        'title': content.title,
                        'platform': content.platform.value
                    })
                else:
                    content.status = ContentStatus.FAILED
                    failed_count += 1
                
                # Remove from scheduled queue
                if content in self.scheduled_queue:
                    self.scheduled_queue.remove(content)
                
                content.updated_at = current_time
                
            except Exception as e:
                self.logger.error(f"Failed to publish content {content.id}: {e}")
                content.status = ContentStatus.FAILED
                failed_count += 1
        
        result = {
            'published_count': published_count,
            'failed_count': failed_count,
            'published_content': published_content,
            'queue_remaining': len(self.scheduled_queue)
        }
        
        self.logger.info(f"Publishing batch complete: {published_count} published, {failed_count} failed")
        return result
    
    async def analyze_content_performance(
        self,
        content_id: str,
        timeframe_days: int = 7
    ) -> Dict[str, Any]:
        """Analyze individual content performance"""
        
        content = self.content_pieces.get(content_id)
        if not content:
            raise ContentError(f"Content {content_id} not found")
        
        # Calculate performance metrics
        analysis = {
            'content_id': content_id,
            'title': content.title,
            'platform': content.platform.value,
            'theme': content.theme.value,
            'published_time': content.published_time,
            'metrics': {
                'views': content.views,
                'likes': content.likes,
                'shares': content.shares,
                'comments': content.comments,
                'clicks': content.clicks,
                'conversions': content.conversions,
                'engagement_rate': content.engagement_rate,
                'click_through_rate': content.click_through_rate,
                'conversion_rate': content.conversion_rate
            },
            'benchmarks': await self._get_performance_benchmarks(content.platform, content.theme),
            'recommendations': []
        }
        
        # Generate recommendations
        benchmarks = analysis['benchmarks']
        
        if content.engagement_rate < benchmarks.get('avg_engagement_rate', 0):
            analysis['recommendations'].append("Consider testing different hashtags or posting times to improve engagement")
        
        if content.click_through_rate < benchmarks.get('avg_click_through_rate', 0):
            analysis['recommendations'].append("Optimize caption with stronger call-to-action to increase clicks")
        
        if content.views < benchmarks.get('avg_views', 0):
            analysis['recommendations'].append("Content may need better hook or trending hashtags for visibility")
        
        return analysis
    
    async def optimize_content_schedule(self, calendar_id: str) -> Dict[str, Any]:
        """Optimize content schedule based on performance data"""
        
        calendar = self.calendars.get(calendar_id)
        if not calendar:
            raise ContentError(f"Calendar {calendar_id} not found")
        
        optimization_results = {
            'calendar_id': calendar_id,
            'optimizations': [],
            'projected_improvement': 0.0,
            'recommendations': []
        }
        
        # Analyze current performance by platform
        for platform in calendar.platforms:
            platform_content = [
                content for content in self.content_pieces.values()
                if content.platform == platform and content.campaign_id in [calendar_id]
            ]
            
            if platform_content:
                # Analyze optimal posting times
                best_performing = sorted(platform_content, key=lambda x: x.engagement_rate, reverse=True)[:5]
                optimal_hours = [content.published_time.hour for content in best_performing if content.published_time]
                
                if optimal_hours:
                    # Update posting schedule
                    most_common_hour = max(set(optimal_hours), key=optimal_hours.count)
                    current_times = calendar.posting_schedule.get(platform.value, {}).get('optimal_times', [])
                    
                    optimization_results['optimizations'].append({
                        'platform': platform.value,
                        'change': 'optimal_posting_time',
                        'from': current_times,
                        'to': [f"{most_common_hour:02d}:00:00"],
                        'reason': f"Best performing content posted at {most_common_hour}:00"
                    })
                
                # Analyze theme performance
                theme_performance = {}
                for content in platform_content:
                    theme = content.theme.value
                    if theme not in theme_performance:
                        theme_performance[theme] = []
                    theme_performance[theme].append(content.engagement_rate)
                
                # Find best performing themes
                theme_averages = {
                    theme: sum(rates)/len(rates) 
                    for theme, rates in theme_performance.items() 
                    if rates
                }
                
                if theme_averages:
                    best_theme = max(theme_averages, key=theme_averages.get)
                    optimization_results['recommendations'].append(
                        f"Increase {best_theme} content on {platform.value} - highest engagement rate: {theme_averages[best_theme]:.1f}%"
                    )
        
        calendar.updated_at = datetime.now()
        
        self.logger.info(f"Optimized content schedule for calendar: {calendar.name}")
        return optimization_results
    
    async def generate_content_ideas(
        self,
        theme: ContentTheme,
        platform: PlatformType,
        count: int = 10
    ) -> List[Dict[str, Any]]:
        """Generate content ideas based on theme and platform"""
        
        ideas = []
        
        # Theme-specific content ideas
        if theme == ContentTheme.BOOK_PROMOTION:
            base_ideas = [
                "Share an exciting quote from the book with dramatic visuals",
                "Show the book cover reveal process",
                "Read a thrilling excerpt aloud",
                "Share character backstory insights",
                "Show writing process behind a particular scene",
                "Compare book to popular thriller movies",
                "Share reader testimonials and reactions",
                "Discuss the inspiration behind the story",
                "Show book signing or author events",
                "Create 'what if' scenarios from the book"
            ]
        elif theme == ContentTheme.WRITING_TIPS:
            base_ideas = [
                "Share your daily writing routine",
                "Tips for overcoming writer's block",
                "How to create compelling characters",
                "Plot twist techniques that work",
                "Writing dialogue that sounds natural",
                "Research methods for thrillers",
                "Editing and revision strategies",
                "World-building for fiction writers",
                "How to write authentic action scenes",
                "Building suspense in your narrative"
            ]
        elif theme == ContentTheme.BEHIND_SCENES:
            base_ideas = [
                "Show your writing setup and tools",
                "Day in the life of an author",
                "Share your book outline or notes",
                "Behind-the-scenes of audiobook recording",
                "Show your research materials",
                "Writing struggles and breakthroughs",
                "Share deleted scenes or alternate endings",
                "Show the editing process",
                "Publisher meetings and book deals",
                "Cover design process and decisions"
            ]
        else:
            base_ideas = [
                "Share personal story related to theme",
                "Educational content about topic",
                "Interactive Q&A with audience",
                "Behind-the-scenes of daily life",
                "Tips and advice for followers"
            ]
        
        # Platform-specific adaptations
        for i, base_idea in enumerate(base_ideas[:count]):
            if platform == PlatformType.TIKTOK:
                platform_adaptation = f"Create a 30-60 second video: {base_idea.lower()}"
                content_type = ContentType.TIKTOK_VIDEO
            elif platform == PlatformType.INSTAGRAM:
                platform_adaptation = f"Instagram post/reel: {base_idea.lower()}"
                content_type = ContentType.INSTAGRAM_POST
            elif platform == PlatformType.YOUTUBE:
                platform_adaptation = f"YouTube video/short: {base_idea.lower()}"
                content_type = ContentType.YOUTUBE_VIDEO
            else:
                platform_adaptation = base_idea
                content_type = ContentType.BLOG_POST
            
            # Generate hashtags
            hashtags = await self._generate_hashtags(theme, platform)
            
            idea = {
                'id': str(uuid4()),
                'title': f"{theme.value.replace('_', ' ').title()} Content #{i+1}",
                'description': platform_adaptation,
                'content_type': content_type.value,
                'theme': theme.value,
                'platform': platform.value,
                'suggested_hashtags': hashtags[:10],  # Top 10 hashtags
                'estimated_engagement': self._estimate_content_engagement(theme, platform),
                'priority_score': random.uniform(0.6, 0.95)  # Simulate priority scoring
            }
            
            ideas.append(idea)
        
        # Sort by priority score
        ideas.sort(key=lambda x: x['priority_score'], reverse=True)
        
        self.logger.info(f"Generated {len(ideas)} content ideas for {theme.value} on {platform.value}")
        return ideas
    
    async def _publish_content(self, content: ContentPiece) -> bool:
        """Publish content to the specified platform"""
        
        # In a real implementation, this would:
        # - Connect to platform APIs (TikTok, Instagram, YouTube, etc.)
        # - Upload media files
        # - Post with captions and hashtags
        # - Handle API rate limits and errors
        # - Return success/failure status
        
        self.logger.info(f"Publishing content '{content.title}' to {content.platform.value}")
        
        # Simulate publishing delay and potential failure
        await asyncio.sleep(0.1)  # Simulate API call
        
        # Simulate 95% success rate
        success_rate = 0.95
        return random.random() < success_rate
    
    def _initialize_default_data(self) -> None:
        """Initialize default templates and hashtag pools"""
        
        # Book promotion hashtags
        self.hashtag_pools[ContentTheme.BOOK_PROMOTION] = [
            "#BookPromo", "#NewRelease", "#ThrillerNovel", "#BookLovers", "#ReadingCommunity",
            "#BookRecommendation", "#AuthorLife", "#BookLaunch", "#MustRead", "#BookClub",
            "#Fiction", "#Suspense", "#PageTurner", "#BookWorm", "#BookAddict"
        ]
        
        # Writing tips hashtags
        self.hashtag_pools[ContentTheme.WRITING_TIPS] = [
            "#WritingTips", "#WritersLife", "#WritingAdvice", "#AuthorTips", "#WritingCommunity",
            "#CreativeWriting", "#WritingProcess", "#WritingMotivation", "#WritersBlock", "#Storytelling",
            "#WritingSkills", "#AuthorAdvice", "#WritingInspiration", "#WritingCraft", "#Writer"
        ]
        
        # Behind the scenes hashtags
        self.hashtag_pools[ContentTheme.BEHIND_SCENES] = [
            "#BehindTheScenes", "#AuthorLife", "#WritingLife", "#BookCreation", "#WritingProcess",
            "#DayInTheLife", "#AuthorJourney", "#WritingDesk", "#BookWriting", "#CreativeProcess",
            "#WritingSetup", "#AuthorWork", "#BookMaking", "#WritingRoutine", "#AuthorDaily"
        ]
        
        # Add default templates
        self._create_default_templates()
    
    def _create_default_templates(self) -> None:
        """Create default content templates"""
        
        # Book promotion template
        book_promo_template = ContentTemplate(
            name="Book Promotion",
            content_type=ContentType.TIKTOK_VIDEO,
            theme=ContentTheme.BOOK_PROMOTION,
            title_templates=[
                "New thriller alert! 📚⚡",
                "This book will keep you up all night 🌙",
                "Plot twist you won't see coming! 🔄",
                "Just dropped: {book_title} 📖"
            ],
            caption_templates=[
                "Get ready for the thriller that everyone's talking about! {book_title} is now available. Link in bio 👆 #BookLovers #Thriller",
                "From page one, you'll be hooked. {book_title} - the thriller you've been waiting for! 📚 #NewRelease #MustRead",
                "Warning: This book is addictive! {book_title} will keep you turning pages all night. Get yours now! #PageTurner #BookClub"
            ],
            hashtag_groups=[
                ["#BookPromo", "#Thriller", "#NewRelease", "#BookLovers", "#MustRead"],
                ["#AuthorLife", "#BookLaunch", "#Fiction", "#Suspense", "#ReadingCommunity"],
                ["#PageTurner", "#BookClub", "#BookRecommendation", "#BookWorm", "#BookAddict"]
            ]
        )
        
        self.templates[book_promo_template.id] = book_promo_template
        
        # Writing tips template
        writing_tips_template = ContentTemplate(
            name="Writing Tips",
            content_type=ContentType.TIKTOK_VIDEO,
            theme=ContentTheme.WRITING_TIPS,
            title_templates=[
                "Writing tip that changed everything ✍️",
                "How to write {topic} like a pro 📝",
                "Writer's secret revealed! 🤫",
                "This will improve your writing immediately ⚡"
            ],
            caption_templates=[
                "Here's a writing tip that completely transformed my storytelling: {tip_description} Try it and let me know how it works! #WritingTips #AuthorLife",
                "Want to improve your writing? Here's what works: {tip_description} Save this post for later! #WritingAdvice #WritersLife",
                "Writing hack alert! 🚨 {tip_description} This simple technique will level up your stories! #WritingCommunity #AuthorTips"
            ],
            hashtag_groups=[
                ["#WritingTips", "#AuthorLife", "#WritingAdvice", "#WritersLife", "#CreativeWriting"],
                ["#WritingProcess", "#WritingCommunity", "#AuthorTips", "#WritingMotivation", "#Storytelling"],
                ["#WritingSkills", "#AuthorAdvice", "#WritingInspiration", "#WritingCraft", "#Writer"]
            ]
        )
        
        self.templates[writing_tips_template.id] = writing_tips_template
    
    async def _generate_hashtags(self, theme: ContentTheme, platform: PlatformType, count: int = 15) -> List[str]:
        """Generate optimized hashtags for content"""
        
        base_hashtags = self.hashtag_pools.get(theme, [])
        
        # Platform-specific hashtags
        if platform == PlatformType.TIKTOK:
            platform_hashtags = ["#TikTok", "#ForYou", "#Viral", "#Trending", "#FYP"]
        elif platform == PlatformType.INSTAGRAM:
            platform_hashtags = ["#Instagram", "#Insta", "#IG", "#Reels", "#IGReels"]
        elif platform == PlatformType.YOUTUBE:
            platform_hashtags = ["#YouTube", "#YouTubeShorts", "#Video", "#Subscribe", "#Content"]
        else:
            platform_hashtags = []
        
        # Combine and shuffle
        all_hashtags = base_hashtags + platform_hashtags
        selected_hashtags = random.sample(all_hashtags, min(count, len(all_hashtags)))
        
        return selected_hashtags
    
    async def _optimize_caption(self, caption: str, platform: PlatformType) -> str:
        """Optimize caption for platform-specific best practices"""
        
        # Platform-specific optimization
        if platform == PlatformType.TIKTOK:
            # TikTok prefers shorter, punchier captions
            if len(caption) > 150:
                # Truncate and add engagement hook
                caption = caption[:140] + "... More in comments! 👇"
        elif platform == PlatformType.INSTAGRAM:
            # Instagram allows longer captions, add line breaks for readability
            if len(caption) > 100:
                sentences = caption.split('. ')
                formatted_sentences = []
                for i, sentence in enumerate(sentences):
                    formatted_sentences.append(sentence)
                    if (i + 1) % 2 == 0:  # Add line break every 2 sentences
                        formatted_sentences.append('\n')
                caption = '. '.join(formatted_sentences)
        
        # Add call-to-action if missing
        if not any(cta in caption.lower() for cta in ['link in bio', 'comment', 'share', 'follow', 'dm']):
            caption += " Link in bio for more! 👆"
        
        return caption
    
    async def _get_optimal_posting_times(self, platform: PlatformType) -> List[datetime]:
        """Get optimal posting times for a platform"""
        
        # In a real implementation, this would analyze historical performance data
        # For now, use industry best practices
        
        base_date = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
        
        if platform == PlatformType.TIKTOK:
            # TikTok optimal times (general): 9 AM, 12 PM, 7 PM
            optimal_hours = [9, 12, 19]
        elif platform == PlatformType.INSTAGRAM:
            # Instagram optimal times: 11 AM, 1 PM, 5 PM
            optimal_hours = [11, 13, 17]
        elif platform == PlatformType.YOUTUBE:
            # YouTube optimal times: 2 PM, 6 PM, 9 PM
            optimal_hours = [14, 18, 21]
        else:
            # Default times
            optimal_hours = [10, 15, 20]
        
        optimal_times = [base_date.replace(hour=hour) for hour in optimal_hours]
        return optimal_times
    
    async def _generate_content_plan(self, calendar: ContentCalendar) -> None:
        """Generate content plan for a calendar"""
        
        total_days = (calendar.end_date - calendar.start_date).days
        content_plan = []
        
        for platform in calendar.platforms:
            daily_posts = calendar.posting_schedule.get(platform.value, {}).get('posts_per_day', 1)
            
            for day in range(total_days):
                post_date = calendar.start_date + timedelta(days=day)
                
                for post_num in range(daily_posts):
                    # Select theme based on distribution
                    if calendar.content_themes:
                        theme_weights = list(calendar.content_themes.values())
                        themes = list(calendar.content_themes.keys())
                        selected_theme = random.choices(themes, weights=theme_weights)[0]
                        theme_enum = ContentTheme(selected_theme)
                    else:
                        theme_enum = random.choice(list(ContentTheme))
                    
                    # Determine content type based on platform
                    if platform == PlatformType.TIKTOK:
                        content_type = ContentType.TIKTOK_VIDEO
                    elif platform == PlatformType.INSTAGRAM:
                        content_type = random.choice([ContentType.INSTAGRAM_POST, ContentType.INSTAGRAM_REEL])
                    elif platform == PlatformType.YOUTUBE:
                        content_type = random.choice([ContentType.YOUTUBE_VIDEO, ContentType.YOUTUBE_SHORT])
                    else:
                        content_type = ContentType.BLOG_POST
                    
                    # Create content piece
                    title = f"{theme_enum.value.replace('_', ' ').title()} - Day {day+1} Post {post_num+1}"
                    
                    content = await self.create_content_piece(
                        title=title,
                        content_type=content_type,
                        platform=platform,
                        theme=theme_enum,
                        scheduled_time=post_date
                    )
                    
                    content_plan.append(content.id)
        
        calendar.planned_content = content_plan
    
    def _apply_template_variables(self, template_text: str, variables: Dict[str, str]) -> str:
        """Apply variables to template text"""
        
        result = template_text
        for key, value in variables.items():
            placeholder = f"{{{key}}}"
            result = result.replace(placeholder, value)
        
        # Remove any remaining placeholders
        import re
        result = re.sub(r'\{[^}]+\}', '[PLACEHOLDER]', result)
        
        return result
    
    async def _get_performance_benchmarks(self, platform: PlatformType, theme: ContentTheme) -> Dict[str, float]:
        """Get performance benchmarks for platform and theme combination"""
        
        # In a real implementation, this would query historical data
        # For now, return simulated benchmarks
        
        base_benchmarks = {
            'avg_views': 1000,
            'avg_likes': 50,
            'avg_shares': 10,
            'avg_comments': 5,
            'avg_clicks': 20,
            'avg_conversions': 2,
            'avg_engagement_rate': 5.0,
            'avg_click_through_rate': 2.0,
            'avg_conversion_rate': 10.0
        }
        
        # Adjust based on platform
        if platform == PlatformType.TIKTOK:
            base_benchmarks['avg_views'] *= 2  # TikTok typically gets higher views
            base_benchmarks['avg_engagement_rate'] *= 1.5
        elif platform == PlatformType.YOUTUBE:
            base_benchmarks['avg_views'] *= 0.5  # YouTube views typically lower but higher quality
            base_benchmarks['avg_conversions'] *= 2
        
        # Adjust based on theme
        if theme == ContentTheme.BOOK_PROMOTION:
            base_benchmarks['avg_conversions'] *= 3  # Promotional content converts better
        elif theme == ContentTheme.EDUCATIONAL:
            base_benchmarks['avg_engagement_rate'] *= 1.2  # Educational content gets more engagement
        
        return base_benchmarks
    
    def _estimate_content_engagement(self, theme: ContentTheme, platform: PlatformType) -> Dict[str, float]:
        """Estimate potential engagement for content"""
        
        base_engagement = {
            'estimated_views': random.uniform(500, 2000),
            'estimated_likes': random.uniform(25, 100),
            'estimated_shares': random.uniform(5, 20),
            'estimated_comments': random.uniform(2, 15)
        }
        
        # Platform multipliers
        if platform == PlatformType.TIKTOK:
            multiplier = random.uniform(1.5, 3.0)  # TikTok can go viral
        elif platform == PlatformType.INSTAGRAM:
            multiplier = random.uniform(1.0, 2.0)
        else:
            multiplier = random.uniform(0.8, 1.5)
        
        # Theme multipliers
        if theme in [ContentTheme.BOOK_PROMOTION, ContentTheme.BEHIND_SCENES]:
            theme_multiplier = random.uniform(1.2, 1.8)
        else:
            theme_multiplier = random.uniform(0.9, 1.3)
        
        final_multiplier = multiplier * theme_multiplier
        
        return {
            key: value * final_multiplier 
            for key, value in base_engagement.items()
        }