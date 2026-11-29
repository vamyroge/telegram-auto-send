import asyncio
import os
import random
from datetime import datetime

from dotenv import load_dotenv
from telethon import Button, TelegramClient, events
from telethon.errors import FloodWaitError
from telethon.sessions import StringSession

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
    "Bên mình sẵn nguồn acc TikTok live, clone và TikTok Shop sạch cho anh em chạy số lượng, giá tối ưu. Link bot ở bio để xem bảng giá và lên đơn tự động nhé.",
    "Cần tìm nguồn acc TikTok live ổn định, clone cứng hay TikTok Shop gắn giỏ hàng? Anh em ghé link bot ở bio tham khảo chi tiết nha.",
    "Chuyên cung cấp tài khoản TikTok bật live, clone tương tác tốt và TikTok Shop uy tín, bảo hành rõ ràng. Mình có để sẵn link bot ở bio cho mọi người check kho.",
    "Kho bên mình luôn sẵn TikTok live, acc clone nuôi lâu và TikTok Shop đủ follow, giao nhanh 24/7. Anh em cần lấy hàng cứ bấm vào link bot ở bio nhé.",
    "Anh em đang thiếu acc TikTok live, clone sạch hay TikTok Shop bán hàng có thể đặt trực tiếp qua link bot ở bio, hệ thống xử lý tự động rất tiện.",
    "Nhận cấp sỉ và lẻ tài nguyên TikTok (live, clone, shop) chất lượng cho cá nhân và team. Chi tiết tồn kho với giá mình cập nhật hết trong link bot ở bio ạ.",
    "Nay bên mình mới về thêm lô acc TikTok live, clone và TikTok Shop cực mượt, tỷ lệ trust cao. Mọi người vào link bot ở bio để test thử nhé.",
    "Hỗ trợ đầy đủ tài nguyên TikTok từ acc live, clone đến TikTok Shop chuẩn để anh em triển khai ngay. Cần gấp cứ mở link bot ở bio đặt cho nhanh nha.",
    "Đang muốn đẩy mạnh TikTok Shop hay cần thêm acc live, clone ổn định để scale team? Bên mình có đủ ở link bot ở bio, anh em vào xem nhé.",
    "Cung cấp tài nguyên TikTok (live, clone, shop) giá mềm, có hỗ trợ hướng dẫn cho người mới. Mọi người xem thông tin và tạo đơn tại link bot ở bio giúp mình.",
    "Team nào cần nguồn acc TikTok live, clone với TikTok Shop ổn định lâu dài thì lưu lại nhé, toàn bộ hàng sẵn và chính sách bảo hành đều có trong link bot ở bio.",
    "Giao dịch nhanh gọn, minh bạch cho anh em làm TikTok live, clone, TikTok Shop. Cần lấy số lượng bao nhiêu mọi người cứ check trực tiếp qua link bot ở bio là có liền.",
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
    now = datetime.now().strftime("%H:%M:%S %d/%m")
    msg = f"[{now}] {text}"
    print(msg, flush=True)
    try:
        buttons = get_control_buttons() if with_buttons else None
        await bot_client.send_message(ADMIN_ID, msg, parse_mode="html", buttons=buttons)
    except Exception as e:
        print(f"[Lỗi gửi thông báo Bot]: {e}", flush=True)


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
    await notify_admin(f"🟢 <b>Hệ thống đã khởi động</b>\nTài khoản: {me.first_name} (@{me.username})")

    while True:
        if not is_running:
            await asyncio.sleep(2)
            continue

        round_count += 1
        success_groups = []
        failed_groups = []

        for group in groups:
            while not is_running:
                await asyncio.sleep(2)

            try:
                text = random.choice(captions)
                await user_client.send_file(group, image_url, caption=text)
                success_groups.append(f"@{group}")
            except FloodWaitError as e:
                await notify_admin(
                    f"⚠️ <b>FloodWait</b> tại @{group}: Phải chờ {e.seconds} giây.",
                    with_buttons=False,
                )
                await asyncio.sleep(e.seconds)
                failed_groups.append(f"@{group} (FloodWait)")
            except Exception as e:
                failed_groups.append(f"@{group} ({e})")

            # Nghỉ nhẹ giữa 2 nhóm (15 - 30 giây)
            await asyncio.sleep(random.randint(15, 30))

        report = f"📊 <b>Báo cáo vòng #{round_count}</b>\n"
        report += f"✅ Thành công: {', '.join(success_groups) if success_groups else 'Không có'}\n"
        if failed_groups:
            report += f"❌ Lỗi: {', '.join(failed_groups)}\n"
        report += "⏳ Chờ 15 phút cho vòng tiếp theo..."
        await notify_admin(report, with_buttons=True)

        # Chia nhỏ thời gian chờ 15 phút (900s) để phản hồi nhanh nếu bấm dừng
        for _ in range(450):
            while not is_running:
                await asyncio.sleep(2)
            await asyncio.sleep(2)


async def main():
    await user_client.start()
    await bot_client.start(bot_token=BOT_TOKEN)
    await asyncio.gather(
        auto_send_loop(),
        bot_client.run_until_disconnected(),
    )


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("Đã dừng thủ công.")
