import discord
from discord.ext import commands, tasks
import asyncio
import json
import os
from os import mkdir
import time
from dotenv import load_dotenv
import random
import datetime

load_dotenv()

NOW_TIME = time.time()
TOKEN = os.getenv("DISCORD_TOKEN")

# Makes Directory/Folder titled NSB_DATA

DATA_DIR = "NSB_DATA"
FILE_PATH = os.path.join(DATA_DIR, "data.json")

os.makedirs(DATA_DIR, exist_ok=True)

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

# Discord Bot

bot = commands.Bot(command_prefix="?", intents=discord.Intents.all())

# Loaded Message

@bot.event
async def on_ready():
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


# Line that runs the bot with a specific token

bot.run(TOKEN)