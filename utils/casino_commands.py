
async def setup_casino_commands(bot, casino_system):
    """Register sophisticated casino commands"""
    
    @bot.tree.command(name="casino", description="🎰 Advanced casino with real cryptocurrency, multiple games, and house edge")
    @app_commands.describe(
        game="Choose a casino game",
        mode="Currency mode for betting"
    )
    @app_commands.choices(
        game=[
            app_commands.Choice(name="🎰 Slots", value="slots"),
            app_commands.Choice(name="🃏 Blackjack", value="blackjack"),
            app_commands.Choice(name="🎲 Dice", value="dice"),
            app_commands.Choice(name="🎯 Roulette", value="roulette"),
            app_commands.Choice(name="💰 Crash", value="crash")
        ],
        mode=[
            app_commands.Choice(name="💰 Fake Currency", value="fake"),
            app_commands.Choice(name="₿ Real Cryptocurrency", value="real")
        ]
    )
    async def casino_command(interaction: discord.Interaction, game: app_commands.Choice[str], mode: app_commands.Choice[str]):
        """Advanced casino with multiple games and real crypto"""
        await casino_system.start_game(interaction, game.value, mode.value)

    @bot.tree.command(name="casino-balance", description="💳 View your casino balance and transaction history")
    @app_commands.describe(currency="Currency to check balance for")
    @app_commands.choices(currency=[
        app_commands.Choice(name="💰 Fake Currency", value="fake"),
        app_commands.Choice(name="₿ Bitcoin", value="btc"),
        app_commands.Choice(name="Ξ Ethereum", value="eth")
    ])
    async def casino_balance(interaction: discord.Interaction, currency: app_commands.Choice[str]):
        """Check casino balance with transaction history"""
        await casino_system.show_balance(interaction, currency.value)

    @bot.tree.command(name="casino-deposit", description="💳 Deposit cryptocurrency to your casino account")
    @app_commands.describe(
        currency="Cryptocurrency to deposit",
        amount="Amount to deposit"
    )
    @app_commands.choices(currency=[
        app_commands.Choice(name="₿ Bitcoin", value="btc"),
        app_commands.Choice(name="Ξ Ethereum", value="eth")
    ])
    async def casino_deposit(interaction: discord.Interaction, currency: app_commands.Choice[str], amount: float):
        """Deposit real cryptocurrency to casino"""
        await casino_system.deposit(interaction, currency.value, amount)

    @bot.tree.command(name="casino-withdraw", description="💸 Withdraw cryptocurrency from your casino account")
    @app_commands.describe(
        currency="Cryptocurrency to withdraw",
        amount="Amount to withdraw",
        address="Wallet address to send to"
    )
    @app_commands.choices(currency=[
        app_commands.Choice(name="₿ Bitcoin", value="btc"),
        app_commands.Choice(name="Ξ Ethereum", value="eth")
    ])
    async def casino_withdraw(interaction: discord.Interaction, currency: app_commands.Choice[str], amount: float, address: str):
        """Withdraw real cryptocurrency from casino"""
        await casino_system.withdraw(interaction, currency.value, amount, address)

    logger.info("🎰 Sophisticated casino commands registered")
