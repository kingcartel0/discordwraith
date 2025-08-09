"""
Authentic Discord Collectibles Service
Manages real Discord nameplate and decoration assets from official sources
"""

class AuthenticDiscordCollectibles:
    def __init__(self):
        self.authentic_assets = {
            'nameplates': {
                'official_banner': {
                    'url': 'https://cdn.prod.website-files.com/5f9072399b2640f14d6a2bf4/6801703e88ed1f8cb5d6e459_(DMKT05-NP)Nameplates_BlogBanner_AB_FINAL_V1.png',
                    'description': 'Official Discord Nameplates announcement banner showing stylized nameplates bursting from Discord client',
                    'source': 'Discord Official Blog',
                    'type': 'promotional_banner'
                },
                'nameplate_showcase_1': {
                    'url': 'https://cdn.prod.website-files.com/5f9072399b2640f14d6a2bf4/680170a1b2994cd00027ea36_image8.png',
                    'description': 'Discord nameplate customization showcase',
                    'source': 'Discord Official Blog',
                    'type': 'showcase'
                },
                'nameplate_demo': {
                    'url': 'https://cdn.prod.website-files.com/5f9072399b2640f14d6a2bf4/680170a1fe550b60bc8abf5e_image7.png',
                    'description': 'Discord nameplate demonstration in chat',
                    'source': 'Discord Official Blog',
                    'type': 'demonstration'
                }
            },
            'profile_effects': {
                'effect_showcase': {
                    'url': 'https://cdn.prod.website-files.com/5f9072399b2640f14d6a2bf4/67f597ab8965032c232c7d4a_image4.png',
                    'description': 'Discord profile effects and customization features',
                    'source': 'Discord Official Blog',
                    'type': 'showcase'
                },
                'premium_effects': {
                    'url': 'https://cdn.prod.website-files.com/5f9072399b2640f14d6a2bf4/666cbcfd14d3f28b5309dd93_image5.png',
                    'description': 'Premium Discord profile effects with Nitro features',
                    'source': 'Discord Official Blog',
                    'type': 'premium_showcase'
                },
                'animated_effects': {
                    'url': 'https://cdn.prod.website-files.com/5f9072399b2640f14d6a2bf4/67abb67639ff24df28c02d0d_discord_bhm25_2%20CROPPED.png',
                    'description': 'Animated Discord profile effects celebration',
                    'source': 'Discord Official Blog',
                    'type': 'animated_showcase'
                }
            },
            'avatar_decorations': {
                'freshly_picked': {
                    'url': 'https://cdn.prod.website-files.com/5f9072399b2640f14d6a2bf4/684a0b131c3be3d6f58e5fe9_image3.png',
                    'description': 'Freshly Picked Avatar Decoration obtainable by gifting a friend Nitro',
                    'source': 'Discord Official Blog',
                    'type': 'gift_exclusive'
                },
                'gift_trio': {
                    'url': 'https://cdn.prod.website-files.com/5f9072399b2640f14d6a2bf4/675b74044f5f48260b2905b1_image9.png',
                    'description': 'Three Avatar Decorations available for those who gift Nitro to a friend',
                    'source': 'Discord Official Blog',
                    'type': 'gift_collection'
                },
                'halloween_collection': {
                    'url': 'https://cdn.prod.website-files.com/5f9072399b2640f14d6a2bf4/66fc75572317e763f2ea3632_image2.png',
                    'description': 'Four Halloween-themed Avatar Decorations rising from graves with Nitro gift box',
                    'source': 'Discord Official Blog',
                    'type': 'seasonal_collection'
                }
            },
            'discord_branding': {
                'nelly_pose': {
                    'url': 'https://cdn.prod.website-files.com/6257adef93867e50d84d30e2/678a4b31695af76b1f713594_Discord_Nelly_Pose2_Flying%201.webp',
                    'description': 'Official Discord mascot Nelly in flying pose',
                    'source': 'Discord Branding Kit',
                    'type': 'mascot'
                },
                'wordmark_logo': {
                    'url': 'https://cdn.prod.website-files.com/6257adef93867e50d84d30e2/67ac9b4644222140ae614b06_Wordmark.svg',
                    'description': 'Official Discord wordmark logo in SVG format',
                    'source': 'Discord Branding Kit',
                    'type': 'logo'
                }
            }
        }

    def get_nameplate_examples(self):
        """Get authentic Discord nameplate examples"""
        nameplate_assets = self.authentic_assets['nameplates']
        return {
            'promotional_images': list(nameplate_assets.values()),
            'description': 'Official Discord Nameplates are customizable name displays that appear next to your username in chat',
            'availability': 'Available through Discord Shop with Nitro benefits',
            'example_image': nameplate_assets['official_banner']['url'],
            'showcase_images': [asset['url'] for asset in nameplate_assets.values()],
            'total_assets': len(nameplate_assets)
        }

    def get_profile_effects_examples(self):
        """Get authentic Discord profile effects examples"""
        if 'profile_effects' not in self.authentic_assets:
            return {
                'promotional_images': [],
                'description': 'Discord Profile Effects add visual flair to your profile',
                'availability': 'Available through Discord Shop and special events',
                'example_image': None,
                'total_assets': 0
            }
        
        effects_assets = self.authentic_assets['profile_effects']
        return {
            'promotional_images': list(effects_assets.values()),
            'description': 'Discord Profile Effects add animated visual elements and special effects to your profile',
            'availability': 'Available through Discord Shop, special events, and Nitro perks',
            'example_image': effects_assets['effect_showcase']['url'],
            'showcase_images': [asset['url'] for asset in effects_assets.values()],
            'animated_effects': [asset['url'] for asset in effects_assets.values() if 'animated' in asset.get('type', '')],
            'total_assets': len(effects_assets)
        }

    def get_decoration_examples(self):
        """Get authentic Discord avatar decoration examples"""
        decorations = self.authentic_assets['avatar_decorations']
        return {
            'gift_decorations': [decorations['freshly_picked'], decorations['gift_trio']],
            'seasonal_collections': [decorations['halloween_collection']],
            'description': 'Avatar Decorations are frames and effects that customize your profile picture',
            'availability': 'Available through Discord Shop, special events, and Nitro gifting',
            'featured_image': decorations['gift_trio']['url']
        }

    def get_discord_branding_assets(self):
        """Get official Discord branding assets"""
        branding = self.authentic_assets['discord_branding']
        return {
            'mascot': branding['nelly_pose'],
            'logo': branding['wordmark_logo'],
            'usage_guidelines': 'These are official Discord brand assets - use according to Discord Brand Guidelines',
            'source': 'Discord Official Branding Kit'
        }

    def get_giveaway_display_assets(self):
        """Get curated assets for giveaway displays"""
        return {
            'nameplate_showcase': {
                'image': self.authentic_assets['nameplates']['official_banner']['url'],
                'title': 'Discord Nameplates',
                'description': 'Customize your username display with official Discord Nameplates'
            },
            'decoration_showcase': {
                'image': self.authentic_assets['avatar_decorations']['gift_trio']['url'],
                'title': 'Avatar Decorations',
                'description': 'Premium avatar frames and effects from Discord Shop'
            },
            'discord_branding': {
                'image': self.authentic_assets['discord_branding']['nelly_pose']['url'],
                'title': 'Official Discord Items',
                'description': 'Authentic Discord collectibles and premium features'
            }
        }

    def get_all_authentic_urls(self):
        """Get all authentic Discord asset URLs for verification"""
        urls = []
        for category in self.authentic_assets.values():
            for item in category.values():
                urls.append(item['url'])
        return urls

    def validate_authentic_source(self, url):
        """Validate if URL is from an authentic Discord source"""
        authentic_domains = [
            'cdn.prod.website-files.com',  # Discord's official website CDN
            'cdn.discordapp.com',          # Discord's official CDN
            'media.discordapp.net',        # Discord's media CDN
            'images.seeklogo.com',         # SeekLogo (for verified Discord assets)
        ]
        
        for domain in authentic_domains:
            if domain in url:
                return True
        return False

    async def get_enhanced_nameplate_artwork(self):
        """Get enhanced nameplate artwork for giveaway system"""
        nameplate_data = self.get_nameplate_examples()
        return {
            'header': nameplate_data['example_image'],
            'capsule': nameplate_data['example_image'], 
            'hero': nameplate_data['example_image'],
            'icon': self.authentic_assets['discord_branding']['wordmark_logo']['url'],
            'logo': self.authentic_assets['discord_branding']['wordmark_logo']['url']
        }

    async def get_enhanced_decoration_artwork(self):
        """Get enhanced decoration artwork for giveaway system"""
        decoration_data = self.get_decoration_examples()
        return {
            'header': decoration_data['featured_image'],
            'capsule': decoration_data['featured_image'],
            'hero': decoration_data['seasonal_collections'][0]['url'],
            'icon': self.authentic_assets['discord_branding']['nelly_pose']['url'],
            'logo': self.authentic_assets['discord_branding']['wordmark_logo']['url']
        }

    def get_collectible_metadata(self):
        """Get metadata about Discord collectibles"""
        return {
            'total_authentic_assets': sum(len(category) for category in self.authentic_assets.values()),
            'categories': list(self.authentic_assets.keys()),
            'last_updated': '2025-08-08',
            'source_verification': 'All assets sourced from official Discord websites and branding materials',
            'usage_rights': 'Used under Discord Brand Guidelines for promotional purposes'
        }