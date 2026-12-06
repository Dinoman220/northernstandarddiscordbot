import discord
from discord.ext import commands, tasks
from discord import app_commands
import asyncio
import json
import os
from os import mkdir
import time
from dotenv import load_dotenv
import random
import datetime
from typing import Callable, Awaitable, Literal


load_dotenv()

NOW_TIME = time.time()
TOKEN = os.getenv("DISCORD_TOKEN")

# Makes Directory/Folder titled NSB_DATA

DATA_DIR = "NSB_DATA"
FILE_PATH = os.path.join(DATA_DIR, "data.json")

os.makedirs(DATA_DIR, exist_ok=True)

global go_ahead
gambling_types = ["Coin Flip", "Blackjack"]

# Json Setup

# 1. Load/Retrieve data

def load_data():
    if not os.path.exists(FILE_PATH):
        return {}
    with open(FILE_PATH, "r", encoding="utf-8") as f:
        return json.load(f)

# 2. Store/Save data

def save_data(data):
    with open(FILE_PATH, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=4)

#Intents

intents = discord.Intents.default()
intents.presences = True
intents.members = True
intents.message_content = True

class SimpleButtonView(discord.ui.View):
    def __init__(
        self,
        label: str,
        callback_func: Callable[[discord.Interaction], Awaitable[None]],
        style: discord.ButtonStyle = discord.ButtonStyle.primary,
        emoji: str | None = None,
        timeout: float = 180.0
    ):
        super().__init__(timeout=timeout)
        self.callback_func = callback_func

        # Create and add the button dynamically
        button = discord.ui.Button(label=label, style=style, emoji=emoji)
        button.callback = self._on_click
        self.add_item(button)

    async def _on_click(self, interaction: discord.Interaction):
        await self.callback_func(interaction)

# Discord Bot

bot = commands.Bot(command_prefix="?", intents=discord.Intents.all())

# Loaded Message

@bot.event
async def on_ready():
        guild = discord.Object(id=1575204878043840652)
        bot.tree.copy_global_to(guild=guild)
        await bot.tree.sync(guild=guild)
        print("Commands synced!")
        print(f"Northern Standard Bot has logged in as {bot.user}")

# Warn Command

@bot.command()
async def warn(ctx, user: discord.User, *, reason: str):
    moderation_type = "Warn"

    await user.send(
        f"You have been warned for {reason}. "
        "This has been logged in the system."
    )

    data = load_data()

    user_id = str(user.id)

    if "warnings" not in data:
        data["warnings"] = {}

    if user_id not in data["warnings"]:
        data["warnings"][user_id] = []

    data["warnings"][user_id].append({
        "type": moderation_type,
        "reason": reason,
        "moderator": str(ctx.author.id),
        "time": time.time()
    })

    save_data(data)

from datetime import datetime

@bot.command()
async def time(ctx):
    now = datetime.now()
    if now.hour >= 13:
        hour = now.hour-12
    else:
        pass
    await ctx.send(f"It is currently {hour}:{now.minute}.")

# xp system

@bot.event
async def on_message(message):
    global xp_value

    if message.author.bot:
        return

    user_id = str(message.author.id)

    data = load_data()
    
    points = data.get(user_id, 0) + 1
    xp_value = points
    
    data[user_id] = points
    save_data(data)

    await bot.process_commands(message)


@tasks.loop(minutes=1)
async def award_game_points():
    points_data = load_data()
    awarded_users = set() # Prevents double-counting if user shares multiple servers with the bot

    for guild in bot.guilds:
        for member in guild.members:
            # Skip bots and already-counted users
            if member.bot or member.id in awarded_users:
                continue

            # Check if any of the user's activities is playing a game
            is_playing = any(
                activity.type == discord.ActivityType.playing 
                for activity in member.activities
            )

            if is_playing:
                user_id = str(member.id) # JSON keys must be strings
                points_data[user_id] = points_data.get(user_id, 0) + 2
                awarded_users.add(member.id)

    # Save updated points if anyone earned points
    if awarded_users:
        save_data(points_data)

@award_game_points.before_loop
async def before_award_loop():
    # Wait until the bot is fully connected before starting the timer
    await bot.wait_until_ready()


# Leaderboard

@bot.command()
async def xp(ctx):
    data = load_data()

    author_avatar = ctx.author.display_avatar

    user_id = str(ctx.author.id)
    xp_value = data.get(user_id, 0)

    embed = discord.Embed(
        colour=discord.Color.green(),
        title=f"{ctx.author.name}'s XP",
        description=f"{ctx.author.name} has {xp_value} XP."
    )

    await ctx.send(embed=embed)

@bot.command()
@commands.has_permissions(moderate_members=True)
async def mute(ctx, member: discord.Member, time: int, *, reason: str = "No reason provided"):

    try:
        await member.send(f"You have been muted in the Northern Standard discord server for {time} minutes, for: {reason}.")
    except discord.Forbidden:
        pass

    duration = datetime.timedelta(minutes=time)
    await member.timeout(duration, reason=reason)
    await ctx.send(f"User {member.mention} has been muted for {time} minutes.")

    await asyncio.sleep(time * 60)

    await ctx.send(f"User {member.mention} has been unmuted after {time} minutes.")
    try:
        await member.send(f"You have been unmuted in the Northern Standard discord server after {time} minutes.")
    except discord.Forbidden:
        pass

@bot.command()
async def coin(ctx):
    preprocessedside = random.randint(1,2)
    if preprocessedside == 1:
        await ctx.send(f"Coin has landed on heads!")
    else:
        await ctx.send(f"Coin has landed on tails!")

@bot.command()
@commands.has_permissions(manage_messages=True)
async def clearchannel(ctx):
    await ctx.send("Clearing messages...", delete_after=3)
    deleted = await ctx.channel.purge(limit=None)
    await ctx.send(f"Deleted {len(deleted)} messages.", delete_after=5)

@bot.command()
async def announcement(ctx, *, message):
    channel = bot.get_channel(1575207693285728299)
    if channel:
        await channel.send(f"{message}")

@bot.event
async def on_member_join(member):
    print(f"{member.name} joined {member.guild.name}!")
    
    # Optional: Send a welcome message to a specific channel
    channel = bot.get_channel(1575204878563942412)  # Replace with your channel ID
    if channel:
        await channel.send(discord.Embed(color=discord.Color.green, title=f"Welcome to {member.guild.name}, {member.name}."))

@bot.command()
@commands.has_permissions(administrator=True)
async def warnings(ctx, user: discord.User = None):
    # Default to the command author if no user is mentioned
    target = user or ctx.author
    user_id = str(target.id)

    data = load_data()
    user_warnings = data.get("warnings", {}).get(user_id, [])

    if not user_warnings:
        await ctx.send(f"{target.mention} has no warnings.")
        return

    embed = discord.Embed(
        title=f"Warnings for {target.name}",
        description=f"Total warnings: **{len(user_warnings)}**",
        color=discord.Color.orange()
    )

    for index, warning in enumerate(user_warnings, start=1):
        reason = warning.get("reason", "No reason provided")
        mod_id = warning.get("moderator", "Unknown")
        timestamp = int(warning.get("time", 0))

        # Uses Discord's built-in relative/short timestamp formatting
        time_str = f"<t:{timestamp}:f>" if timestamp else "Unknown time"

        embed.add_field(
            name=f"Warning #{index}",
            value=f"**Reason:** {reason}\n**Moderator:** <@{mod_id}>\n**Date:** {time_str}",
            inline=False
        )

    await ctx.send(embed=embed)

@bot.command()
@commands.has_permissions(administrator=True)  # Restricts command to moderators
async def clearwarns(ctx, user: discord.User, warning_number: int = None):
    data = load_data()
    user_id = str(user.id)
    user_warnings = data.get("warnings", {}).get(user_id, [])

    if not user_warnings:
        await ctx.send(f"{user.mention} has no warnings to clear.")
        return

    # Clear all warnings if no specific number is provided
    if warning_number is None:
        count = len(user_warnings)
        del data["warnings"][user_id]
        save_data(data)
        await ctx.send(f"Cleared all **{count}** warning(s) for {user.mention}.")
        return

    # Validate the warning number (1-indexed to match the !warnings embed)
    if warning_number < 1 or warning_number > len(user_warnings):
        await ctx.send(
            f"Invalid warning number. {user.mention} only has **{len(user_warnings)}** warning(s)."
        )
        return

    # Remove the specific warning and clean up the key if the list is now empty
    removed = user_warnings.pop(warning_number - 1)
    if not user_warnings:
        del data["warnings"][user_id]

    save_data(data)
    await ctx.send(
        f"Removed warning **#{warning_number}** (*{removed.get('reason')}*) for {user.mention}."
    )

@bot.command()
async def info(ctx):
    embed = discord.Embed(title="Apply for Moderator")

    async def on_accept(btn_interaction: discord.Interaction):
        await btn_interaction.response.send_message("https://forms.gle/XkGSyK7MTHbgiGFo6", ephemeral=True)

    view = SimpleButtonView(label="Click Here!", callback_func=on_accept)
    await ctx.send(embed=embed, view=view)

@bot.tree.command(name="promote", description="Promote a youtube channel, social media account, or just any link in general!")
@app_commands.describe(
    type="Choose the type of link",
    link="The actual link you want to send"
)
@app_commands.choices(type=[
    app_commands.Choice(name="Social Media", value="social_media"),
    app_commands.Choice(name="Plain Link", value="plain")
])
async def promote(
    interaction: discord.Interaction, 
    type: app_commands.Choice[str], 
    link: str
):
    # Access the underlying string using type.value
    if type.value == "plain":
        embed = discord.Embed(
            colour=discord.Color.green(), 
            title="Page Link:", 
            description=f"Please visit {link}"
        )
        await interaction.response.send_message(embed=embed)
        
    elif type.value == "social_media":
        embed = discord.Embed(
            colour=discord.Color.green(), 
            title="Social media link:", 
            description=f"Please promote the page/channel {link}"
        )
        await interaction.response.send_message(embed=embed)


# Store active poll message IDs (use a database or JSON file if you want polls to survive bot restarts)
active_polls = set()

@bot.tree.command(name="poll", description="Poll between 2 options.")
@app_commands.describe(
    op1="Option 1",
    op2="Option 2"
)
async def poll(interaction: discord.Interaction, op1: str, op2: str):
    embed = discord.Embed(
        colour=discord.Color.blue(),  # Added () here
        title="Pick an option",
        description=f"1️⃣ {op1}\n2️⃣ {op2}"
    )
    
    # 1. Send the poll
    await interaction.response.send_message(embed=embed)
    
    # 2. Fetch the message object we just sent
    message = await interaction.original_response()
    
    # 3. Save the message ID so the listener knows to watch it
    active_polls.add(message.id)
    
    # 4. Add the initial reaction options
    await message.add_reaction("1️⃣")
    await message.add_reaction("2️⃣")

@bot.event
async def on_raw_reaction_add(payload: discord.RawReactionActionEvent):
    # Ignore messages that aren't active polls, and ignore the bot's own reactions
    if payload.message_id not in active_polls or payload.user_id == bot.user.id:
        return

    emoji = str(payload.emoji)
    channel = bot.get_channel(payload.channel_id)

    if emoji == "1️⃣":
        await channel.send(f"<@{payload.user_id}> voted for **Option 1**!")
    elif emoji == "2️⃣":
        await channel.send(f"<@{payload.user_id}> voted for **Option 2**!")

class AcceptButton(discord.ui.View):
    @discord.ui.button(label="Accept", style=discord.ButtonStyle.primary)
    async def button_callback(self, interaction: discord.Interaction, button: discord.ui.Button):
        # Respond to the button click (ephemeral=True means only the clicker sees it)
        await interaction.response.send_message("Gambling Accepted", ephemeral=True, go_ahead=True)

gambling_types = ["coinflip", "dice"]  # Lowercase makes user typing easier

class ChallengeView(discord.ui.View):
    def __init__(self, opponent: discord.User):
        super().__init__(timeout=30.0)
        self.opponent = opponent
        self.accepted = None  # None = timed out, True = accepted, False = declined

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        # Only let the challenged friend click the buttons
        if interaction.user.id != self.opponent.id:
            await interaction.response.send_message("This challenge isn't for you!", ephemeral=True)
            return False
        return True

    @discord.ui.button(label="Accept", style=discord.ButtonStyle.green)
    async def accept_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        self.accepted = True
        await interaction.response.edit_message(content="Challenge accepted! Rolling...", view=None)
        self.stop()

    @discord.ui.button(label="Decline", style=discord.ButtonStyle.red)
    async def decline_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        self.accepted = False
        await interaction.response.edit_message(content="Challenge declined.", view=None)
        self.stop()

gambling_types = ["coinflip", "dice"]

class ChallengeView(discord.ui.View):
    def __init__(self, opponent: discord.User):
        super().__init__(timeout=30.0)
        self.opponent = opponent
        self.accepted = None

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        if interaction.user.id != self.opponent.id:
            await interaction.response.send_message("This challenge isn't for you!", ephemeral=True)
            return False
        return True

    @discord.ui.button(label="Accept", style=discord.ButtonStyle.green)
    async def accept_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        self.accepted = True
        await interaction.response.edit_message(content="Challenge accepted!", view=None)
        self.stop()

    @discord.ui.button(label="Decline", style=discord.ButtonStyle.red)
    async def decline_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        self.accepted = False
        await interaction.response.edit_message(content="Challenge declined.", view=None)
        self.stop()


@bot.command()
async def gamble(ctx, game_type: str, wager: int, opponent: discord.User):
    game_type = game_type.lower()

    # 1. Basic checks
    if game_type not in gambling_types:
        return await ctx.send(f"Invalid game! Choose from: `{', '.join(gambling_types)}`")
    if opponent.id == ctx.author.id or opponent.bot:
        return await ctx.send("You need to challenge another human friend!")
    if wager <= 0:
        return await ctx.send("Wager must be at least **1 XP**.")

    # 2. Check if both players have enough XP right now
    data = load_data()
    author_xp = data.get(str(ctx.author.id), 0)
    opponent_xp = data.get(str(opponent.id), 0)

    if author_xp < wager:
        return await ctx.send(f"You don't have enough XP! (Your XP: **{author_xp}**)")
    if opponent_xp < wager:
        return await ctx.send(f"{opponent.display_name} doesn't have enough XP! (Their XP: **{opponent_xp}**)")

    # 3. Send the invite and wait for the button click
    view = ChallengeView(opponent)
    embed = discord.Embed(
        colour=discord.Colour.brand_red(),
        title="🎲 Gambling Request",
        description=f"{ctx.author.mention} challenged {opponent.mention} to **{game_type}** for **{wager} XP**!"
    )
    await ctx.send(embed=embed, view=view)
    await view.wait()

    if view.accepted is None:
        return await ctx.send(f"⏳ {opponent.display_name} didn't respond in time.")
    if view.accepted is False:
        return await ctx.send(f"❌ {opponent.display_name} declined {ctx.author.display_name}'s request.")

    # 4. Reload data right before updating so chat XP earned during the wait isn't overwritten
    data = load_data()
    author_id = str(ctx.author.id)
    opponent_id = str(opponent.id)

    # Re-verify XP in case one of them spent/lost it while waiting
    if data.get(author_id, 0) < wager or data.get(opponent_id, 0) < wager:
        return await ctx.send("⚠️ One of you no longer has enough XP to cover the bet!")

    # 5. Play the game and determine winner/loser
    if game_type == "coinflip":
        await ctx.send(f"🪙 **{ctx.author.display_name}** is Heads, **{opponent.display_name}** is Tails...")
        side = random.choice(["Heads", "Tails"])
        winner = ctx.author if side == "Heads" else opponent
        loser = opponent if side == "Heads" else ctx.author
        result_text = f"It landed on **{side}**!"

    elif game_type == "dice":
        author_roll = random.randint(1, 100)
        opponent_roll = random.randint(1, 100)
        await ctx.send(f"🎲 **{ctx.author.display_name}** rolled **{author_roll}** | **{opponent.display_name}** rolled **{opponent_roll}**")

        if author_roll == opponent_roll:
            return await ctx.send("🤝 It's a tie! Both players keep their XP.")

        winner = ctx.author if author_roll > opponent_roll else opponent
        loser = opponent if author_roll > opponent_roll else ctx.author
        result_text = f"**{winner.display_name}** rolled higher!"

    # 6. Transfer the XP and save
    winner_id = str(winner.id)
    loser_id = str(loser.id)

    data[winner_id] = data.get(winner_id, 0) + wager
    data[loser_id] = data.get(loser_id, 0) - wager
    save_data(data)

    await ctx.send(
        f"{result_text} 🎉 **{winner.display_name}** wins **{wager} XP** from {loser.display_name}!\n"
        f"New totals — {winner.display_name}: **{data[winner_id]} XP** | {loser.display_name}: **{data[loser_id]} XP**"
    )

# Line that runs the bot with a specific token
# |
#\ /

bot.run(TOKEN)