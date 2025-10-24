import discord
import json
from discord.ext import commands
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CONFIG_PATH = ROOT / "config.json"

with CONFIG_PATH.open() as file:
    config = json.load(file)

class Events(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @commands.Cog.listener()
    async def on_member_join(self, member: discord.Member):
        notification_channel = config.get("notification_channel")

        if not notification_channel:
            return

        channel = member.guild.get_channel(notification_channel)
        if channel is None:
            return

        embed = discord.Embed(
            title=f"**👋 {member.display_name.upper()} HAS JOINED THE SERVER!**",
            description=f"Welcome to **{member.guild.name}**!",
            color=0xd6670d
        )
        embed.set_thumbnail(url=member.display_avatar.url)
        embed.set_footer(text=f"🕐 Date: {datetime.now().date()} | Time: {datetime.now().hour:02d}:{datetime.now().minute:02d}")

        await channel.send(embed=embed)

    @commands.Cog.listener()
    async def on_member_remove(self, member: discord.Member):
        notification_channel = config.get("notification_channel")

        if not notification_channel:
            return

        channel = member.guild.get_channel(notification_channel)
        if channel is None:
            return

        embed = discord.Embed(
            title=f"**🚶‍♂️ {member.display_name.upper()} HAS LEFT THE SERVER...**",
            description=f"Bye for now!",
            color=0xd6670d
        )
        embed.set_thumbnail(url=member.display_avatar.url)
        embed.set_footer(text=f"🕐 Date: {datetime.now().date()} | Time: {datetime.now().hour:02d}:{datetime.now().minute:02d}")

        await channel.send(embed=embed)

async def setup(bot):
    await bot.add_cog(Events(bot))
