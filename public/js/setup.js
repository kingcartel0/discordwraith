// Setup page JavaScript functionality
let setupState = {
    dependencies: false,
    environment: false,
    bot: false,
    database: false
};

// Initialize page
document.addEventListener('DOMContentLoaded', function() {
    checkSystemStatus();
    loadExistingConfig();
    startStatusUpdates();
});

// System Status Checking
async function checkSystemStatus() {
    updateStatusIndicator('system-status', 'checking');
    
    try {
        const response = await fetch('/api/setup/status');
        const status = await response.json();
        
        updateStatusCards(status);
        updateStatusIndicators(status);
        updateBotInfo(status.bot);
        
    } catch (error) {
        console.error('Error checking system status:', error);
        showAlert('error', 'Failed to check system status');
    }
}

function updateStatusCards(status) {
    document.getElementById('deps-status').textContent = status.dependencies ? 'Installed' : 'Missing';
    document.getElementById('bot-status').textContent = status.bot.running ? 'Running' : 'Stopped';
    document.getElementById('db-status').textContent = status.database.connected ? 'Connected' : 'Disconnected';
}

function updateStatusIndicators(status) {
    updateStatusIndicator('system-status', status.overall);
    updateStatusIndicator('deps-indicator', status.dependencies ? 'success' : 'error');
    updateStatusIndicator('env-indicator', status.environment ? 'success' : 'warning');
    updateStatusIndicator('bot-indicator', status.bot.running ? 'success' : 'error');
    updateStatusIndicator('db-indicator', status.database.connected ? 'success' : 'error');
    updateStatusIndicator('config-indicator', status.configuration ? 'success' : 'warning');
}

function updateStatusIndicator(elementId, status) {
    const indicator = document.getElementById(elementId);
    if (!indicator) return;
    
    indicator.className = 'status-indicator';
    
    switch (status) {
        case 'success':
        case true:
            indicator.classList.add('status-success');
            break;
        case 'warning':
            indicator.classList.add('status-warning');
            break;
        case 'error':
        case false:
            indicator.classList.add('status-error');
            break;
        default:
            indicator.classList.add('status-unknown');
    }
}

// Dependencies Installation
async function installPython() {
    await runInstallCommand('python', 'Installing Python dependencies...');
}

async function installNode() {
    await runInstallCommand('node', 'Installing Node.js dependencies...');
}

async function installSystem() {
    await runInstallCommand('system', 'Installing system dependencies...');
}

async function runInstallCommand(type, message) {
    const progressBar = document.getElementById('install-progress');
    const statusDiv = document.getElementById('install-status');
    const logsDiv = document.getElementById('install-logs');
    
    statusDiv.textContent = message;
    logsDiv.classList.remove('hidden');
    logsDiv.textContent = '';
    
    try {
        const response = await fetch('/api/setup/install', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ type })
        });
        
        if (!response.ok) throw new Error('Installation failed');
        
        const reader = response.body.getReader();
        const decoder = new TextDecoder();
        
        while (true) {
            const { done, value } = await reader.read();
            if (done) break;
            
            const chunk = decoder.decode(value);
            const lines = chunk.split('\n');
            
            for (const line of lines) {
                if (line.trim()) {
                    try {
                        const data = JSON.parse(line);
                        if (data.progress) {
                            progressBar.style.width = data.progress + '%';
                        }
                        if (data.log) {
                            logsDiv.textContent += data.log + '\n';
                            logsDiv.scrollTop = logsDiv.scrollHeight;
                        }
                        if (data.status) {
                            statusDiv.textContent = data.status;
                        }
                    } catch (e) {
                        logsDiv.textContent += line + '\n';
                    }
                }
            }
        }
        
        showAlert('success', `${type} dependencies installed successfully`);
        checkSystemStatus();
        
    } catch (error) {
        showAlert('error', `Failed to install ${type} dependencies: ${error.message}`);
        statusDiv.textContent = `Installation failed: ${error.message}`;
    }
}

// Environment Configuration
async function saveEnvironment() {
    const config = {
        botToken: document.getElementById('bot-token').value,
        clientId: document.getElementById('client-id').value,
        clientSecret: document.getElementById('client-secret').value,
        databaseUrl: document.getElementById('database-url').value,
        openaiKey: document.getElementById('openai-key').value,
        sessionSecret: document.getElementById('session-secret').value
    };
    
    if (!config.botToken || !config.clientId || !config.clientSecret) {
        showAlert('error', 'Please fill in required Discord credentials');
        return;
    }
    
    try {
        const response = await fetch('/api/setup/environment', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(config)
        });
        
        if (!response.ok) throw new Error('Failed to save configuration');
        
        const result = await response.json();
        showAlert('success', 'Environment configuration saved successfully');
        checkSystemStatus();
        
    } catch (error) {
        showAlert('error', 'Failed to save environment configuration: ' + error.message);
    }
}

async function testCredentials() {
    const config = {
        botToken: document.getElementById('bot-token').value,
        clientId: document.getElementById('client-id').value,
        clientSecret: document.getElementById('client-secret').value
    };
    
    if (!config.botToken || !config.clientId || !config.clientSecret) {
        showAlert('error', 'Please fill in Discord credentials first');
        return;
    }
    
    try {
        const response = await fetch('/api/setup/test-credentials', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(config)
        });
        
        const result = await response.json();
        
        if (result.valid) {
            showAlert('success', 'Discord credentials are valid');
        } else {
            showAlert('error', 'Invalid Discord credentials: ' + result.error);
        }
        
    } catch (error) {
        showAlert('error', 'Failed to test credentials: ' + error.message);
    }
}

function generateSecret() {
    const chars = 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789!@#$%^&*';
    let secret = '';
    for (let i = 0; i < 32; i++) {
        secret += chars.charAt(Math.floor(Math.random() * chars.length));
    }
    document.getElementById('session-secret').value = secret;
}

// Bot Management
async function startBot() {
    await manageBotOperation('start', 'Starting bot...');
}

async function restartBot() {
    await manageBotOperation('restart', 'Restarting bot...');
}

async function stopBot() {
    await manageBotOperation('stop', 'Stopping bot...');
}

async function manageBotOperation(operation, message) {
    const logsDiv = document.getElementById('bot-logs');
    logsDiv.textContent += `${new Date().toLocaleTimeString()}: ${message}\n`;
    
    try {
        const response = await fetch('/api/setup/bot-control', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ operation })
        });
        
        if (!response.ok) throw new Error(`Failed to ${operation} bot`);
        
        const result = await response.json();
        
        if (result.success) {
            showAlert('success', `Bot ${operation} completed successfully`);
            logsDiv.textContent += `${new Date().toLocaleTimeString()}: ${result.message}\n`;
        } else {
            showAlert('error', `Failed to ${operation} bot: ${result.error}`);
        }
        
        setTimeout(checkSystemStatus, 2000);
        
    } catch (error) {
        showAlert('error', `Error during bot ${operation}: ${error.message}`);
        logsDiv.textContent += `${new Date().toLocaleTimeString()}: Error: ${error.message}\n`;
    }
}

// Database Management
async function initializeDatabases() {
    await manageDatabaseOperation('initialize', 'Initializing databases...');
}

async function runMigrations() {
    await manageDatabaseOperation('migrate', 'Running database migrations...');
}

async function backupDatabase() {
    await manageDatabaseOperation('backup', 'Creating database backup...');
}

async function resetDatabase() {
    if (!confirm('Are you sure you want to reset the database? This will delete all data!')) {
        return;
    }
    await manageDatabaseOperation('reset', 'Resetting database...');
}

async function checkDatabaseHealth() {
    await manageDatabaseOperation('health', 'Checking database health...');
}

async function optimizeDatabase() {
    await manageDatabaseOperation('optimize', 'Optimizing database...');
}

async function manageDatabaseOperation(operation, message) {
    const infoDiv = document.getElementById('db-info');
    infoDiv.textContent = message;
    infoDiv.className = 'alert alert-info';
    
    try {
        const response = await fetch('/api/setup/database', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ operation })
        });
        
        if (!response.ok) throw new Error(`Database operation failed`);
        
        const result = await response.json();
        
        if (result.success) {
            infoDiv.textContent = result.message;
            infoDiv.className = 'alert alert-success';
            showAlert('success', `Database ${operation} completed successfully`);
        } else {
            infoDiv.textContent = result.error;
            infoDiv.className = 'alert alert-error';
            showAlert('error', `Database ${operation} failed: ${result.error}`);
        }
        
        checkSystemStatus();
        
    } catch (error) {
        infoDiv.textContent = `Error: ${error.message}`;
        infoDiv.className = 'alert alert-error';
        showAlert('error', `Database operation error: ${error.message}`);
    }
}

// Advanced Configuration
async function saveAdvancedConfig() {
    const config = {
        logLevel: document.getElementById('log-level').value,
        maxGuilds: parseInt(document.getElementById('max-guilds').value),
        botManagers: document.getElementById('bot-managers').value.split(',').map(id => id.trim()).filter(id => id)
    };
    
    try {
        const response = await fetch('/api/setup/advanced-config', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(config)
        });
        
        if (!response.ok) throw new Error('Failed to save advanced configuration');
        
        showAlert('success', 'Advanced configuration saved successfully');
        
    } catch (error) {
        showAlert('error', 'Failed to save advanced configuration: ' + error.message);
    }
}

async function exportConfig() {
    try {
        const response = await fetch('/api/setup/export-config');
        const blob = await response.blob();
        
        const url = window.URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = `bot-config-${new Date().toISOString().split('T')[0]}.json`;
        a.click();
        window.URL.revokeObjectURL(url);
        
        showAlert('success', 'Configuration exported successfully');
        
    } catch (error) {
        showAlert('error', 'Failed to export configuration: ' + error.message);
    }
}

async function importConfig() {
    const input = document.createElement('input');
    input.type = 'file';
    input.accept = '.json';
    
    input.onchange = async (e) => {
        const file = e.target.files[0];
        if (!file) return;
        
        try {
            const text = await file.text();
            const config = JSON.parse(text);
            
            const response = await fetch('/api/setup/import-config', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(config)
            });
            
            if (!response.ok) throw new Error('Failed to import configuration');
            
            showAlert('success', 'Configuration imported successfully');
            loadExistingConfig();
            
        } catch (error) {
            showAlert('error', 'Failed to import configuration: ' + error.message);
        }
    };
    
    input.click();
}

// Quick Actions
async function viewLogs() {
    try {
        const response = await fetch('/api/setup/logs');
        const logs = await response.text();
        
        const newWindow = window.open('', '_blank');
        newWindow.document.write(`
            <html>
                <head><title>Bot Logs</title></head>
                <body style="background: #2c2f33; color: #ffffff; font-family: monospace; padding: 20px;">
                    <h1>Bot Logs</h1>
                    <pre>${logs}</pre>
                </body>
            </html>
        `);
        
    } catch (error) {
        showAlert('error', 'Failed to load logs: ' + error.message);
    }
}

async function clearLogs() {
    if (!confirm('Are you sure you want to clear all logs?')) return;
    
    try {
        const response = await fetch('/api/setup/clear-logs', { method: 'POST' });
        if (!response.ok) throw new Error('Failed to clear logs');
        
        showAlert('success', 'Logs cleared successfully');
        document.getElementById('bot-logs').textContent = '';
        
    } catch (error) {
        showAlert('error', 'Failed to clear logs: ' + error.message);
    }
}

async function downloadLogs() {
    try {
        const response = await fetch('/api/setup/logs');
        const logs = await response.text();
        
        const blob = new Blob([logs], { type: 'text/plain' });
        const url = window.URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = `bot-logs-${new Date().toISOString().split('T')[0]}.txt`;
        a.click();
        window.URL.revokeObjectURL(url);
        
    } catch (error) {
        showAlert('error', 'Failed to download logs: ' + error.message);
    }
}

async function syncCommands() {
    try {
        const response = await fetch('/api/setup/sync-commands', { method: 'POST' });
        const result = await response.json();
        
        if (result.success) {
            showAlert('success', `Commands synced successfully. ${result.count} commands registered.`);
        } else {
            showAlert('error', 'Failed to sync commands: ' + result.error);
        }
        
    } catch (error) {
        showAlert('error', 'Failed to sync commands: ' + error.message);
    }
}

async function generateInvite() {
    try {
        const response = await fetch('/api/setup/generate-invite');
        const result = await response.json();
        
        if (result.success) {
            const newWindow = window.open(result.url, '_blank');
            showAlert('success', 'Bot invite link generated and opened');
        } else {
            showAlert('error', 'Failed to generate invite: ' + result.error);
        }
        
    } catch (error) {
        showAlert('error', 'Failed to generate invite: ' + error.message);
    }
}

async function checkPermissions() {
    try {
        const response = await fetch('/api/setup/check-permissions');
        const result = await response.json();
        
        const message = `Bot Permissions:\n` +
            `Admin: ${result.admin ? 'Yes' : 'No'}\n` +
            `Send Messages: ${result.sendMessages ? 'Yes' : 'No'}\n` +
            `Manage Roles: ${result.manageRoles ? 'Yes' : 'No'}\n` +
            `Use Slash Commands: ${result.useSlashCommands ? 'Yes' : 'No'}`;
        
        alert(message);
        
    } catch (error) {
        showAlert('error', 'Failed to check permissions: ' + error.message);
    }
}

// Utility Functions
function showAlert(type, message) {
    const alertDiv = document.createElement('div');
    alertDiv.className = `alert alert-${type}`;
    alertDiv.textContent = message;
    
    const container = document.querySelector('.setup-container');
    container.insertBefore(alertDiv, container.firstChild);
    
    setTimeout(() => {
        alertDiv.remove();
    }, 5000);
}

function updateBotInfo(botInfo) {
    document.getElementById('bot-uptime').textContent = botInfo.uptime || 'Not running';
    document.getElementById('bot-guilds').textContent = botInfo.guilds || '0';
    document.getElementById('bot-commands').textContent = botInfo.commands || '0';
    
    if (botInfo.resources) {
        document.getElementById('memory-usage').textContent = botInfo.resources.memory || '0%';
        document.getElementById('cpu-usage').textContent = botInfo.resources.cpu || '0%';
        document.getElementById('disk-usage').textContent = botInfo.resources.disk || '0%';
    }
}

async function loadExistingConfig() {
    try {
        const response = await fetch('/api/setup/current-config');
        const config = await response.json();
        
        if (config.clientId) {
            document.getElementById('client-id').value = config.clientId;
        }
        if (config.databaseUrl) {
            document.getElementById('database-url').value = config.databaseUrl;
        }
        if (config.logLevel) {
            document.getElementById('log-level').value = config.logLevel;
        }
        if (config.maxGuilds) {
            document.getElementById('max-guilds').value = config.maxGuilds;
        }
        if (config.botManagers) {
            document.getElementById('bot-managers').value = config.botManagers.join(', ');
        }
        
    } catch (error) {
        console.log('No existing configuration found');
    }
}

function startStatusUpdates() {
    // Update bot logs every 5 seconds
    setInterval(async () => {
        try {
            const response = await fetch('/api/setup/recent-logs');
            const logs = await response.text();
            
            const logsDiv = document.getElementById('bot-logs');
            if (logs && logs !== logsDiv.textContent) {
                logsDiv.textContent = logs;
                logsDiv.scrollTop = logsDiv.scrollHeight;
            }
        } catch (error) {
            // Ignore errors for periodic updates
        }
    }, 5000);
    
    // Update system status every 30 seconds
    setInterval(checkSystemStatus, 30000);
}