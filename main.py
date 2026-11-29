import asyncio
import os
import random
from datetime import datetime, timedelta, timezone

from dotenv import load_dotenv
from telethon import Button, TelegramClient, events
from telethon.errors import FloodWaitError
from telethon.sessions import StringSession

# Múi giờ Việt Nam (UTC+7) để tính giờ nghỉ chính xác khi chạy trên server nước ngoài
VN_TZ = timezone(timedelta(hours=7))
SEND_INTERVAL_SECONDS = 5 * 60  # 5 phút giữa mỗi lần gửi
QUIET_START_HOUR = 0  # 24h (00:00)
QUIET_END_HOUR = 7    # 07:00 sáng

# Nạp biến môi trường từ file .env nếu chạy ở máy cá nhân
load_dotenv()


def get_required_env(name: str) -> str:
    value = os.getenv(name, "").strip()
    if not value:
        raise RuntimeError(f"Thiếu biến môi trường bắt buộc: {name}")
    return value


API_ID = int(get_required_env("TG_API_ID"))
API_HASH = get_required_env("TG_API_HASH")
TG_SESSION = get_required_env("TG_SESSION")
BOT_TOKEN = get_required_env("BOT_TOKEN")
ADMIN_ID = int(get_required_env("ADMIN_ID"))

# Danh sách nhóm mục tiêu
groups = [
    "checkscam_vn2",
    "DuongGdtg_Vn",
]

# Link ảnh đính kèm
image_url = "https://files.catbox.moe/31en9f.jpg"

# Danh sách 12 mẫu nội dung
captions = [
    "Bên e sẵn nguồn acc TikTok live, clone và TikTok Shop sạch cho ae chạy số lượng, giá tối ưu. Link bot ở bio để xem bảng giá và lên đơn tự động nhé.",
    "Cần tìm nguồn acc TikTok live ổn định, clone cứng hay TikTok Shop gắn giỏ hàng? ae ghé link bot ở bio e tham khảo chi tiết nha.",
    "Chuyên cung cấp tài khoản TikTok bật live, clone tương tác tốt và TikTok Shop uy tín, bảo hành rõ ràng. e có để sẵn link bot ở bio cho mọi người check kho.",
    "Kho bên e luôn sẵn TikTok live, acc clone nuôi lâu và TikTok Shop đủ follow, giao nhanh 24/7. ae cần lấy hàng cứ bấm vào link bot ở bio nhé.",
    "ae đang thiếu acc TikTok live, clone sạch hay TikTok Shop bán hàng có thể đặt trực tiếp qua link bot ở bio, hệ thống xử lý tự động rất tiện.",
    "Nhận cấp sỉ và lẻ tài nguyên TikTok (live, clone, shop) chất lượng cho cá nhân và team. Chi tiết tồn kho với giá e cập nhật hết trong link bot ở bio ạ.",
    "Nay bên e mới về thêm lô acc TikTok live, clone và TikTok Shop cực mượt, tỷ lệ trust cao. mn vào link bot ở bio để test thử nhé.",
    "Hỗ trợ đầy đủ tài nguyên TikTok từ acc live, clone đến TikTok Shop chuẩn để ae triển khai ngay. Cần gấp cứ mở link bot ở bio e đặt cho nhanh nha.",
    "Đang muốn đẩy mạnh TikTok Shop hay cần thêm acc live, clone ổn định để scale team? Bên e có đủ ở link bot ở bio, anh em vào xem nhé.",
    "Cung cấp tài nguyên TikTok (live, clone, shop) giá mềm, có hỗ trợ hướng dẫn cho người mới. ae xem thông tin và tạo đơn tại link bot ở bio giúp e.",
    "ae nào cần nguồn acc TikTok live, clone với TikTok Shop ổn định lâu dài thì lưu lại nhé, toàn bộ hàng sẵn và chính sách bảo hành đều có trong link bot ở bio.",
    "sale TikTok live, clone, TikTok Shop. Cần lấy số lượng bao nhiêu ae cứ check trực tiếp qua link bot ở bio e.",
]

# Bộ icon ngẫu nhiên gắn vào cuối mỗi tin nhắn
end_icons = [
    "🔥", "⚡", "✨", "🚀", "💎", "👍", "👌", "🤝", "🙌", "💪",
    "🎯", "📌", "✅", "💯", "🛒", "📦", "💬", "📩", "📱", "🔔",
    "🌟", "⭐", "🎉", "🎊", "😎", "😉", "🙂", "😄", "🥳", "🤩",
    "❤️", "💙", "💚", "🧡", "💜", "🤍", "🫶", "🤙", "👇", "👉",
    "🏷️", "💰", "💸", "🎁", "☀️", "🍀", "⚡", "💥", "🫶", "✌️",
]

# Dùng StringSession để chạy trên container/cloud không cần lưu file .session ra ổ đĩa
user_client = TelegramClient(StringSession(TG_SESSION), API_ID, API_HASH)
bot_client = TelegramClient(StringSession(), API_ID, API_HASH)

# Biến trạng thái chạy/dừng
is_running = True
round_count = 0


def get_control_buttons():
    if is_running:
        return [
            [Button.inline("⏸ Tạm dừng", b"pause")],
            [Button.inline("📊 Kiểm tra trạng thái", b"status")],
        ]
    return [
        [Button.inline("▶️ Tiếp tục chạy", b"resume")],
        [Button.inline("📊 Kiểm tra trạng thái", b"status")],
    ]


async def notify_admin(text: str, with_buttons: bool = True):
    now = datetime.now(VN_TZ).strftime("%H:%M:%S %d/%m")
    msg = f"[{now}] {text}"
    print(msg, flush=True)
    try:
        buttons = get_control_buttons() if with_buttons else None
        await bot_client.send_message(ADMIN_ID, msg, parse_mode="html", buttons=buttons)
    except Exception as e:
        print(f"[Lỗi gửi thông báo Bot]: {e}", flush=True)


def is_quiet_hours() -> bool:
    """Nghỉ từ 24h (00:00) đến trước 07:00 sáng theo giờ Việt Nam."""
    hour = datetime.now(VN_TZ).hour
    return QUIET_START_HOUR <= hour < QUIET_END_HOUR


async def wait_if_paused_or_quiet():
    """Chờ nếu đang tạm dừng hoặc đang trong khung giờ nghỉ 00:00 - 07:00 VN."""
    notified_quiet = False
    while not is_running or is_quiet_hours():
        if is_quiet_hours() and not notified_quiet:
            await notify_admin("🌙 <b>Đã đến giờ nghỉ (00:00 - 07:00 VN)</b>\nBot tạm ngưng gửi tin đến 07:00 sáng.", with_buttons=True)
            notified_quiet = True
        await asyncio.sleep(2)


async def sleep_responsive(seconds: int):
    """Ngủ theo từng bước 2 giây để phản hồi nhanh khi bấm Tạm dừng hoặc vào giờ nghỉ."""
    steps = max(1, seconds // 2)
    for _ in range(steps):
        await wait_if_paused_or_quiet()
        await asyncio.sleep(2)


@bot_client.on(events.NewMessage(pattern="/start", from_users=ADMIN_ID))
async def start_handler(event):
    status_text = "🟢 Đang chạy" if is_running else "🔴 Đang tạm dừng"
    await event.respond(
        f"🎛 <b>Bảng điều khiển Auto Send</b>\nTrạng thái hiện tại: {status_text}\nSố vòng đã chạy: {round_count}",
        parse_mode="html",
        buttons=get_control_buttons(),
    )


@bot_client.on(events.CallbackQuery(func=lambda e: e.sender_id == ADMIN_ID))
async def callback_handler(event):
    global is_running
    data = event.data

    if data == b"pause":
        is_running = False
        await event.answer("Đã tạm dừng hệ thống!", alert=False)
        await event.edit(
            "⏸ <b>Hệ thống đã TẠM DỪNG</b>\nBấm nút bên dưới để chạy lại.",
            parse_mode="html",
            buttons=get_control_buttons(),
        )
    elif data == b"resume":
        is_running = True
        await event.answer("Đã tiếp tục chạy!", alert=False)
        await event.edit(
            "▶️ <b>Hệ thống đã TIẾP TỤC CHẠY</b>",
            parse_mode="html",
            buttons=get_control_buttons(),
        )
    elif data == b"status":
        status_text = "🟢 Đang chạy" if is_running else "🔴 Đang tạm dừng"
        await event.answer(f"Trạng thái: {status_text} (Vòng #{round_count})", alert=True)


async def auto_send_loop():
    global round_count
    me = await user_client.get_me()
    await notify_admin(
        f"🟢 <b>Hệ thống đã khởi động</b>\nTài khoản: {me.first_name} (@{me.username})\n"
        f"⏱ Chu kỳ: luân phiên mỗi nhóm cách nhau 5 phút\n🌙 Giờ nghỉ: 00:00 - 07:00 (giờ VN)"
    )

    group_idx = 0

    while True:
        await wait_if_paused_or_quiet()

        round_count += 1
        group = groups[group_idx]
        next_group = groups[(group_idx + 1) % len(groups)]

        try:
            text = f"{random.choice(captions)} {random.choice(end_icons)}"
            await user_client.send_file(group, image_url, caption=text)
            await notify_admin(
                f"📤 <b>Lần #{round_count}</b>: Đã gửi thành công tới @{group}\n"
                f"⏳ Chờ 5 phút để gửi @{next_group}...",
                with_buttons=True,
            )
        except FloodWaitError as e:
            await notify_admin(
                f"⚠️ <b>FloodWait</b> tại @{group}: Phải chờ {e.seconds} giây.",
                with_buttons=False,
            )
            await asyncio.sleep(e.seconds)
        except Exception as e:
            await notify_admin(
                f"❌ <b>Lần #{round_count}</b> lỗi tại @{group}: {e}\n"
                f"⏳ Chờ 5 phút để thử nhóm @{next_group}...",
                with_buttons=True,
            )

        group_idx = (group_idx + 1) % len(groups)
        await sleep_responsive(SEND_INTERVAL_SECONDS)


async def start_health_server():
    """Web server siêu nhẹ đáp ứng health-check & giữ Render Free không bị ngủ."""
    port = int(os.getenv("PORT", "10000"))

    async def handle_client(reader: asyncio.StreamReader, writer: asyncio.StreamWriter):
        try:
            await reader.read(1024)
            writer.write(
                b"HTTP/1.1 200 OK\r\n"
                b"Content-Type: text/plain; charset=utf-8\r\n"
                b"Content-Length: 2\r\n"
                b"Connection: close\r\n\r\n"
                b"OK"
            )
            await writer.drain()
        except Exception:
            pass
        finally:
            writer.close()

    server = await asyncio.start_server(handle_client, "0.0.0.0", port)
    print(f"🌐 Health server đang lắng nghe tại cổng {port}", flush=True)
    async with server:
        await server.serve_forever()


async def main():
    await user_client.start()
    await bot_client.start(bot_token=BOT_TOKEN)
    await asyncio.gather(
        start_health_server(),
        auto_send_loop(),
        bot_client.run_until_disconnected(),
    )


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("Đã dừng thủ công.")
