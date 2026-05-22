import discord
from discord.ext import commands
from dotenv import load_dotenv
import os
import json
from datetime import datetime

load_dotenv()

intents = discord.Intents.default()
intents.members = True
intents.message_content = True

bot = commands.Bot(command_prefix="!", intents=intents, help_command=None)

VERI_DOSYASI = "veri.json"

def veri_yukle():
    if os.path.exists(VERI_DOSYASI):
        with open(VERI_DOSYASI, "r", encoding="utf-8") as f:
            return json.load(f)
    return {
        "onay_kanali": None,
        "log_kanali": None,
        "yetkili_rol": None,
        "abone_rol": None,
        "istatistik": {"onaylanan": 0, "reddedilen": 0}
    }

def veri_kaydet(veri):
    with open(VERI_DOSYASI, "w", encoding="utf-8") as f:
        json.dump(veri, f, indent=2, ensure_ascii=False)

veri = veri_yukle()

def yetkili_mi(member: discord.Member) -> bool:
    if member.guild_permissions.administrator or member.guild_permissions.manage_roles:
        return True
    yetkili_rol_id = veri.get("yetkili_rol")
    if yetkili_rol_id:
        rol = member.guild.get_role(int(yetkili_rol_id))
        if rol and rol in member.roles:
            return True
    return False

# ── Onay/Reddet butonları ─────────────────────────────────
class OnayView(discord.ui.View):
    def __init__(self, hedef: discord.Member, ss_url: str):
        super().__init__(timeout=None)
        self.hedef = hedef
        self.ss_url = ss_url

    @discord.ui.button(label="✅ Onayla", style=discord.ButtonStyle.success)
    async def onayla(self, interaction: discord.Interaction, button: discord.ui.Button):
        if not yetkili_mi(interaction.user):
            await interaction.response.send_message("❌ Yetkin yok.", ephemeral=True)
            return

        abone_rol_id = veri.get("abone_rol")
        if not abone_rol_id:
            await interaction.response.send_message("❌ Abone rolu ayarlanmamis. `!rol-ayarla @rol` yaz.", ephemeral=True)
            return

        rol = interaction.guild.get_role(int(abone_rol_id))
        if not rol:
            await interaction.response.send_message("❌ Rol bulunamadi, tekrar ayarla.", ephemeral=True)
            return

        try:
            await self.hedef.add_roles(rol)
        except discord.Forbidden:
            await interaction.response.send_message("❌ Rol verme yetkim yok, bot rolunu yukari tasi.", ephemeral=True)
            return

        veri["istatistik"]["onaylanan"] += 1
        veri_kaydet(veri)

        embed = discord.Embed(
            title="✅ Onaylandi",
            description=f"{self.hedef.mention} onaylandi → **{rol.name}** rolu verildi\nOnaylayan: {interaction.user.mention}",
            color=discord.Color.green(),
            timestamp=datetime.utcnow()
        )
        embed.set_image(url=self.ss_url)
        await interaction.response.edit_message(embed=embed, view=None)
        await log_gonder(interaction.guild, embed)

        try:
            dm = discord.Embed(
                title="✅ Basvurun Onaylandi!",
                description=f"**{interaction.guild.name}** sunucusunda abone basvurun onaylandi.\n**{rol.name}** rolu verildi.",
                color=discord.Color.green()
            )
            await self.hedef.send(embed=dm)
        except discord.Forbidden:
            pass

    @discord.ui.button(label="❌ Reddet", style=discord.ButtonStyle.danger)
    async def reddet(self, interaction: discord.Interaction, button: discord.ui.Button):
        if not yetkili_mi(interaction.user):
            await interaction.response.send_message("❌ Yetkin yok.", ephemeral=True)
            return

        veri["istatistik"]["reddedilen"] += 1
        veri_kaydet(veri)

        embed = discord.Embed(
            title="❌ Reddedildi",
            description=f"{self.hedef.mention} reddedildi\nReddeden: {interaction.user.mention}",
            color=discord.Color.red(),
            timestamp=datetime.utcnow()
        )
        embed.set_image(url=self.ss_url)
        await interaction.response.edit_message(embed=embed, view=None)
        await log_gonder(interaction.guild, embed)

        try:
            dm = discord.Embed(
                title="❌ Basvurun Reddedildi",
                description=f"**{interaction.guild.name}** sunucusunda abone basvurun reddedildi.\nTekrar deneyebilirsin.",
                color=discord.Color.red()
            )
            await self.hedef.send(embed=dm)
        except discord.Forbidden:
            pass

async def log_gonder(guild: discord.Guild, embed: discord.Embed):
    log_id = veri.get("log_kanali")
    if log_id:
        kanal = guild.get_channel(int(log_id))
        if kanal:
            await kanal.send(embed=embed)

# ── Hata yakalayici ───────────────────────────────────────
@bot.event
async def on_command_error(ctx, error):
    if isinstance(error, commands.MissingPermissions):
        await ctx.send("❌ Bu komutu kullanmak icin yetkin yok.")
    elif isinstance(error, commands.MissingRequiredArgument):
        await ctx.send("❌ Eksik parametre. `!yardim` yaz.")
    elif isinstance(error, commands.BadArgument):
        await ctx.send("❌ Gecersiz parametre. Kanali veya rolu dogru etiketle.")
    elif isinstance(error, commands.CommandNotFound):
        pass

# ── Komutlar ─────────────────────────────────────────────

@bot.command(name="yardim")
async def yardim(ctx):
    embed = discord.Embed(title="📖 Komut Listesi", color=discord.Color.blurple())
    embed.add_field(name="!kanal-ayarla #kanal", value="SS kanalini ayarla", inline=False)
    embed.add_field(name="!log-kanal #kanal", value="Log kanalini ayarla", inline=False)
    embed.add_field(name="!rol-ayarla @rol", value="Verilecek abone rolunu ayarla", inline=False)
    embed.add_field(name="!yetkili-rol @rol", value="Onay yapabilecek rolu ayarla", inline=False)
    embed.add_field(name="!istatistik", value="Onay/reddet istatistiklerini gor", inline=False)
    embed.add_field(name="!ayarlar", value="Tum ayarlari gor", inline=False)
    embed.add_field(name="!sifirla", value="Istatistikleri sifirla", inline=False)
    embed.set_footer(text="Prefix: !")
    await ctx.send(embed=embed)

@bot.command(name="kanal-ayarla")
@commands.has_permissions(administrator=True)
async def kanal_ayarla(ctx, kanal: discord.TextChannel):
    veri["onay_kanali"] = kanal.id
    veri_kaydet(veri)
    await ctx.send(f"✅ Onay kanali {kanal.mention} olarak ayarlandi.")

@bot.command(name="log-kanal")
@commands.has_permissions(administrator=True)
async def log_kanal(ctx, kanal: discord.TextChannel):
    veri["log_kanali"] = kanal.id
    veri_kaydet(veri)
    await ctx.send(f"✅ Log kanali {kanal.mention} olarak ayarlandi.")

@bot.command(name="rol-ayarla")
@commands.has_permissions(administrator=True)
async def rol_ayarla(ctx, rol: discord.Role):
    veri["abone_rol"] = rol.id
    veri_kaydet(veri)
    await ctx.send(f"✅ Abone rolu {rol.mention} olarak ayarlandi.")

@bot.command(name="yetkili-rol")
@commands.has_permissions(administrator=True)
async def yetkili_rol(ctx, rol: discord.Role):
    veri["yetkili_rol"] = rol.id
    veri_kaydet(veri)
    await ctx.send(f"✅ Yetkili rol {rol.mention} olarak ayarlandi.")

@bot.command(name="istatistik")
async def istatistik(ctx):
    stats = veri.get("istatistik", {"onaylanan": 0, "reddedilen": 0})
    embed = discord.Embed(title="📊 Istatistikler", color=discord.Color.blurple())
    embed.add_field(name="✅ Onaylanan", value=stats["onaylanan"], inline=True)
    embed.add_field(name="❌ Reddedilen", value=stats["reddedilen"], inline=True)
    embed.add_field(name="📋 Toplam", value=stats["onaylanan"] + stats["reddedilen"], inline=True)
    await ctx.send(embed=embed)

@bot.command(name="ayarlar")
@commands.has_permissions(administrator=True)
async def ayarlar(ctx):
    onay_id = veri.get("onay_kanali")
    log_id = veri.get("log_kanali")
    yetkili_id = veri.get("yetkili_rol")
    abone_id = veri.get("abone_rol")
    embed = discord.Embed(title="⚙️ Bot Ayarlari", color=discord.Color.blurple())
    embed.add_field(name="Onay Kanali", value=f"<#{onay_id}>" if onay_id else "Ayarlanmamis", inline=False)
    embed.add_field(name="Log Kanali", value=f"<#{log_id}>" if log_id else "Ayarlanmamis", inline=False)
    embed.add_field(name="Abone Rolu", value=f"<@&{abone_id}>" if abone_id else "Ayarlanmamis", inline=False)
    embed.add_field(name="Yetkili Rol", value=f"<@&{yetkili_id}>" if yetkili_id else "Sadece adminler", inline=False)
    await ctx.send(embed=embed)

@bot.command(name="sifirla")
@commands.has_permissions(administrator=True)
async def sifirla(ctx):
    veri["istatistik"] = {"onaylanan": 0, "reddedilen": 0}
    veri_kaydet(veri)
    await ctx.send("✅ Istatistikler sifirlanadi.")

# ── Mesaj Dinleyici ───────────────────────────────────────
@bot.event
async def on_message(message: discord.Message):
    if message.author.bot:
        return

    onay_id = veri.get("onay_kanali")
    if onay_id and message.channel.id == int(onay_id):
        if message.attachments:
            ss_url = message.attachments[0].url
            embed = discord.Embed(
                title="📋 Yeni Abone Basvurusu",
                description=f"{message.author.mention} ekran goruntusu gonderdi.",
                color=discord.Color.blurple(),
                timestamp=datetime.utcnow()
            )
            embed.set_image(url=ss_url)
            view = OnayView(hedef=message.author, ss_url=ss_url)
            await message.channel.send(embed=embed, view=view)

    await bot.process_commands(message)

@bot.event
async def on_ready():
    print(f"✅ {bot.user} aktif!")
    print(f"   Sunucu sayisi: {len(bot.guilds)}")
    await bot.change_presence(activity=discord.Activity(
        type=discord.ActivityType.watching,
        name="!yardim"
    ))

bot.run(os.getenv("TOKEN"))
