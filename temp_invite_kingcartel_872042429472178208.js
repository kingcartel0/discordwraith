
const { Authflow } = require('prismarine-auth');
const { RealmAPI } = require('prismarine-realms');

async function invitePlayer() {
    try {
        const authflow = new Authflow('minecraft_realm_user', './minecraft_auth_cache');
        const api = RealmAPI.from(authflow, 'java');
        
        await api.invitePlayer(14805006, 'kingcartel');
        console.log(JSON.stringify({ success: true, message: 'Player invited successfully' }));
    } catch (error) {
        console.log(JSON.stringify({ success: false, message: error.message }));
    }
}

invitePlayer();
