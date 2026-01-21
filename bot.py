

import discord
from discord import app_commands
from discord.ext import commands
import requests
import os
import threading
from flask import Flask

# =====================
# CONFIG
# =====================
TOKEN = os.getenv("DISCORD_TOKEN")

intents = discord.Intents.all()
bot = commands.Bot(command_prefix="!", intents=intents)

config = {
    "segnalazioni": None,
    "revoca": None,
    "assistenza_vc": None,
    "assistenza_msg": None
}

# =====================
# FLASK (SERVE SOLO A RENDER)
# =====================
app = Flask(__name__)

@app.route("/")
def home():
    return "Bot online"

def run_flask():
    port = int(os.environ.get("PORT", 10000))
    app.run(host="0.0.0.0", port=port)

threading.Thread(target=run_flask).start()

# =====================
# FUNZIONI
# =====================
def roblox_avatar(user_id: int):
    url = (
        "https://thumbnails.roblox.com/v1/users/avatar-headshot"
        f"?userIds={user_id}&size=420x420&format=Png"
    )
    r = requests.get(url).json()
    return r["data"][0]["imageUrl"]

# =====================
# EVENTI
# =====================
@bot.event
async def on_ready():
    await bot.tree.sync()
    print(f"Online come {bot.user}")

@bot.event
async def on_voice_state_update(member, before, after):
    if (
        after.channel
        and config["assistenza_vc"]
        and after.channel.id == config["assistenza_vc"]
    ):
        canale = member.guild.get_channel(config["assistenza_msg"])
        if canale:
            await canale.send(
                f"🔔 {member.mention} è entrato in assistenza.\n"
                "Benvenuto/a nell'assistenza di **Perugia RP V.2**, "
                "a breve uno staffer sarà da lei."
            )

# =====================
# SETUP
# =====================
@bot.tree.command(name="setup")
@app_commands.describe(
    segnalazioni="Canale segnalazioni",
    revoca="Canale revoca ban",
    assistenza_vc="Canale vocale assistenza",
    assistenza_msg="Canale messaggi assistenza"
)
async def setup(
    interaction: discord.Interaction,
    segnalazioni: discord.TextChannel,
    revoca: discord.TextChannel,
    assistenza_vc: discord.VoiceChannel,
    assistenza_msg: discord.TextChannel
):
    config["segnalazioni"] = segnalazioni.id
    config["revoca"] = revoca.id
    config["assistenza_vc"] = assistenza_vc.id
    config["assistenza_msg"] = assistenza_msg.id

    await interaction.response.send_message(
        "✅ Setup completato correttamente",
        ephemeral=True
    )

    if not interaction.guild.voice_client:
        await assistenza_vc.connect()

# =====================
# PULSANTE REVOCA
# =====================
class RevocaView(discord.ui.View):
    def __init__(self, revoca_id):
        super().__init__(timeout=None)
        self.revoca_id = revoca_id

    @discord.ui.button(
        label="⛔ Revoca BAN",
        style=discord.ButtonStyle.danger
    )
    async def revoca(
        self,
        interaction: discord.Interaction,
        button: discord.ui.Button
    ):
        canale = interaction.guild.get_channel(self.revoca_id)
        if canale:
            await interaction.response.send_message(
                f"👉 Vai al canale: {canale.mention}",
                ephemeral=True
            )

# =====================
# REGISTRA BASE
# =====================
async def registra(
    interaction: discord.Interaction,
    tipo: str,
    nome: str,
    roblox_id: int,
    motivo: str,
    giorni: int = 0
):
    avatar = roblox_avatar(roblox_id)

    embed = discord.Embed(
        title=f"⚠️ {tipo}",
        color=discord.Color.red()
    )
    embed.set_thumbnail(url=avatar)

    embed.add_field(name="👤 Utente Roblox", value=nome, inline=False)
    embed.add_field(name="🆔 ID Roblox", value=str(roblox_id), inline=False)
    embed.add_field(name="📄 Motivazione", value=motivo, inline=False)

    if tipo == "BAN":
        durata = "Permanente" if giorni == 0 else f"{giorni} giorni"
        embed.add_field(name="⏳ Durata", value=durata, inline=False)

    embed.add_field(
        name="🛡️ Staffer",
        value=interaction.user.mention,
        inline=False
    )

    canale = interaction.guild.get_channel(config["segnalazioni"])
    if canale:
        await canale.send(
            embed=embed,
            view=RevocaView(config["revoca"])
        )

    await interaction.response.send_message(
        "✅ Segnalazione registrata",
        ephemeral=True
    )

# =====================
# COMANDI
# =====================
@bot.tree.command(name="registra-ban")
async def registra_ban(
    interaction: discord.Interaction,
    nome: str,
    roblox_id: int,
    motivo: str,
    giorni: int
):
    await registra(interaction, "BAN", nome, roblox_id, motivo, giorni)

@bot.tree.command(name="registra-warn")
async def registra_warn(
    interaction: discord.Interaction,
    nome: str,
    roblox_id: int,
    motivo: str
):
    await registra(interaction, "WARN", nome, roblox_id, motivo)

@bot.tree.command(name="registra-kick")
async def registra_kick(
    interaction: discord.Interaction,
    nome: str,
    roblox_id: int,
    motivo: str
):
    await registra(interaction, "KICK", nome, roblox_id, motivo)

# =====================
# AVVIO BOT (DEVE ESSERE L'ULTIMA RIGA)
# =====================
bot.run(TOKEN)
