# Discord Bot Monetization Setup Guide

This guide explains how to set up Discord's native bot monetization system for the CARTEL Bot, allowing users to purchase licenses directly through Discord.

## Overview

The Discord monetization system enables users to purchase bot licenses through Discord's built-in payment system. When a purchase is completed:

1. Discord triggers an `on_entitlement_create` event
2. The bot automatically generates a unique CARTEL license code
3. The license code is stored in the database as unactivated
4. The purchaser receives a DM with their license code and activation instructions
5. Users can then activate the license on their server using the existing activation system

## Required Setup Steps

### 1. Discord Developer Portal Configuration

1. **Navigate to Discord Developer Portal**
   - Go to https://discord.com/developers/applications
   - Select your bot application

2. **Enable Monetization**
   - Go to the "Monetization" tab
   - Enable monetization for your application
   - Complete the required verification steps

3. **Create SKU (Stock Keeping Unit)**
   - Click "Create SKU"
   - Set the following properties:
     - **Name**: "CARTEL Bot License"
     - **Type**: "One-time Purchase"
     - **Price**: Set your desired price (e.g., $9.99)
     - **Description**: "Unlock all CARTEL Bot features for your Discord server"

4. **Configure SKU Details**
   - Add detailed description of bot features
   - Include activation instructions
   - Set appropriate age restrictions if needed

5. **Note the SKU ID**
   - Copy the SKU ID from the Discord Developer Portal
   - This will be needed for the bot configuration

### 2. Bot Configuration

Update the monetization system with your SKU ID:

```python
# In utils/monetization.py, update the MonetizationSystem class:
def __init__(self):
    self.license_sku_id = "YOUR_SKU_ID_HERE"  # Replace with actual SKU ID
```

### 3. Database Setup

The monetization system automatically creates the required database tables:
- `purchases` - Tracks all Discord purchases and DM delivery status
- License integration with existing `licenses` table

### 4. Bot Permissions

Ensure your bot has the following permissions:
- `Send Messages` (for DMs)
- `Use Application Commands`
- All existing bot permissions

## How It Works

### Purchase Flow

1. **User Initiates Purchase**
   - User clicks "Buy" on the SKU in Discord
   - Discord processes payment through their secure system

2. **Entitlement Creation**
   - Discord sends `on_entitlement_create` event to your bot
   - Bot receives entitlement with user ID and SKU information

3. **License Generation**
   - Bot generates unique CARTEL-XXXXXXXXXXXXXXX license code
   - License is stored in database as unactivated
   - Purchase record is created with entitlement tracking

4. **User Notification**
   - Bot attempts to DM the user with their license code
   - DM includes activation instructions and important notes
   - If DM fails, purchase is marked for manual follow-up

5. **License Activation**
   - User goes to their Discord server
   - Uses any bot command to trigger license prompt
   - Enters license code in activation modal
   - License becomes active for that specific server

### Admin Commands

Bot managers have access to special monetization commands:

- `/monetization_stats` - View purchase statistics and failed DMs
- `/retry_failed_dms` - Resend license codes to users whose DMs failed
- `/generate_license` - Manually generate licenses (existing functionality)
- `/list_licenses` - View all licenses (existing functionality)
- `/revoke_license` - Revoke specific licenses (existing functionality)

## Error Handling

### Failed DM Delivery

If a user has DMs disabled:
- Purchase is marked as "DM failed" in database
- Bot managers can view failed DMs with `/monetization_stats`
- Use `/retry_failed_dms` to attempt resending
- Manual contact may be required for persistent failures

### Purchase Verification

- All purchases are logged with entitlement IDs
- Database maintains purchase audit trail
- Integration with existing license validation system

## Testing

### Discord Test Environment

1. Use Discord's test mode for SKU testing
2. Create test purchases without real payment processing
3. Verify entitlement events are received correctly
4. Test license generation and DM delivery

### Local Testing

The bot includes comprehensive logging for:
- Entitlement event reception
- License code generation
- DM delivery attempts
- Database operations

## Security Considerations

### Data Protection

- License codes are cryptographically secure (15 random digits)
- Purchase records include entitlement verification
- All database operations use parameterized queries

### Fraud Prevention

- One license per Discord purchase (tracked by entitlement ID)
- Licenses tied to specific Discord user who purchased
- Activation requires server administrator permissions

## Support and Troubleshooting

### Common Issues

1. **DM Delivery Failures**
   - User has DMs disabled
   - User blocked the bot
   - User left all mutual servers
   - Solution: Use `/retry_failed_dms` or manual contact

2. **Duplicate Purchases**
   - Each entitlement creates unique license
   - No automatic refund system (handled by Discord)

3. **License Activation Issues**
   - User must be server administrator or owner
   - Each license works for one server only
   - Provide clear activation instructions

### Monitoring Commands

- `/monetization_stats` - Overall system health
- `/list_licenses` - View all licenses and their status
- Bot logs include comprehensive monetization tracking

## Revenue and Analytics

### Discord Analytics

- Discord provides built-in analytics for SKU performance
- Track conversion rates and revenue through Discord Developer Portal

### Bot Analytics

- Database contains complete purchase and activation history
- Custom analytics can be built using purchase data
- Integration with existing bot usage metrics

## Next Steps

1. Complete Discord Developer Portal setup
2. Update SKU ID in bot configuration
3. Test purchase flow in Discord test environment
4. Deploy to production with monetization enabled
5. Monitor purchases and DM delivery success rates

This system provides a seamless, secure way for users to purchase and activate bot licenses directly through Discord's trusted payment platform.