import discord
from discord.ext import commands

class Basic(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @commands.command(name="ping", aliases=["p"])
    async def ping(self, ctx):
        await ctx.send("Pong! 🏓")

    @commands.command(name="icon", aliases=["i"])
    async def icon(self, ctx, *, user: discord.Member = None):
        if user is None:
            user = ctx.author

        embed = discord.Embed(
            title=f"**🖼️ {user.display_name}'s Icon**",
            color=0xed6125
        )
        embed.set_image(url=user.display_avatar.url)

        await ctx.send(embed=embed)

    @icon.error
    async def icon_error(self, ctx, error):
        if isinstance(error, commands.MissingRequiredArgument):
            return await ctx.send("Usage: `.icon [@member|id]`")

        print(f"Unexpected error in icon command: {error!r}")
        return await ctx.send("⚠️ An unexpected error occurred. Check bot console for details.")

async def setup(bot):
    await bot.add_cog(Basic(bot))
