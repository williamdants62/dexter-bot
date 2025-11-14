import discord
from discord.ext import commands
from datetime import datetime


class Events(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @staticmethod
    def _guild_id(member: discord.Member):
        return member.guild.id if member.guild else None

    @commands.Cog.listener()
    async def on_member_join(self, member: discord.Member):
        guild_id = self._guild_id(member)
        try:
            self.bot.config.ensure_guild_entry(guild_id)
        except Exception as e:
            print(f"Error loading guild: {e}")
            return

        config = self.bot.config.get_guild_config(guild_id)
        auto_role_id = config.get("auto_role")

        if auto_role_id:
            role = member.guild.get_role(auto_role_id)
            if role:
                try:
                    await member.add_roles(role)
                except (discord.Forbidden, discord.HTTPException):
                    print(f"Error adding role. No permission or HTTP problem.")
                except Exception as e:
                    print(f"Error adding role: {e}")

        notification_channel_id = self.bot.config.get_channel_id(guild_id, "notification_channel")
        if not notification_channel_id:
            return

        channel = member.guild.get_channel(notification_channel_id)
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
        guild_id = self._guild_id(member)
        try:
            self.bot.config.ensure_guild_entry(guild_id)
        except Exception as e:
            print(f"Error loading guild: {e}")
            return

        notification_channel = self.bot.config.get_channel_id(guild_id, "notification_channel")
        if not notification_channel:
            return

        channel = member.guild.get_channel(notification_channel)
        if channel is None:
            return

        embed = discord.Embed(
            title=f"**🚶‍♂️ {member.display_name.upper()} HAS LEFT THE SERVER...**",
            description=f"Bye for now! We hope you get back soon.",
            color=0xd6670d
        )
        embed.set_thumbnail(url=member.display_avatar.url)
        embed.set_footer(text=f"🕐 Date: {datetime.now().date()} | Time: {datetime.now().hour:02d}:{datetime.now().minute:02d}")

        await channel.send(embed=embed)

async def setup(bot):
    await bot.add_cog(Events(bot))
