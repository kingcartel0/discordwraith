
#!/usr/bin/env python3
"""
Comprehensive Discord Assets Scraper Runner
Finds all available Discord nameplates, profile effects, and collectibles
"""

import asyncio
import json
import sys
from enhanced_discord_assets_scraper import EnhancedDiscordAssetsScraper
from utils.authentic_discord_collectibles import AuthenticDiscordCollectibles

async def main():
    print("🚀 Starting Comprehensive Discord Assets Collection...")
    
    # Initialize scraper
    scraper = EnhancedDiscordAssetsScraper()
    await scraper.init_session()
    
    try:
        # Run comprehensive scraping
        print("📡 Running enhanced asset scraping...")
        results = await scraper.main()
        
        # Load existing authentic collectibles
        collectibles = AuthenticDiscordCollectibles()
        
        # Merge with scraped results
        print("🔄 Merging with existing authentic assets...")
        
        # Update authentic assets with newly found ones
        for category in ['nameplates', 'profile_effects', 'decorations']:
            if category in scraper.found_assets:
                print(f"📊 Found {len(scraper.found_assets[category])} {category}")
                
                # Show some examples
                for asset in scraper.found_assets[category][:5]:  # First 5 examples
                    print(f"  • {asset['url']}")
                    if asset.get('alt'):
                        print(f"    Description: {asset['alt']}")
        
        # Save comprehensive results
        comprehensive_data = {
            'scraping_results': results,
            'asset_summary': {
                'nameplates_found': len(scraper.found_assets.get('nameplates', [])),
                'profile_effects_found': len(scraper.found_assets.get('profile_effects', [])),
                'decorations_found': len(scraper.found_assets.get('decorations', [])),
                'badges_found': len(scraper.found_assets.get('badges', [])),
                'themes_found': len(scraper.found_assets.get('themes', [])),
                'total_assets': sum(len(assets) for assets in scraper.found_assets.values())
            },
            'categorized_assets': scraper.found_assets,
            'authentic_collectibles_summary': collectibles.get_collectible_metadata()
        }
        
        with open('comprehensive_discord_collectibles.json', 'w') as f:
            json.dump(comprehensive_data, f, indent=2)
            
        print("\n✅ Comprehensive asset collection completed!")
        print("📁 Results saved to comprehensive_discord_collectibles.json")
        print(f"\n🎭 Final Asset Count:")
        print(f"  Nameplates: {comprehensive_data['asset_summary']['nameplates_found']}")
        print(f"  Profile Effects: {comprehensive_data['asset_summary']['profile_effects_found']}")
        print(f"  Avatar Decorations: {comprehensive_data['asset_summary']['decorations_found']}")
        print(f"  Badges: {comprehensive_data['asset_summary']['badges_found']}")
        print(f"  Themes: {comprehensive_data['asset_summary']['themes_found']}")
        print(f"  Total Assets: {comprehensive_data['asset_summary']['total_assets']}")
        
        return comprehensive_data
        
    except Exception as e:
        print(f"❌ Error during comprehensive scraping: {e}")
        return None
    finally:
        await scraper.close_session()

if __name__ == "__main__":
    try:
        results = asyncio.run(main())
        if results:
            print("\n🎯 Scraping completed successfully!")
        else:
            print("\n❌ Scraping failed!")
            sys.exit(1)
    except KeyboardInterrupt:
        print("\n🛑 Scraping interrupted by user")
        sys.exit(0)
    except Exception as e:
        print(f"\n💥 Unexpected error: {e}")
        sys.exit(1)
