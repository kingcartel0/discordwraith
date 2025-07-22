# Microsoft API Token Guide for Minecraft Realms

## Current Situation
✅ Fixed: Setup command error resolved (MinecraftRealmSystem initialization)
✅ Bot operational: 141 servers with 99 slash commands synced
⚠️ Token needed: Microsoft API authentication for automated realm invitations

## Two Setup Options

### Option 1: Simple Realm Invite Link (RECOMMENDED)
**Pros:** 
- No complex authentication required
- Works immediately
- Full control over approvals
- Reliable and stable

**Setup Steps:**
1. Open Minecraft Java Edition
2. Go to Play → Realms → Select your realm
3. Click Configure → Players tab
4. Copy the Realm Invite Link code (11 characters)
5. Use `/setup-minecraft-automation` in Discord
6. Choose "Realm Invite Link" method
7. Enter realm name and code

### Option 2: API Integration (ADVANCED)
**Pros:**
- Automated invitations
- No manual approval needed
- Advanced features

**Cons:**
- Requires Microsoft authentication
- Complex setup process
- May encounter authentication issues

## Current Token Status
The Microsoft authentication requires interactive browser verification:

```
Code: 5RK3JPJT
URL: https://www.microsoft.com/link
```

## Recommendation
For immediate setup and reliability, use **Option 1: Realm Invite Link**

The "CARTEL" realm code doesn't match the actual Minecraft realm invitation code format. You'll need to get the proper 11-character code from your Minecraft realm settings.

## Discord Commands Ready
- `/setup-minecraft-automation` - Configure realm integration
- `/minecraft-realm panel` - User access interface  
- `/minecraft-realm admin` - Administrator controls
- `/minecraft-realm configure` - Realm settings
- `/minecraft-realm status` - System status

## Next Steps
1. Get your actual Minecraft realm invitation code
2. Use the setup command with "Realm Invite Link" method
3. Test the system with user requests and approvals