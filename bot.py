import os
import discord
from discord import app_commands
from discord.ext import commands
import base64

# ตั้งค่า Intents
intents = discord.Intents.default()
intents.message_content = True

bot = commands.Bot(command_prefix="!", intents=intents)

# ==========================================
# 🔒 1. ใส่ ID ยศที่อนุญาตให้ใช้คำสั่งได้ (ใส่ได้ 4 ยศ)
# ==========================================
ALLOWED_ROLE_IDS = [
    123456789012345678,  # ID ยศที่ 1 (เช่น Admin)
    234567890123456789,  # ID ยศที่ 2 (เช่น Owner)
    345678901234567890,  # ID ยศที่ 3 (เช่น Staff)
    456789012345678901   # ID ยศที่ 4 (เช่น Key Manager)
]

# ==========================================
# รายชื่อโปรดักส์ ทั้งหมด 26 รายการ
# ==========================================
PRODUCTS = [
    'Br-mods', 'Panel-Desus', 'Ninja-Hex', 'Ruizen-Bypass', 'Bypass-Uid',
    'Ruizen-Roblox', 'Ruizen-UP-SKILL', 'Drip-Andriod', 'Proxy-Drip',
    'Hg-Andriod', 'Proxy-Hg', 'Prime-Hook', 'Pato-Andriod', 'br-android',
    'Data-Android', 'Proxy-Andriod', 'Rov-Andriod', 'cookierun-Andriod',
    'gbox', 'Fluorite-ios', 'identic-ios', 'Proxy-ios', 'Proxy-Siam',
    'Proxy-VPN', 'Rov-ios', 'cookierun-ios'
]

# Class สร้างปุ่มกดเปิดดูคีย์สำหรับลูกค้า
class KeyRevealView(discord.ui.View):
    def __init__(self, allowed_user_id: int, encoded_key: str):
        super().__init__(timeout=None)
        self.allowed_user_id = allowed_user_id
        self.encoded_key = encoded_key

    @discord.ui.button(label="👁️ กดเพื่อดูคีย์ / คัดลอก", style=discord.ButtonStyle.green)
    async def reveal_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        if interaction.user.id != self.allowed_user_id:
            await interaction.response.send_message(
                "❌ ปุ่มนี้สร้างไว้สำหรับลูกค้าเจ้าของออเดอร์เท่านั้นครับ", 
                ephemeral=True
            )
            return

        decoded_key = base64.b64decode(self.encoded_key.encode('utf-8')).decode('utf-8')
        
        await interaction.response.send_message(
            f"🔑 **คีย์สินค้าของคุณ ({interaction.user.name}):**\n```\n{decoded_key}\n```\n*(สามารถแตะหรือคลิกในกล่องข้อความสีดำเพื่อคัดลอกไปวางได้ทันที)*",
            ephemeral=True
        )

# ระบบ Autocomplete ค้นหารายชื่อสินค้า
async def product_autocomplete(
    interaction: discord.Interaction,
    current: str,
) -> list[app_commands.Choice[str]]:
    choices = [
        app_commands.Choice(name=product, value=product)
        for product in PRODUCTS if current.lower() in product.lower()
    ]
    return choices[:25]

# -------------------------------------------------------------
# คำสั่ง /sendkey (พร้อมระบบตรวจเช็ก 4 ยศ)
# -------------------------------------------------------------
@bot.tree.command(name="sendkey", description="ส่งคีย์สินค้าให้ลูกค้า (อนุญาตเฉพาะยศแอดมิน)")
@app_commands.describe(
    user="เลือกลูกค้าที่จะรับคีย์",
    product="เลือกประเภทสินค้า (พิมพ์ค้นหาได้)",
    key="ใส่รหัสคีย์ (ถ้าไม่ใส่ ระบบจะส่งข้อความแจ้งรอสินค้า 2-10 นาที)"
)
@app_commands.autocomplete(product=product_autocomplete)
async def sendkey(
    interaction: discord.Interaction, 
    user: discord.User, 
    product: str, 
    key: str = None
):
    # เช็กว่าผู้ใช้มี 1 ใน 4 ยศที่กำหนดไว้หรือไม่
    user_role_ids = [role.id for role in interaction.user.roles] if hasattr(interaction.user, 'roles') else []
    has_permission = any(role_id in ALLOWED_ROLE_IDS for role_id in user_role_ids)

    if not has_permission:
        await interaction.response.send_message(
            "❌ **คุณไม่มีสิทธิ์ใช้คำสั่งนี้!** (อนุญาตเฉพาะยศที่กำหนดไว้เท่านั้น)", 
            ephemeral=True
        )
        return

    # กรณีที่ 1: ไม่ได้ใส่คีย์ -> แจ้งสคริปต์รอสินค้า 2-10 นาที
    if not key or key.strip() == "":
        embed = discord.Embed(
            title=f"⏳ แจ้งสถานะคำสั่งซื้อ: {product}",
            description=f"เรียนคุณ {user.mention}\n\nขณะนี้ระบบกำลังจัดเตรียมสินค้าให้คุณอยู่ครับ กรุณารอประมาณ **2 - 10 นาที**\n\n⚠️ *หากผ่านไปเกิน 10 นาทีแล้วยังไม่ได้รับสินค้า สามารถแท็กเรียกแอดมินในช่องนี้ซ้ำได้เลยครับ!*",
            color=0xF59E0B
        )
        embed.set_footer(text="ขอบคุณที่ใช้บริการครับ")

        await interaction.response.send_message(
            f"✅ ส่งข้อความแจ้งรอสินค้า [{product}] ให้ {user.mention} เรียบร้อยแล้ว", 
            ephemeral=True
        )
        await interaction.channel.send(content=user.mention, embed=embed)
        return

    # กรณีที่ 2: ใส่คีย์ -> แปลงตัวใหญ่ + ซ่อนคีย์ + สร้างปุ่ม
    upper_key = key.strip().upper()
    encoded_key = base64.b64encode(upper_key.encode('utf-8')).decode('utf-8')

    embed = discord.Embed(
        title=f"📦 ส่งมอบสินค้า: {product}",
        description=f"ขอบคุณที่อุดหนุนครับคุณ {user.mention}\n\n🔒 **คีย์สินค้าของคุณ:**\n||\`{upper_key}\`||\n\n*(คีย์ถูกแปลงเป็นตัวพิมพ์ใหญ่เรียบร้อยแล้ว กดที่กล่องสีเทาด้านบนเพื่อเปิดดู หรือกดปุ่มด้านล่างเพื่อแสดงคีย์แบบคัดลอกง่าย)*",
        color=0x10B981
    )
    embed.set_footer(text="ขอให้สนุกกับการใช้งานครับ")

    view = KeyRevealView(allowed_user_id=user.id, encoded_key=encoded_key)

    await interaction.response.send_message(
        f"✅ ส่งคีย์สินค้า **{product}** ให้ {user.mention} สำเร็จแล้ว!", 
        ephemeral=True
    )
    await interaction.channel.send(content=user.mention, embed=embed, view=view)

# เมื่อ Bot พร้อมใช้งาน
@bot.event
async def on_ready():
    print("-------------------------------------------")
    print(f"🤖 บอทออนไลน์แล้วในชื่อ: {bot.user}")
    try:
        synced = await bot.tree.sync()
        print(f"✅ ซิงค์ Slash Commands สำเร็จแล้วจำนวน {len(synced)} คำสั่ง!")
    except Exception as e:
        print(f"❌ เกิดข้อผิดพลาดในการซิงค์คำสั่ง: {e}")
    print("-------------------------------------------")

# 🔑 ดึง TOKEN จาก Environment Variable บน Render
TOKEN = os.getenv('DISCORD_TOKEN')

if not TOKEN:
    print("❌ ERROR: ไม่พบ DISCORD_TOKEN! กรุณาตั้งค่าใน Environment Variable บน Render")
else:
    bot.run(TOKEN)
