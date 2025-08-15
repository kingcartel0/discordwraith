# DataDog Monitoring Setup

Your Discord bot platform now includes comprehensive DataDog monitoring alongside Sentry error tracking.

## What DataDog Provides

DataDog gives you:
- **Infrastructure monitoring**: CPU, memory, network usage
- **Application performance monitoring (APM)**: Function execution times, database queries
- **Custom metrics**: Crypto price updates, server rotations, Discord events
- **Real-time dashboards**: Visual monitoring of all bot activities
- **Alerting**: Get notified when something goes wrong

## Current Implementation

DataDog monitoring is now integrated into all 10 workflows:

### Main Discord Bot
- Guild count tracking
- Database operation timing
- Command execution metrics

### Price Refresh Workflow  
- Crypto price update tracking
- Server name change events
- API call performance

### Server Name Rotator
- Name rotation events
- Crypto price fetching
- Template usage statistics

### City Monitor System
- City rotation tracking
- World map generation metrics

### Server Description Rotator
- Description change events
- Language rotation tracking

### Server Background Rotator
- Background rotation events
- Image loading metrics

### All Other Workflows
- Basic performance monitoring
- Error rate tracking
- Startup/shutdown events

## Metrics Being Tracked

### Discord Events
- `discord.command.started` - Command executions
- `discord.command.success` - Successful commands
- `discord.command.error` - Command failures
- `discord.guilds.count` - Number of Discord servers

### Server Operations
- `server.rotation` - Server name/description/background changes
- `server.name.updated` - Server name updates from price changes

### Cryptocurrency
- `crypto.price` - Current crypto prices
- `crypto.price.updated` - Price update events

### API Performance
- `api.call.started` - API requests initiated
- `api.call.success` - Successful API calls  
- `api.call.error` - Failed API calls
- `api.call.duration` - API response times

### Database
- `database.operation.count` - Database queries
- `database.operation.duration` - Query execution times

## Required Secrets

To activate DataDog monitoring, you need to provide these API keys:

- `DATADOG_API_KEY` - Your DataDog API key (required)
- `DATADOG_APP_KEY` - Your DataDog application key (optional but recommended)

## Getting DataDog API Keys

1. Sign up at https://www.datadoghq.com/
2. Go to Organization Settings > API Keys
3. Create a new API key
4. Optionally create an Application Key for extended features

## Benefits Over Sentry Alone

While Sentry tracks errors, DataDog provides:
- Complete infrastructure visibility
- Performance optimization insights
- Business metrics (price updates, user engagement)
- Proactive monitoring before errors occur
- Historical trending and capacity planning

Your bot platform now has enterprise-grade monitoring capabilities!