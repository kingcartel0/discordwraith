const { spawn } = require('child_process');

console.log('🔄 Starting Microsoft authentication monitor...');
console.log('📋 Please complete the authentication in your browser using code: 6QM9YRX2');
console.log('🌐 URL: https://www.microsoft.com/link');
console.log('⏳ Waiting for authentication to complete...\n');

const authProcess = spawn('node', ['get_microsoft_token.js'], {
    stdio: ['inherit', 'pipe', 'pipe']
});

let output = '';

authProcess.stdout.on('data', (data) => {
    const text = data.toString();
    output += text;
    console.log(text);
    
    // Check if we got the token
    if (text.includes('=== API TOKEN FOR DISCORD BOT ===')) {
        console.log('\n🎉 SUCCESS! Token received above ☝️');
        console.log('📋 Copy the long token string and use it in Discord');
        console.log('💬 Use: /setup-minecraft-automation → API Integration');
    }
});

authProcess.stderr.on('data', (data) => {
    console.log('Status:', data.toString());
});

authProcess.on('close', (code) => {
    console.log(`\n🏁 Authentication process finished with code ${code}`);
    if (code === 0) {
        console.log('✅ Authentication successful!');
    } else {
        console.log('❌ Authentication failed or timed out');
        console.log('💡 Try the simpler "Realm Invite Link" method instead');
    }
});

// Timeout after 10 minutes
setTimeout(() => {
    console.log('\n⏰ Authentication timeout (10 minutes)');
    console.log('💡 Consider using the "Realm Invite Link" method for easier setup');
    authProcess.kill();
    process.exit(0);
}, 600000);