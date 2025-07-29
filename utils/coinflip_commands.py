
async def setup_coinflip_commands(bot, coinflip_system):
    """Register sophisticated coinflip commands"""
    
    @bot.tree.command(name="coinflip", description="🪙 Advanced coinflip with player challenges, real crypto, and balance vs balance")
    @app_commands.describe(
        mode="Currency mode for the coinflip",
        opponent="Challenge another player",
        amount="Amount to bet (0 for balance vs balance)",
        choice="Your choice (heads/tails)"
    )
    @app_commands.choices(
        mode=[
            app_commands.Choice(name="💰 Fake Currency", value="fake"),
            app_commands.Choice(name="₿ Real Cryptocurrency", value="real")
        ],
        choice=[
            app_commands.Choice(name="🔵 Heads", value="heads"),
            app_commands.Choice(name="🔴 Tails", value="tails")
        ]
    )
    async def coinflip_command(interaction: discord.Interaction, mode: app_commands.Choice[str], opponent: discord.User = None, amount: float = 0, choice: app_commands.Choice[str] = None):
        """Advanced coinflip system with challenges"""
        await coinflip_system.start_coinflip(interaction, mode.value, opponent, amount, choice.value if choice else None)

    @bot.tree.command(name="coinflip-challenge", description="⚔️ Challenge another player to a coinflip duel")
    @app_commands.describe(
        opponent="Player to challenge",
        amount="Amount to bet",
        currency="Currency for the bet"
    )
    @app_commands.choices(currency=[
        app_commands.Choice(name="💰 Fake Currency", value="fake"),
        app_commands.Choice(name="₿ Bitcoin", value="btc"),
        app_commands.Choice(name="Ξ Ethereum", value="eth")
    ])
    async def coinflip_challenge(interaction: discord.Interaction, opponent: discord.User, amount: float, currency: app_commands.Choice[str]):
        """Challenge system for coinflip duels"""
        await coinflip_system.create_challenge(interaction, opponent, amount, currency.value)

    @bot.tree.command(name="coinflip-stats", description="📊 View your coinflip statistics and win/loss record")
    async def coinflip_stats(interaction: discord.Interaction, user: discord.User = None):
        """View coinflip statistics"""
        target_user = user or interaction.user
        await coinflip_system.show_stats(interaction, target_user)

    logger.info("🪙 Sophisticated coinflip commands registered")
