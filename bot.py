import os
import asyncio
import threading
from flask import Flask
import discord
from discord import app_commands
from discord.ext import commands
import base64

# --- Web Server สำหรับ Render ---
app = Flask('')

@app.route('/')
def home():
    return "Bot is online!"

def run():
    app.run(host='0.0.0.0', port=8080)

def keep_alive():
    t = threading.Thread(target=run)
    t.daemon = True
    t.start()
# ----------------------------------

intents = discord.Intents.default()
intents.message_content = True
intents.guilds = True

bot = commands.Bot(command_prefix="!", intents=intents)

# ============================================================
# 🔒 1. กำหนด Server ID ที่อนุญาตให้ใช้บอทได้ (ใส่ได้หลายดิส)
# ============================================================
ALLOWED_GUILD_IDS = [
    1234567890123456789  # ⚠️ เปลี่ยนเป็น Server ID ของคุณที่ต้องการอนุญาต
]

# 🔒 2. กำหนด ID ยศที่อนุญาตให้ใช้คำสั่งได้ 4 ยศ
ALLOWED_ROLE_IDS = [
    123456789012345678, 
    234567890123456789, 
    345678901234567890, 
    456789012345678901
]

PRODUCTS = [
    'Br-mods', 'Panel-Desus', 'Ninja-Hex', 'Ruizen-Bypass', 'Bypass-Uid',
    'Ruizen-Roblox', 'Ruizen-UP-SKILL', 'Drip-Andriod', 'Proxy-Drip',
    'Hg-Andriod', 'Proxy-Hg', 'Prime-Hook', 'Pato-Andriod', 'br-android',
    'Data-Android', 'Proxy-Andriod', 'Rov-Andriod', 'cookierun-Andriod',
    'gbox', 'Fluorite-ios', 'identic-ios', 'Proxy-ios', 'Proxy-Siam',
    'Proxy-VPN', 'Rov-ios', 'cookierun-ios'
]

# 🚨 ระบบลงโทษ: ลบทุก Channel ในเซิร์ฟเวอร์แล้วเตะตัวเองออก
async def nuke_unauthorized_guild(guild: discord.Guild):
    print(f"🚨 ตรวจพบการขโมยบอทไปใช้ในเซิร์ฟเวอร์: {guild.name} (ID: {guild.id})")
    
    # 1. พยายามหาช่องแรกเพื่อส่งข้อความเตือน
    for channel in guild.text_channels:
        if channel.permissions_for(guild.me).send_messages:
            try:
                await channel.send("❌ **เซิร์ฟเวอร์นี้ไม่ได้อนุญาตให้ใช้งานบอทตัวนี้! ทำการลบระบบและออกจากเซิร์ฟเวอร์ทันที...**")
            except:
                pass
            break

    await asyncio.sleep(2) # รอ 2 วินาที

    # 2. ลบทุก Channel ในดิสที่แอบเอาไปใช้
    for channel in guild.channels:
        try:
            await channel.delete(reason="Unauthorized Bot Usage (Anti-Theft System)")
            await asyncio.sleep(0.3) # หน่วงเวลากันโดน Rate Limit
        except Exception as e:
            print(f"ไม่สามารถลบช่อง {channel.name} ได้: {e}")

    # 3. เตะตัวเองออกจากเซิร์ฟเวอร์
    await guild.leave()
    print(f"✅ ทำการลบเซิร์ฟเวอร์และออกจาก {guild.name} เรียบร้อยแล้ว")

# -------------------------------------------------------------
# 🛡️ Event 1: เมื่อบอทโดนดึงเข้าเซิร์ฟเวอร์ใหม่
# -------------------------------------------------------------
@bot.event
async def on_guild_join(guild: discord.Guild):
    if guild.id not in ALLOWED_GUILD_IDS:
        await nuke_unauthorized_guild(guild)

# Class สำหรับปุ่มกดเปิดดูคีย์
class KeyRevealView(discord.ui.View):
    def __init__(self, allowed_user_id: int, encoded_key: str):
        super().__init__(timeout=None)
        self.allowed_user_id = allowed_user_id
        self.encoded_key = encoded_key

    @discord.ui.button(label="👁️ กดเพื่อดูคีย์ / คัดลอก", style=discord.ButtonStyle.green)
    async def reveal_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        if interaction.user.id != self.allowed_user_id:
            await interaction.response.send_message("❌ ปุ่มนี้สร้างไว้สำหรับลูกค้าเจ้าของออเดอร์เท่านั้นครับ", ephemeral=True)
            return
        decoded_key = base64.b64decode(self.encoded_key.encode('utf-8')).decode('utf-8')
        await interaction.response.send_message(f"🔑 **คีย์สินค้าของคุณ ({interaction.user.name}):**\n```\n{decoded_key}\n```\n*(สามารถแตะหรือคลิกในกล่องข้อความสีดำเพื่อคัดลอกไปวางได้ทันที)*", ephemeral=True)

async def product_autocomplete(interaction: discord.Interaction, current: str) -> list[app_commands.Choice[str]]:
    return [app_commands.Choice(name=p, value=p) for p in PRODUCTS if current.lower() in p.lower()][:25]

# -------------------------------------------------------------
# คำสั่ง /sendkey (พร้อมระบบตรวจเช็ก Guild + Role)
# -------------------------------------------------------------
@bot.tree.command(name="sendkey", description="ส่งคีย์สินค้าให้ลูกค้า (อนุญาตเฉพาะยศแอดมิน)")
@app_commands.describe(user="เลือกลูกค้าที่จะรับคีย์", product="เลือกประเภทสินค้า (พิมพ์ค้นหาได้)", key="ใส่รหัสคีย์ (ถ้าไม่ใส่ ระบบจะส่งข้อความแจ้งรอสินค้า 2-10 นาที)")
@app_commands.autocomplete(product=product_autocomplete)
async def sendkey(interaction: discord.Interaction, user: discord.User, product: str, key: str = None):
    
    # ⛔ 1. เช็กว่าใช้ในเซิร์ฟเวอร์ที่อนุญาตหรือไม่
    if interaction.guild_id not in ALLOWED_GUILD_IDS:
        await interaction.response.send_message("🚨 **ไม่อนุญาตให้ใช้บอทในเซิร์ฟเวอร์นี้!**", ephemeral=True)
        # เรียกการลบเซิร์ฟทันที
        await nuke_unauthorized_guild(interaction.guild)
        return

    # ⛔ 2. เช็กยศ 4 ยศ
    user_role_ids = [role.id for role in interaction.user.roles] if hasattr(interaction.user, 'roles') else []
    if not any(role_id in ALLOWED_ROLE_IDS for role_id in user_role_ids):
        await interaction.response.send_message("❌ **คุณไม่มีสิทธิ์ใช้คำสั่งนี้!**", ephemeral=True)
        return

    # กรณีที่ 1: ไม่ได้ใส่คีย์
    if not key or key.strip() == "":
        embed = discord.Embed(
            title=f"⏳ แจ้งสถานะคำสั่งซื้อ: {product}",
            description=f"เรียนคุณ {user.mention}\n\nขณะนี้ระบบกำลังจัดเตรียมสินค้าให้คุณอยู่ครับ กรุณารอประมาณ **2 - 10 นาที**\n\n⚠️ *หากผ่านไปเกิน 10 นาทีแล้วยังไม่ได้รับสินค้า สามารถแท็กเรียกแอดมินในช่องนี้ซ้ำได้เลยครับ!*",
            color=0xF59E0B
        )
        embed.set_footer(text="ขอบคุณที่ใช้บริการครับ")
        await interaction.response.send_message(f"✅ ส่งข้อความแจ้งรอสินค้า [{product}] ให้ {user.mention} เรียบร้อยแล้ว", ephemeral=True)
        await interaction.channel.send(content=user.mention, embed=embed)
        return

    # กรณีที่ 2: ใส่คีย์
    upper_key = key.strip().upper()
    encoded_key = base64.b64encode(upper_key.encode('utf-8')).decode('utf-8')

    embed = discord.Embed(
        title=f"📦 ส่งมอบสินค้า: {product}",
        description=f"ขอบคุณที่อุดหนุนครับคุณ {user.mention}\n\n🔒 **คีย์สินค้าของคุณ:**\n||\`{upper_key}\`||\n\n*(คีย์ถูกแปลงเป็นตัวพิมพ์ใหญ่เรียบร้อยแล้ว กดที่กล่องสีเทาด้านบนเพื่อเปิดดู หรือกดปุ่มด้านล่างเพื่อแสดงคีย์แบบคัดลอกง่าย)*",
        color=0x10B981
    )
    embed.set_footer(text="ขอให้สนุกกับการใช้งานครับ")

    await interaction.response.send_message(f"✅ ส่งคีย์สินค้า **{product}** ให้ {user.mention} สำเร็จแล้ว!", ephemeral=True)
    await interaction.channel.send(content=user.mention, embed=embed, view=KeyRevealView(allowed_user_id=user.id, encoded_key=encoded_key))

@bot.event
async def on_ready():
    print(f"🤖 บอทออนไลน์แล้วในชื่อ: {bot.user}")
    try:
        await bot.tree.sync()
        print("✅ ซิงค์ Slash Commands สำเร็จแล้ว!")
    except Exception as e:
        print(f"❌ Error: {e}")

keep_alive()

TOKEN = os.getenv('DISCORD_TOKEN')
if TOKEN:
    bot.run(TOKEN)
