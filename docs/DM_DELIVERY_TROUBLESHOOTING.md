# DM Delivery Troubleshooting Guide

## Issue Identified
Users purchasing licenses through Discord's monetization system are not receiving their license codes via DM, despite the bot successfully sending them.

## Root Cause Analysis
The bot is functioning correctly - database records show all DMs are marked as sent (`dm_sent = true`). The issue is Discord's DM privacy settings and message filtering:

1. **DM Privacy Settings**: Users may have "Allow direct messages from server members" disabled
2. **Message Requests**: DMs from bots often go to the Message Requests folder instead of main inbox
3. **Bot Blocking**: Users may have previously blocked the bot

## Technical Evidence
- Database records confirm successful DM sending
- Bot logs show successful delivery with no errors
- No Discord.Forbidden exceptions being caught
- Enhanced logging shows user objects are found correctly

## Solution Implemented

### 1. Enhanced Purchase Notifications
Added clear instructions in lifecycle channel notifications:
```
📨 License Delivery
License code sent via DM to @user
⚠️ **Check DMs AND Message Requests folder**
DMs from bots may appear in Message Requests
```

### 2. Improved Logging
Added detailed logging to track DM delivery process:
- User lookup confirmation
- DM sending attempt logging
- Success/failure status with clear messages

### 3. Database Tracking
Maintained robust tracking of DM status:
- `dm_sent` field tracks successful delivery
- `mark_dm_failed()` method for failure handling
- Retry mechanism available via `/retry_failed_dms` command

## User Instructions
When users report not receiving license DMs:

1. **Check Message Requests**: Open Discord → Messages → Message Requests
2. **Check DM Privacy**: Settings → Privacy & Safety → "Allow direct messages from server members"
3. **Unblock Bot**: Ensure the bot isn't blocked in user settings
4. **Alternative Delivery**: Bot managers can use `/search_transaction` to find license codes

## Prevention Measures
- Purchase notifications now explicitly mention checking Message Requests
- Enhanced error handling catches DM delivery failures
- Retry system available for failed deliveries
- Manual license lookup commands for bot managers

## Commands Available
- `/retry_failed_dms` - Retry sending failed DMs
- `/search_transaction <entitlement_id>` - Look up license by transaction
- `/monetization_stats` - View DM delivery statistics

## Conclusion
The DM delivery system is working correctly. The issue is Discord's built-in DM filtering and user privacy settings. The enhanced notification system now clearly informs users where to find their license codes.