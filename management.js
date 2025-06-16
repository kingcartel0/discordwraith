// CARTEL Bot Management Panel JavaScript
class ManagementPanel {
    constructor() {
        this.botProcess = null;
        this.webProcess = null;
        this.isAuthenticated = false;
        this.userPermissions = [];
        this.refreshInterval = null;
        this.init();
    }

    init() {
        this.checkAuthentication();
        this.setupEventListeners();
        this.startAutoRefresh();
        this.initializeCharts();
    }

    // Authentication System
    async checkAuthentication() {
        try {
            const response = await fetch('/api/auth/check');
            const data = await response.json();
            
            if (data.authenticated && data.isBotManager) {
                this.isAuthenticated = true;
                this.userPermissions = data.permissions || [];
                this.showManagementPanel();
                this.loadDashboardData();
                this.loadCurrentConfig();
            } else {
                this.showLoginPrompt();
            }
        } catch (error) {
            console.error('Authentication check failed:', error);
            this.showLoginPrompt();
        }
    }

    showLoginPrompt() {
        document.body.innerHTML = `
            <div style="display: flex; justify-content: center; align-items: center; min-height: 100vh; background: linear-gradient(135deg, #1e3c72 0%, #2a5298 100%);">
                <div style="background: rgba(255, 255, 255, 0.1); padding: 40px; border-radius: 15px; text-align: center; backdrop-filter: blur(10px);">
                    <div style="color: #64b5f6; font-size: 3rem; margin-bottom: 20px;">
                        <i class="fas fa-robot"></i>
                    </div>
                    <h1 style="color: white; margin-bottom: 10px;">CARTEL Bot Management</h1>
                    <p style="color: rgba(255, 255, 255, 0.8); margin-bottom: 30px;">Bot Manager Access Required</p>
                    <button onclick="loginWithDiscord()" class="btn btn-primary" style="padding: 15px 30px; font-size: 1.1rem;">
                        <i class="fab fa-discord"></i> Login with Discord
                    </button>
                    <p style="color: rgba(255, 255, 255, 0.6); margin-top: 20px; font-size: 0.9rem;">
                        Only authorized bot managers can access this panel
                    </p>
                </div>
            </div>
        `;
    }

    showManagementPanel() {
        // Management panel is already in HTML, just ensure it's visible
        document.querySelector('.main-content').style.display = 'block';
        document.querySelector('.sidebar').style.display = 'block';
    }

    // Bot Control Functions
    async startBotProcess() {
        this.addConsoleMessage('Starting Discord bot...', 'info');
        try {
            const response = await fetch('/api/bot/start', { method: 'POST' });
            const data = await response.json();
            
            if (data.success) {
                this.addConsoleMessage(`Bot started successfully (PID: ${data.pid})`, 'success');
                this.updateBotStatus('running', data.pid);
            } else {
                this.addConsoleMessage(`Failed to start bot: ${data.error}`, 'error');
            }
        } catch (error) {
            this.addConsoleMessage(`Error starting bot: ${error.message}`, 'error');
        }
    }

    async stopBotProcess() {
        this.addConsoleMessage('Stopping Discord bot...', 'info');
        try {
            const response = await fetch('/api/bot/stop', { method: 'POST' });
            const data = await response.json();
            
            if (data.success) {
                this.addConsoleMessage('Bot stopped successfully', 'success');
                this.updateBotStatus('stopped', null);
            } else {
                this.addConsoleMessage(`Failed to stop bot: ${data.error}`, 'error');
            }
        } catch (error) {
            this.addConsoleMessage(`Error stopping bot: ${error.message}`, 'error');
        }
    }

    async restartBotProcess() {
        this.addConsoleMessage('Restarting Discord bot...', 'info');
        await this.stopBotProcess();
        setTimeout(() => {
            this.startBotProcess();
        }, 2000);
    }

    async killBotProcess() {
        this.addConsoleMessage('Force stopping bot process...', 'warning');
        try {
            const response = await fetch('/api/bot/kill', { method: 'POST' });
            const data = await response.json();
            
            if (data.success) {
                this.addConsoleMessage('Bot process terminated', 'success');
                this.updateBotStatus('stopped', null);
            } else {
                this.addConsoleMessage(`Failed to kill bot: ${data.error}`, 'error');
            }
        } catch (error) {
            this.addConsoleMessage(`Error killing bot: ${error.message}`, 'error');
        }
    }

    async syncBotCommands() {
        this.addConsoleMessage('Synchronizing Discord commands...', 'info');
        try {
            const response = await fetch('/api/bot/sync-commands', { method: 'POST' });
            const data = await response.json();
            
            if (data.success) {
                this.addConsoleMessage(`Commands synchronized: ${data.count} commands`, 'success');
            } else {
                this.addConsoleMessage(`Failed to sync commands: ${data.error}`, 'error');
            }
        } catch (error) {
            this.addConsoleMessage(`Error syncing commands: ${error.message}`, 'error');
        }
    }

    async executeCommand() {
        const command = document.getElementById('console-command').value;
        if (!command.trim()) return;

        this.addConsoleMessage(`> ${command}`, 'info');
        document.getElementById('console-command').value = '';

        try {
            const response = await fetch('/api/system/execute', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ command })
            });
            const data = await response.json();
            
            if (data.success) {
                this.addConsoleMessage(data.output || 'Command executed successfully', 'success');
            } else {
                this.addConsoleMessage(`Command failed: ${data.error}`, 'error');
            }
        } catch (error) {
            this.addConsoleMessage(`Error executing command: ${error.message}`, 'error');
        }
    }

    // Advanced bot management methods
    async updateBot() {
        this.addConsoleMessage('Updating bot code...', 'info');
        try {
            const response = await fetch('/api/bot/update', { method: 'POST' });
            const data = await response.json();
            
            if (data.success) {
                this.addConsoleMessage('Bot updated successfully. Consider restarting.', 'success');
            } else {
                this.addConsoleMessage(`Failed to update bot: ${data.error}`, 'error');
            }
        } catch (error) {
            this.addConsoleMessage(`Error updating bot: ${error.message}`, 'error');
        }
    }

    generateSessionSecret() {
        const chars = 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789';
        let secret = '';
        for (let i = 0; i < 64; i++) {
            secret += chars.charAt(Math.floor(Math.random() * chars.length));
        }
        document.getElementById('session-secret').value = secret;
        this.showNotification('Random session secret generated', 'success');
    }

    async testConnection() {
        this.showNotification('Testing Discord connection...', 'info');
        try {
            const response = await fetch('/api/bot/test-connection', { method: 'POST' });
            const data = await response.json();
            
            if (data.success) {
                this.showNotification('Discord connection test successful', 'success');
            } else {
                this.showNotification(`Connection test failed: ${data.error}`, 'error');
            }
        } catch (error) {
            this.showNotification(`Error testing connection: ${error.message}`, 'error');
        }
    }

    async loadCurrentConfig() {
        try {
            const response = await fetch('/api/config/current');
            const data = await response.json();
            
            if (data.success) {
                const config = data.config;
                document.getElementById('discord-token').value = config.discordToken || '';
                document.getElementById('discord-client-id').value = config.discordClientId || '';
                document.getElementById('discord-client-secret').value = config.discordClientSecret || '';
                document.getElementById('session-secret').value = config.sessionSecret || '';
                this.showNotification('Current configuration loaded', 'success');
            } else {
                this.showNotification(`Failed to load configuration: ${data.error}`, 'error');
            }
        } catch (error) {
            this.showNotification(`Error loading configuration: ${error.message}`, 'error');
        }
    }

    // Navigation methods
    showSection(sectionName) {
        // Hide all sections
        document.querySelectorAll('.content-section').forEach(section => {
            section.classList.remove('active');
        });
        
        // Show target section
        const targetSection = document.getElementById(sectionName);
        if (targetSection) {
            targetSection.classList.add('active');
        }
        
        // Update navigation
        document.querySelectorAll('.nav-link').forEach(link => {
            link.classList.remove('active');
        });
        
        const activeLink = document.querySelector(`[onclick="showSection('${sectionName}')"]`);
        if (activeLink) {
            activeLink.classList.add('active');
        }
        
        // Update page title
        const titles = {
            dashboard: 'Dashboard',
            control: 'Bot Control',
            setup: 'Bot Setup',
            secrets: 'API Keys',
            database: 'Database',
            monitoring: 'Monitoring',
            logs: 'Logs',
            services: 'Services'
        };
        
        document.getElementById('page-title').textContent = titles[sectionName] || 'Management Panel';
        
        // Close mobile nav if open
        this.closeMobileNav();
    }

    toggleMobileNav() {
        const sidebar = document.getElementById('sidebar');
        const backdrop = document.querySelector('.mobile-backdrop');
        
        sidebar.classList.toggle('show');
        backdrop.classList.toggle('show');
    }

    closeMobileNav() {
        const sidebar = document.getElementById('sidebar');
        const backdrop = document.querySelector('.mobile-backdrop');
        
        sidebar.classList.remove('show');
        backdrop.classList.remove('show');
    }

    // Configuration Management
    async saveBotConfig(event) {
        event.preventDefault();
        const formData = new FormData(event.target);
        const config = Object.fromEntries(formData);

        try {
            const response = await fetch('/api/config/bot', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(config)
            });
            const data = await response.json();

            if (data.success) {
                this.showNotification('Bot configuration saved successfully', 'success');
            } else {
                this.showNotification(`Failed to save configuration: ${data.error}`, 'error');
            }
        } catch (error) {
            this.showNotification(`Error saving configuration: ${error.message}`, 'error');
        }
    }

    async saveSecrets() {
        const secrets = {
            openaiKey: document.getElementById('openai-key')?.value || '',
            twitchClientId: document.getElementById('twitch-client-id')?.value || '',
            twitchClientSecret: document.getElementById('twitch-client-secret')?.value || '',
            starcitizenKey: document.getElementById('starcitizen-key')?.value || '',
            coingeckoKey: document.getElementById('coingecko-key')?.value || ''
        };

        try {
            const response = await fetch('/api/config/secrets', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(secrets)
            });
            const data = await response.json();

            if (data.success) {
                this.showNotification('API keys saved successfully', 'success');
            } else {
                this.showNotification(`Failed to save API keys: ${data.error}`, 'error');
            }
        } catch (error) {
            this.showNotification(`Error saving API keys: ${error.message}`, 'error');
        }
    }

    async saveDbConfig(event) {
        event.preventDefault();
        const formData = new FormData(event.target);
        const dbConfig = Object.fromEntries(formData);

        try {
            const response = await fetch('/api/config/database', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(dbConfig)
            });
            const data = await response.json();

            if (data.success) {
                this.showNotification('Database configuration saved successfully', 'success');
            } else {
                this.showNotification(`Failed to save database config: ${data.error}`, 'error');
            }
        } catch (error) {
            this.showNotification(`Error saving database config: ${error.message}`, 'error');
        }
    }

    async saveGuildConfig(event) {
        event.preventDefault();
        const formData = new FormData(event.target);
        const guildConfig = Object.fromEntries(formData);

        try {
            const response = await fetch('/api/config/guild', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(guildConfig)
            });
            const data = await response.json();

            if (data.success) {
                this.showNotification('Guild configuration saved successfully', 'success');
            } else {
                this.showNotification(`Failed to save guild config: ${data.error}`, 'error');
            }
        } catch (error) {
            this.showNotification(`Error saving guild config: ${error.message}`, 'error');
        }
    }

    async loadCurrentGuildConfig() {
        try {
            const response = await fetch('/api/config/guild');
            const data = await response.json();
            
            if (data.success && data.config) {
                this.populateGuildConfigForm(data.config);
                this.showNotification('Current guild configuration loaded successfully', 'success');
            } else {
                this.showNotification('No saved guild configuration found', 'info');
            }
        } catch (error) {
            console.error('Failed to load current guild config:', error);
            this.showNotification('Failed to load current guild configuration', 'error');
        }
    }

    populateGuildConfigForm(config) {
        if (config.organization) {
            document.getElementById('sc-organization').value = config.organization;
        }
        if (config.verifiedRole) {
            document.getElementById('verified-role').value = config.verifiedRole;
        }
    }

    // Status and Monitoring
    async loadDashboardData() {
        try {
            const response = await fetch('/api/status/dashboard');
            const data = await response.json();

            if (data.success) {
                this.updateDashboardStats(data.stats);
                this.updateServiceStatus(data.services);
            }
        } catch (error) {
            console.error('Failed to load dashboard data:', error);
        }
    }

    updateDashboardStats(stats) {
        if (!stats) return;
        
        // Update bot stats
        if (stats.bot) {
            document.getElementById('bot-status').textContent = stats.bot.status || 'Unknown';
            document.getElementById('guild-count').textContent = stats.bot.guilds || '0';
            document.getElementById('uptime').textContent = stats.bot.uptime || '0m';
            
            // Update additional bot stats if elements exist
            const userCountEl = document.getElementById('user-count');
            if (userCountEl) userCountEl.textContent = stats.bot.users || '0';
            
            const commandCountEl = document.getElementById('command-count');
            if (commandCountEl) commandCountEl.textContent = stats.bot.commands || '99';
            
            const verifiedUsersEl = document.getElementById('verified-users');
            if (verifiedUsersEl) verifiedUsersEl.textContent = stats.bot.verified_users || '0';
        }
        
        // Update system stats with real process information
        if (stats.system) {
            const cpuEl = document.getElementById('cpu-usage');
            if (cpuEl) cpuEl.textContent = stats.system.cpu || '0%';
            
            const memoryEl = document.getElementById('memory-usage');
            if (memoryEl) memoryEl.textContent = stats.system.memory || '0MB';
            
            const pidEl = document.getElementById('process-id');
            if (pidEl) pidEl.textContent = stats.system.pid || 'N/A';
            
            const processStatusEl = document.getElementById('process-status');
            if (processStatusEl) {
                processStatusEl.textContent = stats.system.status || 'Unknown';
                processStatusEl.className = `status ${stats.system.status === 'running' ? 'running' : 'stopped'}`;
            }
        }
        
        // Update database stats
        if (stats.database) {
            document.getElementById('db-status').textContent = stats.database.status || 'Unknown';
            
            const dbTablesEl = document.getElementById('db-tables');
            if (dbTablesEl) dbTablesEl.textContent = stats.database.tables || '0';
            
            const dbConnectionsEl = document.getElementById('db-connections');
            if (dbConnectionsEl) dbConnectionsEl.textContent = stats.database.connections || '0';
        }
        
        // Update monitoring stats
        if (stats.monitoring) {
            const monitoringStatusEl = document.getElementById('monitoring-status');
            if (monitoringStatusEl) monitoringStatusEl.textContent = stats.monitoring.status || 'Inactive';
            
            const checksEl = document.getElementById('monitoring-checks');
            if (checksEl) checksEl.textContent = stats.monitoring.checks || '0';
            
            const uptimeEl = document.getElementById('monitoring-uptime');
            if (uptimeEl) uptimeEl.textContent = stats.monitoring.uptime || '0%';
            
            const lastCheckEl = document.getElementById('last-check');
            if (lastCheckEl && stats.monitoring.last_check) {
                const lastCheck = new Date(stats.monitoring.last_check);
                lastCheckEl.textContent = lastCheck.toLocaleTimeString();
            }
        }
    }

    updateServiceStatus(services) {
        Object.keys(services).forEach(service => {
            const element = document.getElementById(`${service}-service-status`);
            if (element) {
                element.textContent = services[service].status;
                element.className = `service-status ${services[service].status === 'Online' ? 'online' : 'offline'}`;
            }
        });
    }

    // UI Helper Functions
    addConsoleMessage(message, type = 'info') {
        const console = document.getElementById('bot-console');
        const timestamp = new Date().toLocaleTimeString();
        const line = document.createElement('div');
        line.className = `console-line ${type}`;
        line.textContent = `[${timestamp}] ${message}`;
        
        console.appendChild(line);
        console.scrollTop = console.scrollHeight;

        // Keep only last 100 messages
        while (console.children.length > 100) {
            console.removeChild(console.firstChild);
        }
    }

    updateBotStatus(status, pid) {
        const statusElement = document.getElementById('control-bot-status');
        const pidElement = document.getElementById('control-bot-pid');
        
        if (statusElement) {
            statusElement.textContent = status.charAt(0).toUpperCase() + status.slice(1);
        }
        if (pidElement) {
            pidElement.textContent = pid || 'N/A';
        }

        // Update service badge
        const badge = document.getElementById('bot-badge');
        if (badge) {
            badge.textContent = status.charAt(0).toUpperCase() + status.slice(1);
            badge.className = `service-badge ${status === 'running' ? 'running' : 'stopped'}`;
        }
    }

    showNotification(message, type = 'info') {
        // Create notification element
        const notification = document.createElement('div');
        notification.style.cssText = `
            position: fixed;
            top: 20px;
            right: 20px;
            padding: 15px 20px;
            border-radius: 8px;
            color: white;
            font-weight: 500;
            z-index: 1000;
            background: ${type === 'success' ? '#4caf50' : type === 'error' ? '#f44336' : '#2196f3'};
            box-shadow: 0 4px 12px rgba(0,0,0,0.3);
            transition: all 0.3s ease;
        `;
        notification.textContent = message;
        
        document.body.appendChild(notification);
        
        // Remove after 3 seconds
        setTimeout(() => {
            notification.style.opacity = '0';
            setTimeout(() => {
                if (notification.parentNode) {
                    notification.parentNode.removeChild(notification);
                }
            }, 300);
        }, 3000);
    }

    formatUptime(seconds) {
        const days = Math.floor(seconds / 86400);
        const hours = Math.floor((seconds % 86400) / 3600);
        const minutes = Math.floor((seconds % 3600) / 60);
        
        if (days > 0) return `${days}d ${hours}h ${minutes}m`;
        if (hours > 0) return `${hours}h ${minutes}m`;
        return `${minutes}m`;
    }

    // Configuration Loading Functions
    async loadCurrentConfig() {
        try {
            const response = await fetch('/api/config/current');
            const data = await response.json();
            
            if (data.success && data.config) {
                this.populateAllForms(data.config);
                this.showNotification('Configuration loaded successfully', 'success');
            } else {
                this.showNotification('No saved configuration found', 'info');
            }
        } catch (error) {
            console.error('Failed to load current config:', error);
            this.showNotification('Failed to load configuration', 'error');
        }
    }

    populateAllForms(config) {
        // Bot Configuration
        if (config.DISCORD_BOT_TOKEN) {
            const tokenField = document.getElementById('discord-token');
            if (tokenField) tokenField.value = config.DISCORD_BOT_TOKEN;
        }
        if (config.DISCORD_CLIENT_ID) {
            const clientIdField = document.getElementById('discord-client-id');
            if (clientIdField) clientIdField.value = config.DISCORD_CLIENT_ID;
        }
        if (config.DISCORD_CLIENT_SECRET) {
            const clientSecretField = document.getElementById('discord-client-secret');
            if (clientSecretField) clientSecretField.value = config.DISCORD_CLIENT_SECRET;
        }
        if (config.SESSION_SECRET) {
            const sessionSecretField = document.getElementById('session-secret');
            if (sessionSecretField) sessionSecretField.value = config.SESSION_SECRET;
        }
        if (config.SC_ORGANIZATION) {
            const orgField = document.getElementById('sc-organization');
            if (orgField) orgField.value = config.SC_ORGANIZATION;
        }
        if (config.VERIFIED_ROLE_NAME) {
            const roleField = document.getElementById('verified-role');
            if (roleField) roleField.value = config.VERIFIED_ROLE_NAME;
        }

        // API Keys
        if (config.OPENAI_API_KEY) {
            const openaiField = document.getElementById('openai-key');
            if (openaiField) openaiField.value = config.OPENAI_API_KEY;
        }
        if (config.TWITCH_CLIENT_ID) {
            const twitchIdField = document.getElementById('twitch-client-id');
            if (twitchIdField) twitchIdField.value = config.TWITCH_CLIENT_ID;
        }
        if (config.TWITCH_CLIENT_SECRET) {
            const twitchSecretField = document.getElementById('twitch-client-secret');
            if (twitchSecretField) twitchSecretField.value = config.TWITCH_CLIENT_SECRET;
        }
        if (config.STARCITIZEN_API_KEY) {
            const scApiField = document.getElementById('starcitizen-api-key');
            if (scApiField) scApiField.value = config.STARCITIZEN_API_KEY;
        }
        if (config.COINGECKO_API_KEY) {
            const coinGeckoField = document.getElementById('coingecko-api-key');
            if (coinGeckoField) coinGeckoField.value = config.COINGECKO_API_KEY;
        }

        // Database Configuration
        if (config.DATABASE_URL) {
            const dbUrlField = document.getElementById('database-url');
            if (dbUrlField) dbUrlField.value = config.DATABASE_URL;
        }
    }

    populateBotConfigForm(config) {
        if (config.discord_token) {
            document.getElementById('discord-token').value = config.discord_token;
        }
        if (config.discord_client_id) {
            document.getElementById('discord-client-id').value = config.discord_client_id;
        }
        if (config.discord_client_secret) {
            document.getElementById('discord-client-secret').value = config.discord_client_secret;
        }
        if (config.session_secret) {
            document.getElementById('session-secret').value = config.session_secret;
        }
    }

    async loadCurrentSecrets() {
        try {
            const response = await fetch('/api/setup/current-secrets');
            const data = await response.json();
            
            if (data.success && data.secrets) {
                this.populateSecretsForm(data.secrets);
                this.showNotification('Current API keys loaded successfully', 'success');
            } else {
                this.showNotification('No saved API keys found', 'info');
            }
        } catch (error) {
            console.error('Failed to load current secrets:', error);
            this.showNotification('Failed to load current API keys', 'error');
        }
    }

    populateSecretsForm(secrets) {
        if (secrets.openai_api_key) {
            document.getElementById('openai-key').value = secrets.openai_api_key;
        }
        if (secrets.twitch_client_id) {
            document.getElementById('twitch-client-id').value = secrets.twitch_client_id;
        }
        if (secrets.twitch_client_secret) {
            document.getElementById('twitch-client-secret').value = secrets.twitch_client_secret;
        }
        if (secrets.starcitizen_api_key) {
            document.getElementById('starcitizen-key').value = secrets.starcitizen_api_key;
        }
        if (secrets.coingecko_api_key) {
            document.getElementById('coingecko-key').value = secrets.coingecko_api_key;
        }
    }

    // Navigation
    setupEventListeners() {
        // Handle navigation
        document.querySelectorAll('.nav-link').forEach(link => {
            link.addEventListener('click', (e) => {
                e.preventDefault();
                const section = link.getAttribute('onclick').match(/'([^']+)'/)[1];
                this.showSection(section);
            });
        });

        // Handle console command input
        const commandInput = document.getElementById('console-command');
        if (commandInput) {
            commandInput.addEventListener('keypress', (e) => {
                if (e.key === 'Enter') {
                    this.executeCommand();
                }
            });
        }
    }

    showSection(sectionName) {
        // Hide all sections
        document.querySelectorAll('.content-section').forEach(section => {
            section.classList.remove('active');
        });
        
        // Show selected section
        const targetSection = document.getElementById(sectionName);
        if (targetSection) {
            targetSection.classList.add('active');
        }

        // Update navigation
        document.querySelectorAll('.nav-link').forEach(link => {
            link.classList.remove('active');
        });
        
        const activeLink = document.querySelector(`[onclick*="${sectionName}"]`);
        if (activeLink) {
            activeLink.classList.add('active');
        }

        // Update page title
        const titles = {
            dashboard: 'Dashboard',
            control: 'Bot Control',
            setup: 'Bot Setup',
            secrets: 'API Keys',
            database: 'Database',
            monitoring: 'Monitoring',
            logs: 'Logs',
            services: 'Services'
        };
        
        document.getElementById('page-title').textContent = titles[sectionName] || 'Management';
    }

    // Auto-refresh functionality
    startAutoRefresh() {
        this.refreshInterval = setInterval(() => {
            if (this.isAuthenticated) {
                this.loadDashboardData();
                this.refreshLogs();
            }
        }, 5000); // Refresh every 5 seconds
    }

    async refreshLogs() {
        try {
            const response = await fetch('/api/logs/recent');
            const data = await response.json();
            
            if (data.success && data.logs) {
                const logContent = document.getElementById('log-content');
                if (logContent) {
                    logContent.innerHTML = data.logs.map(log => 
                        `<div class="log-entry ${log.level}">[${log.timestamp}] ${log.message}</div>`
                    ).join('');
                }
            }
        } catch (error) {
            console.error('Failed to refresh logs:', error);
        }
    }

    // Chart initialization
    initializeCharts() {
        // Initialize charts when sections become visible
        const observer = new IntersectionObserver((entries) => {
            entries.forEach(entry => {
                if (entry.isIntersecting) {
                    const chartId = entry.target.id;
                    if (chartId && !entry.target.chart) {
                        this.createChart(chartId);
                    }
                }
            });
        });

        // Observe all canvas elements
        document.querySelectorAll('canvas').forEach(canvas => {
            observer.observe(canvas);
        });
    }

    createChart(chartId) {
        const ctx = document.getElementById(chartId);
        if (!ctx) return;

        const config = this.getChartConfig(chartId);
        ctx.chart = new Chart(ctx, config);
    }

    getChartConfig(chartId) {
        const commonOptions = {
            responsive: true,
            plugins: {
                legend: {
                    labels: { color: '#ffffff' }
                }
            },
            scales: {
                y: {
                    grid: { color: 'rgba(255,255,255,0.1)' },
                    ticks: { color: '#ffffff' }
                },
                x: {
                    grid: { color: 'rgba(255,255,255,0.1)' },
                    ticks: { color: '#ffffff' }
                }
            }
        };

        switch (chartId) {
            case 'healthChart':
                return {
                    type: 'line',
                    data: {
                        labels: ['1m', '2m', '3m', '4m', '5m'],
                        datasets: [{
                            label: 'System Health',
                            data: [95, 97, 94, 98, 96],
                            borderColor: '#4caf50',
                            backgroundColor: 'rgba(76, 175, 80, 0.1)',
                            tension: 0.4
                        }]
                    },
                    options: commonOptions
                };
            case 'performanceChart':
                return {
                    type: 'line',
                    data: {
                        labels: ['1m', '2m', '3m', '4m', '5m'],
                        datasets: [{
                            label: 'Response Time (ms)',
                            data: [120, 115, 130, 110, 125],
                            borderColor: '#2196f3',
                            backgroundColor: 'rgba(33, 150, 243, 0.1)',
                            tension: 0.4
                        }]
                    },
                    options: commonOptions
                };
            case 'memoryChart':
                return {
                    type: 'line',
                    data: {
                        labels: ['1m', '2m', '3m', '4m', '5m'],
                        datasets: [{
                            label: 'Memory Usage (%)',
                            data: [65, 68, 70, 67, 69],
                            borderColor: '#ff9800',
                            backgroundColor: 'rgba(255, 152, 0, 0.1)',
                            tension: 0.4
                        }]
                    },
                    options: commonOptions
                };
            default:
                return {
                    type: 'line',
                    data: { labels: [], datasets: [] },
                    options: commonOptions
                };
        }
    }

    // API Keys (Secrets) Management
    async saveSecrets() {
        try {
            const secrets = {
                openaiKey: document.getElementById('openai-key')?.value || '',
                twitchClientId: document.getElementById('twitch-client-id')?.value || '',
                twitchClientSecret: document.getElementById('twitch-client-secret')?.value || '',
                starcitizenKey: document.getElementById('starcitizen-key')?.value || '',
                coingeckoKey: document.getElementById('coingecko-key')?.value || ''
            };

            const response = await fetch('/api/config/secrets', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(secrets)
            });
            const data = await response.json();
            
            if (data.success) {
                this.showNotification('API keys saved successfully', 'success');
            } else {
                this.showNotification(`Failed to save secrets: ${data.error}`, 'error');
            }
        } catch (error) {
            this.showNotification(`Error saving secrets: ${error.message}`, 'error');
        }
    }

    async testAPIs() {
        this.showNotification('Testing API connections...', 'info');
        try {
            const response = await fetch('/api/test/apis', { method: 'POST' });
            const data = await response.json();
            
            if (data.success) {
                const results = data.results || {};
                let message = 'API Test Results:\n';
                Object.entries(results).forEach(([api, status]) => {
                    message += `${api}: ${status}\n`;
                });
                this.showNotification('API tests completed', 'success');
                this.addConsoleMessage(message, 'info');
            } else {
                this.showNotification(`API tests failed: ${data.error}`, 'error');
            }
        } catch (error) {
            this.showNotification(`Error testing APIs: ${error.message}`, 'error');
        }
    }

    async loadCurrentSecrets() {
        try {
            const response = await fetch('/api/config/secrets');
            const data = await response.json();
            
            if (data.success && data.secrets) {
                const secrets = data.secrets;
                const fields = {
                    'openai-key': secrets.openaiKey,
                    'twitch-client-id': secrets.twitchClientId,
                    'twitch-client-secret': secrets.twitchClientSecret,
                    'starcitizen-key': secrets.starcitizenKey,
                    'coingecko-key': secrets.coingeckoKey
                };
                
                Object.entries(fields).forEach(([id, value]) => {
                    const field = document.getElementById(id);
                    if (field) field.value = value || '';
                });
                
                this.showNotification('Current secrets loaded', 'success');
            } else {
                this.showNotification('No secrets found', 'info');
            }
        } catch (error) {
            this.showNotification(`Error loading secrets: ${error.message}`, 'error');
        }
    }

    // Database Management
    async testDbConnection() {
        this.showNotification('Testing database connection...', 'info');
        try {
            const response = await fetch('/api/database/test', { method: 'POST' });
            const data = await response.json();
            
            if (data.success) {
                this.showNotification('Database connection successful', 'success');
                this.addConsoleMessage('Database connection test passed', 'success');
            } else {
                this.showNotification(`Database connection failed: ${data.error}`, 'error');
            }
        } catch (error) {
            this.showNotification(`Error testing database: ${error.message}`, 'error');
        }
    }

    async initializeDatabase() {
        this.showNotification('Initializing database...', 'info');
        try {
            const response = await fetch('/api/database/initialize', { method: 'POST' });
            const data = await response.json();
            
            if (data.success) {
                this.showNotification('Database initialized successfully', 'success');
                this.addConsoleMessage('Database tables created and configured', 'success');
            } else {
                this.showNotification(`Database initialization failed: ${data.error}`, 'error');
            }
        } catch (error) {
            this.showNotification(`Error initializing database: ${error.message}`, 'error');
        }
    }

    // Log Management
    async clearLogs() {
        try {
            const response = await fetch('/api/logs/clear', { method: 'POST' });
            const data = await response.json();
            
            if (data.success) {
                this.showNotification('Logs cleared successfully', 'success');
                const logContainer = document.querySelector('.log-entries');
                if (logContainer) logContainer.innerHTML = '';
                this.refreshLogs();
            } else {
                this.showNotification(`Failed to clear logs: ${data.error}`, 'error');
            }
        } catch (error) {
            this.showNotification(`Error clearing logs: ${error.message}`, 'error');
        }
    }
}

// Mobile Navigation Functions
function toggleMobileNav() {
    const sidebar = document.getElementById('sidebar');
    const backdrop = document.querySelector('.mobile-backdrop');
    
    sidebar.classList.toggle('open');
    backdrop.classList.toggle('show');
}

function closeMobileNav() {
    const sidebar = document.getElementById('sidebar');
    const backdrop = document.querySelector('.mobile-backdrop');
    
    sidebar.classList.remove('open');
    backdrop.classList.remove('show');
}

// Global functions
function loginWithDiscord() {
    window.location.href = '/auth/discord';
}

function showSection(section) {
    if (window.managementPanel) {
        window.managementPanel.showSection(section);
    }
    
    // Close mobile nav when section is selected
    if (window.innerWidth <= 900) {
        closeMobileNav();
    }
}

function generateSessionSecret() {
    const secret = Array.from(crypto.getRandomValues(new Uint8Array(32)))
        .map(b => b.toString(16).padStart(2, '0')).join('');
    document.getElementById('session-secret').value = secret;
}

function switchDbTab(tab) {
    document.querySelectorAll('.tab-btn').forEach(btn => btn.classList.remove('active'));
    document.querySelectorAll('.db-tab-content').forEach(content => content.classList.remove('active'));
    
    document.querySelector(`[onclick*="${tab}"]`).classList.add('active');
    document.getElementById(`${tab}-tab`).classList.add('active');
}

// Bot control functions
function startBotProcess() { window.managementPanel?.startBotProcess(); }
function stopBotProcess() { window.managementPanel?.stopBotProcess(); }
function restartBotProcess() { window.managementPanel?.restartBotProcess(); }
function killBotProcess() { window.managementPanel?.killBotProcess(); }
function syncBotCommands() { window.managementPanel?.syncBotCommands(); }
function executeCommand() { window.managementPanel?.executeCommand(); }

// Configuration functions
function saveBotConfig(event) { window.managementPanel?.saveBotConfig(event); }
function saveSecrets() { window.managementPanel?.saveSecrets(); }
function saveDbConfig(event) { window.managementPanel?.saveDbConfig(event); }
function saveGuildConfig(event) { window.managementPanel?.saveGuildConfig(event); }
function loadCurrentGuildConfig() { window.managementPanel?.loadCurrentGuildConfig(); }

// Utility functions
function refreshData() { window.managementPanel?.loadDashboardData(); }
function refreshLogs() { window.managementPanel?.refreshLogs(); }

// Dashboard quick action functions
function startBot() { window.managementPanel?.startBotProcess(); }
function stopBot() { window.managementPanel?.stopBotProcess(); }
function restartBot() { window.managementPanel?.restartBotProcess(); }
function syncCommands() { window.managementPanel?.syncBotCommands(); }

// Bot control advanced functions
function updateBot() { window.managementPanel?.updateBot(); }
function generateSessionSecret() { window.managementPanel?.generateSessionSecret(); }
function testConnection() { window.managementPanel?.testConnection(); }
function loadCurrentConfig() { window.managementPanel?.loadCurrentConfig(); }

// Navigation functions
function showSection(sectionName) { window.managementPanel?.showSection(sectionName); }
function toggleMobileNav() { window.managementPanel?.toggleMobileNav(); }
function closeMobileNav() { window.managementPanel?.closeMobileNav(); }

// Additional management panel functions
function saveSecrets() { window.managementPanel?.saveSecrets(); }
function testAPIs() { window.managementPanel?.testAPIs(); }
function loadCurrentSecrets() { window.managementPanel?.loadCurrentSecrets(); }
function testDbConnection() { window.managementPanel?.testDbConnection(); }
function initializeDatabase() { window.managementPanel?.initializeDatabase(); }
function clearLogs() { window.managementPanel?.clearLogs(); }
function switchDbTab(tab) { window.managementPanel?.switchDbTab(tab); }

// Initialize management panel when page loads
document.addEventListener('DOMContentLoaded', () => {
    window.managementPanel = new ManagementPanel();
});