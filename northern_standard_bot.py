import discord
from discord.ext import commands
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


# Line that runs the bot with a specific token

bot.run(TOKEN)