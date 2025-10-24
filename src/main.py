import os
import discord
from discord.ext import commands
from dotenv import load_dotenv

load_dotenv()
TOKEN = os.getenv("DISCORD_TOKEN")

bot = commands.Bot(command_prefix=".", intents=discord.Intents.all())

async def load_cogs():
    for filename in os.listdir("./cogs"):
        if filename.endswith(".py"):
            await bot.load_extension(f"cogs.{filename[:-3]}")

@bot.event
async def on_ready():
    await bot.change_presence(activity=discord.Activity(type=discord.ActivityType.listening, name=".help"))
    print(f"{bot.user} has connected to Discord!")

@bot.command(name="reload", aliases=["r"])
@commands.is_owner()
async def reload(ctx, cog_name: str):
    if cog_name == "all":
        cogs = []
        for filename in os.listdir("./cogs"):
            if filename.endswith(".py"):
                await bot.reload_extension(f"cogs.{filename[:-3]}")
                cogs.append(filename[:-3])
        await ctx.send(f"Reloaded {len(cogs)} cog(s): `{', '.join(cogs)}` ✅")
    else:
        try:
            await bot.reload_extension(f"cogs.{cog_name}")
            await ctx.send(f"Reloaded `{cog_name}` ✅")
        except Exception as e:
            await ctx.send(f"Failed reloading `{cog_name}`: {e}")

async def main():
    async with bot:
        await load_cogs()
        await bot.start(TOKEN)

if __name__ == "__main__":
    import asyncio
    asyncio.run(main())
