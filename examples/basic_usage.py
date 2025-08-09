#!/usr/bin/env python3
"""
Basic usage example for Mercenary Growth Operator
Demonstrates how to set up and run autonomous growth campaigns
"""

import asyncio
import os
from datetime import datetime
from pathlib import Path

# Add parent directory to path for imports
import sys
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.core.campaign_manager import CampaignManager
from src.core.ab_testing import ABTestingFramework
from src.core.kpi_tracker import KPITracker
from src.core.revenue_engine import RevenueEngine
from src.core.pricing_optimizer import PricingOptimizer

async def run_basic_campaign():
    """Run a basic multi-channel growth campaign"""
    
    print("🚀 Starting Mercenary Growth Operator...")
    print("-" * 50)
    
    # Initialize core components
    campaign_manager = CampaignManager()
    ab_testing = ABTestingFramework()
    kpi_tracker = KPITracker()
    
    # Create a test campaign
    campaign = await campaign_manager.create_campaign(
        name="Product Launch Campaign",
        channels=["tiktok", "youtube", "email"],
        budget=1000.0,
        duration_days=30,
        goals={
            "followers": 10000,
            "conversions": 500,
            "revenue": 5000
        }
    )
    
    print(f"✅ Campaign created: {campaign['name']}")
    print(f"   Channels: {', '.join(campaign['channels'])}")
    print(f"   Budget: ${campaign['budget']}")
    print(f"   Duration: {campaign['duration_days']} days")
    
    # Set up A/B test for pricing
    print("\n📊 Setting up A/B test for pricing...")
    test = ab_testing.create_test(
        name="Pricing Optimization",
        test_type="pricing",
        variations={
            "control": {"price": 29.99},
            "variant_a": {"price": 39.99},
            "variant_b": {"price": 49.99}
        },
        metric="revenue_per_user",
        sample_size=1000
    )
    
    print(f"   Test: {test['name']}")
    print(f"   Variations: {len(test['variations'])}")
    print(f"   Target metric: {test['metric']}")
    
    # Track initial KPIs
    print("\n📈 Tracking KPIs...")
    kpis = {
        "followers": 1000,
        "engagement_rate": 0.05,
        "conversion_rate": 0.02,
        "revenue": 100.0
    }
    
    for metric, value in kpis.items():
        kpi_tracker.record_metric(metric, value)
        print(f"   {metric}: {value}")
    
    # Simulate campaign execution
    print("\n⚡ Running campaign simulation...")
    for day in range(1, 8):
        print(f"\n   Day {day}:")
        
        # Simulate metrics improvement
        followers = 1000 + (day * 500)
        conversions = 10 + (day * 5)
        revenue = 100 + (day * 50)
        
        kpi_tracker.record_metric("followers", followers)
        kpi_tracker.record_metric("conversions", conversions)
        kpi_tracker.record_metric("revenue", revenue)
        
        print(f"      Followers: {followers}")
        print(f"      Conversions: {conversions}")
        print(f"      Revenue: ${revenue}")
        
        # Check A/B test progress
        if day % 3 == 0:
            # Simulate test data
            ab_testing.record_observation(test['id'], "control", success=True)
            ab_testing.record_observation(test['id'], "variant_a", success=True)
            ab_testing.record_observation(test['id'], "variant_b", success=False)
            
            result = ab_testing.check_significance(test['id'])
            if result and result.get('winner'):
                print(f"      🎯 A/B Test Winner: {result['winner']}")
    
    print("\n" + "=" * 50)
    print("✅ Campaign simulation complete!")
    
    # Generate summary
    summary = kpi_tracker.get_summary()
    print("\n📊 Final Results:")
    print(f"   Total metrics tracked: {summary['total_metrics']}")
    print(f"   Metrics with improvements: {summary['improvements']}")
    print(f"   Average improvement: {summary['avg_improvement']:.1f}%")
    
    return campaign

async def demonstrate_revenue_engine():
    """Demonstrate the revenue generation engine"""
    
    print("\n💰 Starting Revenue Engine Demo...")
    print("-" * 50)
    
    # Initialize revenue engine
    revenue_engine = RevenueEngine()
    await revenue_engine.initialize()
    
    # Add revenue streams
    streams = [
        {
            "name": "Digital Product Sales",
            "type": "product",
            "recurring": False,
            "average_value": 49.99
        },
        {
            "name": "Subscription Service",
            "type": "subscription",
            "recurring": True,
            "average_value": 9.99
        },
        {
            "name": "Affiliate Commissions",
            "type": "affiliate",
            "recurring": False,
            "average_value": 25.00
        }
    ]
    
    for stream in streams:
        revenue_engine.add_revenue_stream(
            stream["name"],
            stream["type"],
            recurring=stream["recurring"],
            average_value=stream["average_value"]
        )
        print(f"   Added: {stream['name']} (${stream['average_value']})")
    
    # Simulate revenue generation
    print("\n📈 Simulating revenue generation...")
    total_revenue = 0
    
    for hour in range(1, 25):
        # Simulate transactions
        if hour % 3 == 0:  # Product sale every 3 hours
            revenue = 49.99
            revenue_engine.record_transaction("product", revenue)
            total_revenue += revenue
            print(f"   Hour {hour:2d}: Product sale - ${revenue}")
        
        if hour % 8 == 0:  # New subscription every 8 hours
            revenue = 9.99
            revenue_engine.record_transaction("subscription", revenue)
            total_revenue += revenue
            print(f"   Hour {hour:2d}: New subscription - ${revenue}")
        
        if hour % 5 == 0:  # Affiliate commission every 5 hours
            revenue = 25.00
            revenue_engine.record_transaction("affiliate", revenue)
            total_revenue += revenue
            print(f"   Hour {hour:2d}: Affiliate commission - ${revenue}")
    
    print(f"\n💰 Total revenue generated: ${total_revenue:.2f}")
    
    # Get revenue report
    report = revenue_engine.get_daily_report()
    print("\n📊 Daily Revenue Report:")
    print(f"   Total transactions: {report['total_transactions']}")
    print(f"   Total revenue: ${report['total_revenue']:.2f}")
    print(f"   Average transaction: ${report['average_transaction']:.2f}")
    print(f"   Best performing stream: {report['best_stream']}")

async def optimize_pricing_demo():
    """Demonstrate pricing optimization"""
    
    print("\n💡 Starting Pricing Optimization Demo...")
    print("-" * 50)
    
    # Initialize pricing optimizer
    optimizer = PricingOptimizer()
    
    # Define products
    products = [
        {"id": "basic", "current_price": 19.99, "cost": 5.00},
        {"id": "pro", "current_price": 49.99, "cost": 15.00},
        {"id": "enterprise", "current_price": 99.99, "cost": 30.00}
    ]
    
    print("📦 Products to optimize:")
    for product in products:
        optimizer.add_product(
            product["id"],
            product["current_price"],
            product["cost"]
        )
        print(f"   {product['id']}: ${product['current_price']} (cost: ${product['cost']})")
    
    # Simulate historical data
    print("\n📊 Simulating price elasticity data...")
    test_prices = [
        {"product": "basic", "price": 14.99, "demand": 150},
        {"product": "basic", "price": 19.99, "demand": 100},
        {"product": "basic", "price": 24.99, "demand": 70},
        {"product": "pro", "price": 39.99, "demand": 80},
        {"product": "pro", "price": 49.99, "demand": 60},
        {"product": "pro", "price": 59.99, "demand": 40},
    ]
    
    for data in test_prices:
        optimizer.record_price_point(
            data["product"],
            data["price"],
            data["demand"]
        )
    
    # Get optimization recommendations
    print("\n🎯 Optimization Recommendations:")
    recommendations = optimizer.get_recommendations()
    
    for rec in recommendations:
        product_id = rec["product_id"]
        current = rec["current_price"]
        recommended = rec["recommended_price"]
        impact = rec["revenue_impact"]
        
        print(f"\n   {product_id}:")
        print(f"      Current price: ${current:.2f}")
        print(f"      Recommended: ${recommended:.2f}")
        print(f"      Revenue impact: {impact:+.1f}%")
        
        if recommended > current:
            print(f"      Action: ⬆️  Increase price by ${recommended - current:.2f}")
        elif recommended < current:
            print(f"      Action: ⬇️  Decrease price by ${current - recommended:.2f}")
        else:
            print(f"      Action: ✅ Optimal price")

async def main():
    """Main demonstration function"""
    
    print("=" * 60)
    print("    MERCENARY GROWTH OPERATOR - DEMONSTRATION")
    print("=" * 60)
    print("\nThis demo showcases the autonomous growth capabilities")
    print("of the Mercenary Growth Operator system.\n")
    
    try:
        # Run demonstrations
        await run_basic_campaign()
        await demonstrate_revenue_engine()
        await optimize_pricing_demo()
        
        print("\n" + "=" * 60)
        print("🎉 All demonstrations completed successfully!")
        print("\nNext steps:")
        print("1. Configure your API keys in .env")
        print("2. Customize campaign parameters")
        print("3. Deploy and monitor autonomous operations")
        print("4. Scale successful strategies")
        print("=" * 60)
        
    except Exception as e:
        print(f"\n❌ Error during demonstration: {e}")
        print("Please check your configuration and try again.")

if __name__ == "__main__":
    # Run the async main function
    asyncio.run(main())