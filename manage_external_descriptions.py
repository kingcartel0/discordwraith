
#!/usr/bin/env python3
"""
Management script for external site descriptions
"""

import asyncio
import sys
from external_site_description_manager import ExternalSiteDescriptionManager
from external_sites_config import ExternalSitesConfig

async def main():
    if len(sys.argv) < 2:
        print("Usage:")
        print("  python3 manage_external_descriptions.py setup    - Show setup instructions")
        print("  python3 manage_external_descriptions.py test     - Test current configuration")
        print("  python3 manage_external_descriptions.py sync     - Sync once manually")
        print("  python3 manage_external_descriptions.py monitor  - Start continuous monitoring")
        return
        
    command = sys.argv[1].lower()
    
    if command == "setup":
        ExternalSitesConfig.print_setup_instructions()
        
    elif command == "test":
        print("🔧 Testing configuration...")
        configured = ExternalSitesConfig.check_configuration()
        
        for token_var, is_configured in configured.items():
            status = "✅ Configured" if is_configured else "❌ Missing"
            site_name = token_var.replace("_TOKEN", "").replace("_", " ").title()
            print(f"  {status} {site_name}")
            
        configured_count = sum(1 for is_configured in configured.values() if is_configured)
        print(f"\n📊 {configured_count}/{len(configured)} sites configured")
        
    elif command == "sync":
        print("🔄 Manual sync...")
        manager = ExternalSiteDescriptionManager()
        await manager.initialize()
        
        try:
            await manager.sync_with_discord_rotator()
        finally:
            await manager.close()
            
    elif command == "monitor":
        print("🚀 Starting continuous monitoring...")
        from integrated_description_manager import IntegratedDescriptionManager
        manager = IntegratedDescriptionManager()
        await manager.start_monitoring()
        
    else:
        print(f"❌ Unknown command: {command}")

if __name__ == "__main__":
    asyncio.run(main())
