import os
import asyncio
from pathlib import Path

import discord
from discord.ext import commands
from dotenv import load_dotenv

from src.config_manager import ConfigManager

PROJECT_ROOT = Path(__file__).resolve().parents[1]
load_dotenv(Path(PROJECT_ROOT, '.env'))
TOKEN = os.getenv("DISCORD_TOKEN")
if not TOKEN:
    raise ValueError("❌ DISCORD_TOKEN not found in .env file.")

bot = commands.Bot(command_prefix=".", intents=discord.Intents.all())

bot.config = ConfigManager(PROJECT_ROOT)
bot.config.init()

async def load_cogs():
    cogs_dir = Path(__file__).parent / "cogs"
    for filename in os.listdir(cogs_dir):
        if filename.endswith(".py"):
            try:
                await bot.load_extension(f"src.cogs.{filename[:-3]}")
                print(f"✅ Loaded cog: {filename[:-3]}")
            except Exception as error:
                print(f"❌ Failed to load cog: {filename[:-3]}: {error}")

@bot.event
async def on_ready():
    print(f"✅ {bot.user} has connected to Discord!")
    print(f"📊 Connected on {len(bot.guilds)} servers.")

    await bot.change_presence(
        activity=discord.Activity(
            type=discord.ActivityType.listening,
            name=".help"
        )
    )

    print("🌍 [Main] Starting guild configuration check...")
    for i, guild in enumerate(bot.guilds):
        print(f"🌍 [Main] Processing guild {i+1}/{len(bot.guilds)}: {guild.id} - '{guild.name}'")
        created = bot.config.ensure_guild_entry(guild.id)
        print(f"🌍 [Main] ensure_guild_entry returned: {created}")
        if created:
            print(f"⚙️ [Config] Created config for guild {guild.id}: '{guild.name}'.")
        else:
            print(f"⚙️ [Config] Config already exists for guild {guild.id}: '{guild.name}'.")

    print(f"🌍 [Main] Guild configuration check completed.")

@bot.event
async def on_command_error(ctx, error):
    if isinstance(error, commands.CommandNotFound):
        await ctx.send("❌ This command does not exist.")
    elif isinstance(error, commands.NotOwner):
        await ctx.send("❌ Only the bot owner can use this command.")

@bot.command(name="reload", aliases=["r"], help="🔄️ OWNER LIMITED: Reloads the bot's scripts - useful for real time editing.")
@commands.is_owner()
async def reload(ctx, cog_name: str):
    cogs_dir = Path(__file__).parent / "cogs"

    if cog_name == "all":
        cogs = []
        for filename in os.listdir(cogs_dir):
            if filename.endswith(".py"):
                try:
                    await bot.reload_extension(f"src.cogs.{filename[:-3]}")
                    cogs.append(filename[:-3])
                except Exception as cog_error:
                    await ctx.send(f"❌ Error reloading cog: {filename[:-3]}: {cog_error}")
        await ctx.send(f"🔃 Reloaded {len(cogs)} cog(s): `{', '.join(cogs)}` ✅")
    else:
        try:
            await bot.reload_extension(f"src.cogs.{cog_name}")
            await ctx.send(f"🔃 Reloaded `{cog_name}` ✅")
        except Exception as cog_error:
            await ctx.send(f" ❌Failed reloading `{cog_name}`: {cog_error}")

async def main():
    async with bot:
        print("🚀 Initializing...")
        await load_cogs()
        await bot.start(TOKEN)


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("👋 Bot interrupted by user.")
    except Exception as e:
        print(f"❌ Fatal error: {e}")
