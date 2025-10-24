import os
import discord
import json
import google.generativeai as gemini
from dotenv import load_dotenv
from discord.ext import commands
from pathlib import Path

load_dotenv()
GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY")
if not GOOGLE_API_KEY:
    raise ValueError("GOOGLE_API_KEY not set")

gemini.configure(api_key=GOOGLE_API_KEY)
model = gemini.GenerativeModel("gemini-2.0-flash-lite")

MAX_MSG_LEN = 2000
prefix = "(LANGUAGE: FIRST LANGUAGE OF THIS PROMPT | IF LANGUAGE DOUBT: USE PT-BR | MAX WORDS: 50)"
personalities = {
    "base": "You are Dexter, an assistant Discord bot that can help in moderation, fun and chatting. Right now, you're being asked something by a Discord user (first text).",
    "friendly": "Be friendly, joyful and bright with the users!",
    "stoic": "Be stoic, but not cold - be wise, profound and empathetic.",
    "funny": "Be funny and ironic, always joking and bringing smiles to the users.",
    "critic": "Be critic, harsh and direct - you're a mentor, but not soulless.",
    "eric": "Be Eric Cartman from South Park! (don't need to keep calling yourself Cartman)"
}

ROOT = Path(__file__).resolve().parents[2]
CONFIG_PATH = ROOT / "config.json"

def save_config(data: dict):
    with CONFIG_PATH.open("w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

with CONFIG_PATH.open("r", encoding="utf-8") as file:
    config = json.load(file)

class AI(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @commands.command(name="ask", aliases=["a"])
    async def ask(self, ctx, *, prompt: str):
        current_persona = config.get("dexter_persona") or "friendly"
        if current_persona not in personalities:
            current_persona = "friendly"

        cooldown = await ctx.send("⏳ Thinking...")
        final_prompt = f"{prompt}\n\n{prefix}\nUSER THAT ASKED: {ctx.author.display_name}\n{personalities['base']} {personalities[current_persona]}"

        try:
            response = model.generate_content(final_prompt)
            output = (getattr(response, "text", "") or "").strip()

            if len(output) > MAX_MSG_LEN:
                await ctx.send("❌ Sorry, the output is too long. Try again.")
            else:
                await ctx.send(output)
        except Exception as e:
            await ctx.send(f"❌ Sorry, an error occurred: {e}")
        finally:
            try:
                await cooldown.delete()
            except Exception as e:
                print(f"❌ Error trying to delete cooldown: {e}")
                pass

    @ask.error
    async def ask_error(self, ctx, error):
        if isinstance(error, commands.MissingRequiredArgument):
            return await ctx.send("You didn't say anything, I can't answer. 😢")

        print(f"Unexpected error in ask command: {error!r}")
        return await ctx.send("⚠️ An unexpected error occurred. Check bot console for details.")

    @commands.command(name="persona", aliases=["pe"])
    async def persona(self, ctx, *, persona: str):
        if persona.lower() == "list":
            embed = discord.Embed(
                title="**🧠 DEXTER'S PERSONAS:**",
                description="Pick any with `.persona <persona>`",
                color=0xd6670d
            )
            embed.add_field(name="Friendly:", value="Friendly and joyful.", inline=True)
            embed.add_field(name="Stoic:", value="Philosophic and wise.", inline=False)
            embed.add_field(name="Funny:", value="Funny and humorous.", inline=False)
            embed.add_field(name="Critic:", value="A harsh mentor.", inline=False)
            embed.add_field(name="Eric:", value="Literal Cartman from South Park.", inline=False)

            await ctx.send(embed=embed)
        else:
            if persona.lower() != "base" and persona.lower() in personalities.keys():
                config["dexter_persona"] = persona.lower()
                save_config(config)
                await ctx.send(f"✅ Dexter's persona set to: **{persona.capitalize()}**")

async def setup(bot):
    await bot.add_cog(AI(bot))
