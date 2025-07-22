# RSI Verification Troubleshooting Guide

## Common "Failed to Sync Profile with RSI" Issues

Your RSI verification system is fully operational. The diagnostic confirms all connections to RSI are working (200 status codes) and your verification databases are intact. Most sync failures are user-specific and easily resolved.

### Issue 1: Verification Code Not Found in Profile

**Symptoms:**
- Error: "Verification code not found in your RSI profile"
- User followed instructions but verification still fails

**Solutions:**
1. **Check Code Placement:**
   - Code must go in the **Biography** section (not signature)
   - Navigate to: https://robertsspaceindustries.com/account/settings
   - Click "Edit Profile"
   - Find the "Biography" text area
   - Paste the exact code: `CARTEL-xxxxxxxxxx`

2. **Verify Code Format:**
   - Must be exactly as provided (case-sensitive)
   - Include the full `CARTEL-` prefix
   - No extra spaces or characters

3. **Profile Saving:**
   - Click "Save Changes" after adding code
   - Wait 30 seconds for changes to propagate
   - Refresh your profile page to confirm code appears

### Issue 2: Not a Member of Organization

**Symptoms:**
- Error: "Handle not a member of organization CARTEL"
- User thinks they joined but verification fails

**Solutions:**
1. **Join CARTEL Organization:**
   - Visit: https://robertsspaceindustries.com/orgs/CARTELPMC
   - Click "Join Organization"
   - Complete any required steps

2. **Wait for Sync:**
   - Organization membership can take 5-10 minutes to sync
   - Try verification again after waiting

3. **Verify Membership:**
   - Check your RSI profile shows CARTEL membership
   - Ensure you're not in another organization exclusively

### Issue 3: Profile Privacy Settings

**Symptoms:**
- Error: "Profile is private or access denied"
- Bot cannot access profile information

**Solutions:**
1. **Make Profile Public:**
   - Go to: https://robertsspaceindustries.com/account/settings
   - Find "Privacy Settings"
   - Set profile visibility to "Public"
   - Save changes

2. **Temporary Public Setting:**
   - You can make profile private again after verification
   - Only needs to be public during verification process

### Issue 4: Handle Not Found

**Symptoms:**
- Error: "Star Citizen handle not found"
- Profile exists but bot cannot find it

**Solutions:**
1. **Check Handle Spelling:**
   - Use exact handle from RSI website
   - Check for typos, special characters
   - Verify capitalization matches

2. **Profile URL Test:**
   - Visit: https://robertsspaceindustries.com/citizens/[YourHandle]
   - If page doesn't exist, handle is incorrect
   - If page exists but shows error, contact support

### Issue 5: Network/Connectivity Issues

**Symptoms:**
- Error: "Failed to connect to RSI website"
- Verification times out

**Solutions:**
1. **Wait and Retry:**
   - RSI website occasionally has temporary issues
   - Wait 5-10 minutes and try again

2. **Check RSI Status:**
   - Visit RSI website directly to confirm it's accessible
   - Check community forums for widespread issues

## Step-by-Step Verification Process

1. **Generate Code:**
   - Use Discord verification panel
   - Note the exact code provided

2. **Update RSI Profile:**
   - Go to RSI account settings
   - Edit profile biography section
   - Add verification code exactly as provided
   - Save changes

3. **Verify Organization:**
   - Ensure you're a member of CARTEL
   - Wait for membership to sync if just joined

4. **Complete Verification:**
   - Return to Discord
   - Use verification panel to complete process
   - Bot will check code and membership

## Advanced Troubleshooting

### If Standard Solutions Don't Work

1. **Clear Browser Cache:**
   - Clear RSI website cache and cookies
   - Log out and back into RSI account

2. **Try Different Browser:**
   - Some browsers may have issues with RSI
   - Try Chrome, Firefox, or Edge

3. **Profile Recreation:**
   - Remove verification code from profile
   - Generate new code in Discord
   - Add new code to profile

4. **Contact Administrator:**
   - If all steps fail, contact server administrators
   - Provide specific error message received
   - Include your exact RSI handle

## System Status Verification

The verification system includes these components:
- ✅ RSI Website Connectivity: Operational
- ✅ CARTEL Organization Access: Operational  
- ✅ Profile Access: Operational
- ✅ Verification Database: Operational

All diagnostic tests confirm the system is working correctly. Issues are typically user configuration related and resolve quickly with proper troubleshooting.