import discord
from discord.ext import commands


class Admin(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @staticmethod
    def _guild_id(ctx):
        return ctx.guild.id if ctx.guild else None

    @commands.command(name="adminchannel", aliases=["ac"])
    @commands.guild_only()
    @commands.has_permissions(administrator=True)
    async def admin_channel(self, ctx, channel: discord.TextChannel = None):
        guild_id = self._guild_id(ctx)
        try:
            self.bot.config.ensure_guild_entry(guild_id)
        except Exception as e:
            print(f"Eror loading guild: {e}")
            pass

        if channel is None:
            current = self.bot.config.get_channel_id(guild_id, "admin_channel")
            if current is None:
                await ctx.send("❌ No admin channel configured.")
            else:
                ch = ctx.guild.get_channel(current)
                await ctx.send(f"⚙️ Current admin channel: {ch.mention if ch else f'ID {current} (not found)'}")
        else:
            current = self.bot.config.get_channel_id(guild_id, "admin_channel")
            if current == channel.id:
                await ctx.send(f"⚠️ Admin channel already set to {channel.mention}")
            else:
                self.bot.config.set_channel_id(guild_id, "admin_channel", channel.id)
                await ctx.send(f"✅ Admin channel set to {channel.mention}.")

    @admin_channel.error
    async def admin_channel_error(self, ctx, error):
        if isinstance(error, commands.MissingPermissions):
            return await ctx.send("❌ You don't have permissions to use this command.")
        if isinstance(error, commands.MissingRequiredArgument):
            return await ctx.send("❌ You need to specify the channel you want to use as the admin channel.")
        if isinstance(error, commands.CheckFailure):
            return await ctx.send("❌ You can't use that command here (check failed).")

        if isinstance(error, commands.ChannelNotFound):
            raw_arg = ctx.message.content.strip().split()[-1].lower()
            if raw_arg == "clear":
                guild_id = self._guild_id(ctx)
                try:
                    self.bot.config.ensure_guild_entry(guild_id)
                except Exception as e:
                    print(f"Error loading guild: {e}")
                    pass

                self.bot.config.set_channel_id(guild_id, "admin_channel", None)
                return await ctx.send("✅ Admin channel removed.")
            else:
                return await ctx.send("❌ This channel doesn't exist on this server.")

        print(f"Unexpected error in admin channel command: {error!r}")
        return await ctx.send("⚠️ An unexpected error occurred. Check bot console for details.")

    @commands.command(name="notificationchannel", aliases=["nc"])
    @commands.guild_only()
    @commands.has_permissions(administrator=True)
    async def notification_channel(self, ctx, channel: discord.TextChannel = None):
        guild_id = self._guild_id(ctx)
        try:
            self.bot.config.ensure_guild_entry(guild_id)
        except Exception as e:
            print(f"Error loading guild: {e}")
            pass

        if channel is None:
            current = self.bot.config.get_channel_id(guild_id, "notification_channel")
            if current is None:
                await ctx.send("❌ No notification channel configured.")
            else:
                ch = ctx.guild.get_channel(current)
                await ctx.send(f"⚙️ Current notification channel: {ch.mention if ch else f'ID {current} (not found)'}")
        else:
            current = self.bot.config.get_channel_id(guild_id, "notification_channel")
            if current == channel.id:
                await ctx.send(f"⚠️ Notification channel already set to {channel.mention}.")
            else:
                self.bot.config.set_channel_id(guild_id, "notification_channel", channel.id)
                await ctx.send(f"✅ Notification channel set to {channel.mention}.")

    @notification_channel.error
    async def notification_channel_error(self, ctx, error):
        if isinstance(error, commands.MissingPermissions):
            return await ctx.send("❌ You don't have permissions to use this command.")
        if isinstance(error, commands.MissingRequiredArgument):
            return await ctx.send("❌ You need to specify the channel you want to use as the notification channel.")
        if isinstance(error, commands.CheckFailure):
            return await ctx.send("❌ You can't use that command here (check failed).")

        if isinstance(error, commands.ChannelNotFound):
            raw_arg = ctx.message.content.strip().split()[-1].lower()
            if raw_arg == "clear":
                guild_id = self._guild_id(ctx)
                try:
                    self.bot.config.ensure_guild_entry(guild_id)
                except Exception as e:
                    print(f"Error loading guild: {e}")
                    pass
                self.bot.config.set_guild_value(guild_id, "notification_channel", None)
                return await ctx.send("✅ Notification channel removed.")
            else:
                return await ctx.send("❌ This channel doesn't exist on this server.")

        print(f"Unexpected error in notification channel command: {error!r}")
        return await ctx.send("⚠️ An unexpected error occurred. Check bot console for details.")

    @commands.command(name="autorole", aliases=["ar"])
    @commands.guild_only()
    @commands.has_permissions(administrator=True)
    async def auto_role(self, ctx, role: discord.Role = None):
        guild_id = self._guild_id(ctx)

        if role is None:
            config = self.bot.config.get_guild_config(guild_id)
            auto_role_id = config.get("auto_role")

            if auto_role_id:
                current_role = ctx.guild.get_role(auto_role_id)
                if current_role:
                    await ctx.send(f"🎯 Current auto role: **{current_role.name}**")
                else:
                    await ctx.send("❌ Auto role set but not found (might've been deleted).")
                    self.bot.config.set_guild_value(guild_id, "auto_role", None)
            else:
                await ctx.send(f"❌ No auto role configured on this server. Use `.autorole <@role|id>` to set it.")
        elif role.position >= ctx.guild.me.top_role.position:
            await ctx.send("❌ I can't add this role! It's above or in the same position as mine.")
        elif role.is_default():
            await ctx.send("❌ I can't define `@everyone` as an auto role.")
        else:
            self.bot.config.set_guild_value(guild_id, "auto_role", role.id)

            embed = discord.Embed(
                title="✅ Auto Role Defined",
                description=f"New members will automatically receive: **{role.name}**",
                color=0xd6670d
            )
            embed.add_field(name="Role ID", value=role.id, inline=False)

            await ctx.send(embed=embed)

    @auto_role.error
    async def auto_role_error(self, ctx, error):
        if isinstance(error, commands.MissingPermissions):
            return await ctx.send("❌ You don't have permission to use this command.")
        if isinstance(error, commands.BotMissingPermissions):
            return await ctx.send("❌ I don't have the required permission: `Manage Roles`.")
        if isinstance(error, commands.RoleNotFound):
            raw_arg = ctx.message.content.strip().split()[-1].lower()
            if raw_arg == "clear":
                guild_id = self._guild_id(ctx)
                try:
                    self.bot.config.ensure_guild_entry(guild_id)
                except Exception as e:
                    print(f"Error loading guild: {e}")
                    pass
                self.bot.config.set_channel_id(guild_id, "auto_role", None)
                return await ctx.send("✅ Auto role removed.")
            else:
                return await ctx.send("❌ This role doesn't exist on this server.")
        if isinstance(error, commands.CheckFailure):
            return await ctx.send("❌ You can't use that command here (check failed).")

        print(f"Unexpected error in auto role command: {error!r}")
        return await ctx.send("⚠️ An unexpected error occurred. Check bot console for details.")

    @commands.command(name="disconnect", aliases=["d"])
    @commands.guild_only()
    @commands.has_permissions(administrator=True)
    async def disconnect(self, ctx, member: discord.Member):
        try:
            member_found = False
            voice_channel = None

            for channel in ctx.guild.voice_channels:
                for voice_member in channel.members:
                    if voice_member.id == member.id:
                        voice_channel = channel
                        await member.move_to(None)
                        break

            if not member_found:
                await ctx.send("❌ The chosen member was not found in any voice channel.")
            else:
                await ctx.send(f"✅ {member.mention} has been successfully disconnected from {voice_channel.mention}.")
        except Exception as e:
            await ctx.send(f"❌ An error ocurred: {e}")

    @disconnect.error
    async def disconnect_error(self, ctx, error):
        if isinstance(error, commands.MissingRequiredArgument):
            return await ctx.send("ℹ️ Usage: `.disconnect <@member|id>`")
        if isinstance(error, commands.MissingPermissions):
            return await ctx.send("❌ You don't have permission to use this command.")
        if isinstance(error, commands.BotMissingPermissions):
            return await ctx.send("❌ I don't have the required permission: `Kick Members`.")
        if isinstance(error, commands.CheckFailure):
            return await ctx.send("❌ You can't use that command here (check failed).")

        print(f"Unexpected error in kick command: {error!r}")
        return await ctx.send("⚠️ An unexpected error occurred. Check bot console for details.")

    @commands.command(name="kick", aliases=["k"])
    @commands.guild_only()
    @commands.has_permissions(kick_members=True)
    @commands.bot_has_permissions(kick_members=True)
    async def kick(self, ctx, member: discord.Member, *, reason: str = "No reason provided"):
        if member == ctx.author:
            await ctx.send(f"❌ You cannot kick yourself, {member.mention}.")
        elif member == ctx.guild.owner:
            await ctx.send("❌ You cannot kick the server owner.")
        elif member.top_role >= ctx.guild.me.top_role:
            await ctx.send("❌ I cannot kick an user with higher role than mine.")
        else:
            try:
                await member.kick(reason=reason)
            except discord.Forbidden:
                await ctx.send("❌ I don't have permission to kick this user.")
            except discord.HTTPException:
                await ctx.send("❌ Error while trying to kick this user.")
            else:
                embed = discord.Embed(
                    title="**⚠️ USER KICKED**",
                    description=f"**{member.display_name}** has been kicked.\n**Reason**: {reason}.",
                    color=0xd6670d
                )
                embed.set_thumbnail(url=member.display_avatar.url)
                embed.set_footer(text=f"ℹ️ Requested by {ctx.author}", icon_url=ctx.author.display_avatar.url)

                cfg = self.bot.config.get_channel_id(ctx.guild.id, "admin_channel")
                if cfg is None:
                    await ctx.send(embed=embed)
                else:
                    channel = ctx.guild.get_channel(cfg)
                    if channel:
                        await channel.send(embed=embed)
                    else:
                        await ctx.send(embed=embed)

    @kick.error
    async def kick_error(self, ctx, error):
        if isinstance(error, commands.MissingRequiredArgument):
            return await ctx.send("ℹ️ Usage: `.kick <@member|id> [reason]`")
        if isinstance(error, commands.MemberNotFound):
            return await ctx.send("❌ Member not found. Mention the member or use their ID.")
        if isinstance(error, commands.MissingPermissions):
            return await ctx.send("❌ You don't have permission to use this command.")
        if isinstance(error, commands.BotMissingPermissions):
            return await ctx.send("❌ I don't have the required permission: `Kick Members`.")
        if isinstance(error, commands.CheckFailure):
            return await ctx.send("❌ You can't use that command here (check failed).")

        print(f"Unexpected error in kick command: {error!r}")
        return await ctx.send("⚠️ An unexpected error occurred. Check bot console for details.")

    @commands.command(name="ban", aliases=["b"])
    @commands.guild_only()
    @commands.has_permissions(ban_members=True)
    @commands.bot_has_permissions(ban_members=True)
    async def ban(self, ctx, member: discord.Member, *, reason: str = "No reason provided"):
        if member == ctx.author:
            await ctx.send(f"❌ You cannot ban yourself, {member.mention}.")
        elif member == ctx.guild.owner:
            await ctx.send("❌ You cannot ban the server owner.")
        elif member.top_role >= ctx.guild.me.top_role:
            await ctx.send("❌ I cannot ban an user with higher role than mine.")
        else:
            try:
                await member.ban(reason=reason)
            except discord.Forbidden:
                await ctx.send("❌ I don't have permission to ban this user.")
            except discord.HTTPException:
                await ctx.send("❌ Error while trying to ban this user.")
            else:
                embed = discord.Embed(
                    title="**⛔ USER BANNED**",
                    description=f"**{member.display_name}** has been banned.\n **Reason**: {reason}.",
                    color=0xd6670d
                )
                embed.set_thumbnail(url=member.display_avatar.url)
                embed.set_footer(text=f"ℹ️ Requested by {ctx.author}", icon_url=ctx.author.display_avatar.url)

                cfg = self.bot.config.get_channel_id(ctx.guild.id, "admin_channel")
                if cfg is None:
                    await ctx.send(embed=embed)
                else:
                    channel = ctx.guild.get_channel(cfg)
                    if channel:
                        await channel.send(embed=embed)
                    else:
                        await ctx.send(embed=embed)

    @ban.error
    async def ban_error(self, ctx, error):
        if isinstance(error, commands.MissingRequiredArgument):
            return await ctx.send("ℹ️ Usage: `.ban <@member|id> [reason]`")
        if isinstance(error, commands.MemberNotFound):
            return await ctx.send("❌ Member not found. Mention the member or use their ID.")
        if isinstance(error, commands.MissingPermissions):
            return await ctx.send("❌ You don't have permission to use this command.")
        if isinstance(error, commands.BotMissingPermissions):
            return await ctx.send("❌ I don't have the required permission: `Ban Members`.")
        if isinstance(error, commands.CheckFailure):
            return await ctx.send("❌ You can't use that command here (check failed).")

        print(f"Unexpected error in ban command: {error!r}")
        return await ctx.send("⚠️ An unexpected error occurred. Check bot console for details.")

    @commands.command(name="unban", aliases=["u"])
    @commands.guild_only()
    @commands.has_permissions(ban_members=True)
    @commands.bot_has_permissions(ban_members=True)
    async def unban(self, ctx, *, member: str = None):
        if not member:
            await ctx.send("ℹ️ Usage: `.unban <name#discrim|id>`")
        else:
            user_obj = None
            try:
                async for ban_entry in ctx.guild.bans(limit=None):
                    user = ban_entry.user
                    if f"{user.name}#{user.discriminator}" == member or str(user.id) == member or user.name == member:
                        user_obj = user
                        break
                    if getattr(user, "global_name", None) and user.global_name == member:
                        user_obj = user
                        break
            except discord.Forbidden:
                await ctx.send("❌ I don't have permission to access the ban list.")
            except discord.HTTPException:
                await ctx.send("❌ Error while trying to access the ban list.")
            else:
                if user_obj is None:
                    await ctx.send("❌ User not found in the ban list.")
                else:
                    try:
                        await ctx.guild.unban(user_obj)
                    except discord.Forbidden:
                        await ctx.send("❌ I don't have permission to unban this user.")
                    except discord.HTTPException:
                        await ctx.send("❌ Error while trying to unban this user.")
                    else:
                        name = getattr(user_obj, "display_name", None) or getattr(user_obj, "name", str(user_obj))

                        embed = discord.Embed(
                            title="**✅ USER UNBANNED**",
                            description=f"**{name}** has been succesfully unbanned.\nWelcome back to the server!",
                            color=0xd6670d
                        )
                        embed.set_thumbnail(url=user_obj.display_avatar.url)
                        embed.set_footer(text=f"ℹ️ Requested by {ctx.author}", icon_url=ctx.author.display_avatar.url)

                        cfg = self.bot.config.get_channel_id(ctx.guild.id, "admin_channel")
                        if cfg is None:
                            await ctx.send(embed=embed)
                        else:
                            channel = ctx.guild.get_channel(cfg)
                            if channel:
                                await channel.send(embed=embed)
                            else:
                                await ctx.send(embed=embed)

    @unban.error
    async def unban_error(self, ctx, error):
        if isinstance(error, commands.BotMissingPermissions):
            return await ctx.send("❌ I don't have the required permission: `Ban Members`.")
        if isinstance(error, commands.MissingPermissions):
            return await ctx.send("❌ You don't have permission to use this command.")
        if isinstance(error, commands.CheckFailure):
            return await ctx.send("❌ You can't use that command here (check failed).")

        print(f"[unban] Unexpected error: {error!r}")
        return await ctx.send("⚠️ An unexpected error occurred. Check bot console for details.")

async def setup(bot):
    await bot.add_cog(Admin(bot))
