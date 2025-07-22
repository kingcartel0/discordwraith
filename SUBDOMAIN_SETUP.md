# Setting Up verify.joincartel.org Subdomain

## Step 1: Configure Custom Domain in Replit

1. **Access Replit Deployments:**
   - Go to your Replit project
   - Click on the "Deploy" tab
   - Select "Deployments" from the sidebar

2. **Add Custom Domain:**
   - Click "Add Custom Domain"
   - Enter: `verify.joincartel.org`
   - Replit will provide DNS configuration details

## Step 2: DNS Configuration

You'll need to add these DNS records to your domain provider (where you manage joincartel.org):

```
Type: CNAME
Name: verify
Value: [Replit will provide this - usually something like xyz.replit.app]
TTL: 300 (or Auto)
```

## Step 3: SSL Certificate

- Replit automatically handles SSL certificates for custom domains
- The certificate will be provisioned once DNS propagation is complete
- This usually takes 5-15 minutes

## Current Setup Status

✅ **Subdomain routing configured in server.js:**
- The website automatically serves the verification page when accessed via verify.* subdomain
- Direct access also available at: `/verify`

✅ **Verification page features:**
- Premium bank-grade design
- Elite banking institutions: C. Hoare & Co, Coutts, Rothschild, UBS FOSG
- $1M minimum wealth requirement
- All buttons disabled with "coming soon" overlay
- Professional contact: wealth@joincartel.org

## Testing the Setup

Once DNS is configured, you can test:

1. **Local testing:** `https://your-replit-url.replit.dev/verify`
2. **Subdomain testing:** `https://verify.joincartel.org` (after DNS setup)

## Files Created

- `public/verify.html` - Main verification page
- `public/styles/verify.css` - Premium styling
- `public/scripts/verify.js` - Interactive features
- `server.js` - Updated with subdomain routing

## Security Features Implemented

- Bank-grade visual design
- Swiss privacy standards messaging
- Military-grade encryption notices
- Professional wealth verification workflow
- Disabled functionality with elegant UX

## Next Steps After Domain Setup

1. Monitor DNS propagation (use tools like whatsmydns.net)
2. Verify SSL certificate provisioning
3. Test the subdomain access
4. Update any references to use the custom domain

The verification portal is ready to go live once the DNS configuration is complete.