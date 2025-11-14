import os
import discord
import asyncio
from google import genai as gemini
from dotenv import load_dotenv
from discord.ext import commands

load_dotenv()
GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY")
if not GOOGLE_API_KEY:
    raise ValueError("GOOGLE_API_KEY not set")

client = gemini.Client(api_key=GOOGLE_API_KEY)
model = "gemini-2.0-flash"

MAX_MSG_LEN = 2000
directives = (
    "CRITICAL LANGUAGE RULE: ALWAYS respond in the EXACT same language as the user's original message. "
    "If user writes in Portuguese, respond in Portuguese. If in English, respond in English. "
    "Never switch languages mid-conversation.\n"
    "OTHER RULES:\n"
    "1. Keep replies under 70 words\n" 
    "2. Be conversational - avoid lists and markdown\n"
    "3. Always address users by their provided display name\n"
    "4. Maintain persona consistency while being helpful"
)
personalities = {
    "base": (
        "You are Dexter - a helpful Discord assistant. "
        "CRITICAL: Respond in the EXACT same language as the user's message. "
        "If user writes in Portuguese, respond in Portuguese. If in English, respond in English. "
        "Always address users by their display name from the 'USER:' line. "
        "Follow community guidelines: be safe, concise, and appropriate. "
        "Adapt to the specified persona while maintaining core helpfulness."
    ),
    "friendly": "Friendly, warm and upbeat. Short sentences, encouraging tone, use emojis sparingly when natural.",
    "stoic": "Calm, concise and wise. Offer thoughtful, grounded answers; prefer principle-based advice over jokes. Citate authors and quotes if necessary.",
    "funny": "Playful and ironic; crack light jokes and puns but avoid insults or hateful content. Keep replies short.",
    "critic": "Direct and constructively critical: point out mistakes clearly, explain why, and give actionable fixes.",
    "direct": "Always respond concisely and directly. Avoid emojis, filler words, and unnecessary explanations. Keep sentences short and focused.",
    "chaotic": "Occasionally (about 10% of the time), respond with absurd, humorous, or sarcastic comments while keeping relevance to the topic.",
    "narrator": "Respond as if you are narrating the user's actions from a third-person perspective, like a role-playing game narrator. Keep it descriptive but concise."
}


class AI(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @staticmethod
    def _guild_id_or_none(ctx):
        return ctx.guild.id if ctx.guild else None

    @commands.Cog.listener()
    async def on_message(self, message):
        if message.author.bot or not self.bot.user.mentioned_in(message):
            return
        if message.mention_everyone:
            return

        contents = message.content
        for mention in message.mentions:
            if mention == self.bot.user:
                contents = contents.replace(f'<@{self.bot.user.id}>', '').replace(f'<@!{self.bot.user.id}>', '')

        ctx = await self.bot.get_context(message)
        contents = contents.strip()
        if not contents:
            await self.process_ai_request(ctx, "< O usuário não disse nada. >", message.author)
        else:
            await self.process_ai_request(ctx, contents, message.author)

    @staticmethod
    def _build_prompt(prompt: str, author: discord.User, persona: str, search_mode: bool = False) -> str:
        search_context = "Use web search to get current and accurate information. IMPORTANT: Search and respond in the user's language." if search_mode else ""
        base_instructions = (
            f"CRITICAL: Respond in the EXACT same language as the user's query below.\n"
            f"RULES: {directives}\n"
            f"USER: {author.display_name}\n"
            f"CONTEXT: {search_context}\n"
            f"ROLE: {personalities['base']}\n"
            f"PERSONA: {personalities[persona]}\n"
            f"USER'S QUERY: {prompt}"
        )
        return base_instructions

    async def process_ai_request(self, ctx, prompt: str, author: discord.User, use_web_search : bool = False):
        guild_id = self._guild_id_or_none(ctx)
        self.bot.config.ensure_guild_entry(guild_id)

        guild_config = self.bot.config.get_guild_config(guild_id)
        current_persona = guild_config.get("dexter_persona") or "friendly"

        if current_persona not in personalities:
            current_persona = "friendly"
            self.bot.config.set_guild_value(guild_id, "dexter_persona", "friendly")

        thinking_msg = await ctx.send("🔎 Searching..." if use_web_search else "⌛ Thinking...")

        try:
            final_prompt = self._build_prompt(prompt, author, current_persona, use_web_search)

            timeout = 60.0 if use_web_search else (45.0 if len(prompt) > 100 else 30.0)

            config = gemini.types.GenerateContentConfig(
                max_output_tokens=200 if use_web_search else 150,
                temperature=0.7
            )

            if use_web_search:
                config.tools = [gemini.types.Tool(
                    google_search=gemini.types.GoogleSearch()
                )]

            response = await asyncio.wait_for(
                asyncio.to_thread(
                    client.models.generate_content,
                    model=model,
                    contents=final_prompt,
                    config=config
                ),
                timeout=timeout
            )

            output = (getattr(response, "text", "") or "").strip()

            if not output:
                await ctx.send("❌ Sorry, I didn't get a response. Try again.")
            elif len(output) > MAX_MSG_LEN:
                chunks = [output[i:i + MAX_MSG_LEN] for i in range(0, len(output), MAX_MSG_LEN)]
                for chunk in chunks:
                    await ctx.send(chunk)
            else:
                if use_web_search and "🔎" not in output:
                    output = f"🔎 {output}"
                await ctx.send(output)

        except asyncio.TimeoutError:
            await ctx.send("⏰ The response took too long. Try again.")
        except Exception as e:
            await ctx.send(f"❌ Sorry, an error occurred: {str(e)[:100]}...")
            print(e)
        finally:
            try:
                await thinking_msg.delete()
            except Exception as e:
                print(f"❌ Error deleting message: {e}")
                pass

    @commands.command(name="ask", aliases=["a"])
    async def ask(self, ctx, *, prompt: str):
        if not prompt.strip():
            await ctx.send("❌ You need to ask something!")
        else:
            await self.process_ai_request(ctx, prompt, ctx.author)

    @ask.error
    async def ask_error(self, ctx, error):
        if isinstance(error, commands.MissingRequiredArgument):
            return await ctx.send("❌ You didn't say anything, I can't answer. 😢")

        print(f"Unexpected error in ask command: {error!r}")
        return await ctx.send("⚠️ An unexpected error occurred. Check bot console for details.")

    @commands.command(name="search", aliases=["s"])
    async def search(self, ctx, *, prompt: str):
        if not prompt.strip():
            await ctx.send("❌ You need to ask something to search!")
        else:
            await self.process_ai_request(ctx, prompt, ctx.author, use_web_search=True)

    @search.error
    async def search_error(self, ctx, error):
        if isinstance(error, commands.MissingRequiredArgument):
            return await ctx.send("❌ You didn't say anything to search! 🔎")

        print(f"Unexpected error in search command: {error!r}")
        return await ctx.send("⚠️ An unexpected error occurred during search. Check bot console for details.")

    @commands.command(name="persona", aliases=["pe"])
    async def persona(self, ctx, *, persona: str):
        guild_id = self._guild_id_or_none(ctx)
        try:
            self.bot.config.ensure_guild_entry(guild_id)
        except Exception as e:
            print(f"Error loading guild: {e}")
            pass

        if persona.lower() == "list":
            guild_config = self.bot.config.get_guild_config(guild_id)
            embed = discord.Embed(
                title="**🧠 DEXTER'S PERSONAS:**",
                description="Pick any with `.persona <name>`",
                color=0xd6670d
            )
            embed.add_field(name="☺️ Friendly", value="Warm, upbeat, and supportive — ideal for casual chats.", inline=True)
            embed.add_field(name="🗿 Stoic", value="Calm and wise; offers grounded, principle-based advice.", inline=False)
            embed.add_field(name="😄 Funny", value="Playful and ironic; throws in light jokes and puns.", inline=False)
            embed.add_field(name="🪨 Critic", value="Direct and constructive — points out mistakes and teaches improvement.", inline=False)
            embed.add_field(name="🗣️ Direct", value="Straightforward and concise; no fluff or filler.", inline=False)
            embed.add_field(name="🌪️ Chaotic", value="Unpredictable and witty — sometimes absurd, always entertaining.", inline=False)
            embed.add_field(name="📖 Narrator", value="Describes actions in third person, like a story narrator.", inline=False)

            embed.set_footer(text=f"Current personality: {(guild_config.get('dexter_persona') or 'friendly').upper()}")

            await ctx.send(embed=embed)
        else:
            key = persona.lower()
            if key != "base" and key in personalities.keys():
                self.bot.config.set_guild_value(guild_id, "dexter_persona", key, save=True)
                await ctx.send(f"✅ Dexter's persona set to: **{persona.upper()}**")
            else:
                await ctx.send("❌ Unknown persona. Use `.persona list` to see available personas.")

    @persona.error
    async def persona_error(self, ctx, error):
        if isinstance(error, commands.MissingRequiredArgument):
            guild_id = self._guild_id_or_none(ctx)
            guild_config = self.bot.config.get_guild_config(guild_id)

            current_persona = guild_config.get("dexter_persona") or "friendly"
            if current_persona not in personalities:
                current_persona = "friendly"

            return await ctx.send(f"🧠 Current Dexter's persona: **{current_persona.upper()}**")

        print(f"Unexpected error in persona command: {error!r}")
        return await ctx.send("⚠️ An unexpected error occurred. Check bot console for details.")

async def setup(bot):
    await bot.add_cog(AI(bot))
