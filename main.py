import asyncio
import html
import os
import random
from datetime import datetime, timedelta, timezone

from dotenv import load_dotenv
from telethon import Button, TelegramClient, events
from telethon.errors import FloodWaitError
from telethon.sessions import StringSession

# Múi giờ Việt Nam (UTC+7) để tính khung giờ chính xác khi chạy trên server nước ngoài
VN_TZ = timezone(timedelta(hours=7))
MIN_INTERVAL_SECONDS = 30 * 60  # Tối thiểu 30 phút giữa mỗi lần gửi
MAX_INTERVAL_SECONDS = 45 * 60  # Tối đa 45 phút giữa mỗi lần gửi

# Các khung giờ hoạt động theo giờ Việt Nam: (giờ_bắt_đầu, phút_bắt_đầu, giờ_kết_thúc, phút_kết_thúc)
# Hỗ trợ cả khung giờ qua nửa đêm (ví dụ 23:30 - 01:30)
ACTIVE_WINDOWS = [
    (8, 30, 9, 30),    # Đầu sáng: 08:30 - 09:30
    (11, 30, 13, 30),  # Nghỉ trưa: 11:30 - 13:30
    (20, 0, 22, 30),   # Buổi tối: 20:00 - 22:30
    (23, 30, 1, 30),   # Cú đêm: 23:30 - 01:30 (qua nửa đêm)
]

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

# Danh sách 15 mẫu nội dung bám sát bảng giá V4 & kho tồn thực tế (Live PC/OBS • Kênh Bio/Aff • Xả Kho Cổ Hotmail • Tut • NEW10)
captions = [
    # --- Nhóm 1: Live Studio PC/OBS & Mobile (Giá V4: 19k • 29k • 39k • VIP 1K+ 119k) ---
    "Cần acc vào Live PC/OBS & Mobile ngay không cần cày 1K FL? Bên e sẵn đủ tầng: bản giá mềm 19k (chạy đa luồng/OBS), bản Hotmail gốc 29k và bản Cổ 22–23 Hotmail gốc chỉ 39k. Khách mới nhập mã NEW10 giảm thêm -10% — link bot ở bio check kho 24/7 ạ.",
    "Ae chạy Live PC/OBS, live game hay phát lại đỡ mất công cày 1K FL ghé kho bên e nhé: Live PC/OBS mở sẵn từ 19k, bản Cổ 3–4 năm Hotmail gốc giữ kênh chính chỉ 39k (sỉ sớm từ 3 acc giảm tới -20%). Lên đơn tự động qua link bot ở bio.",
    "Sẵn hơn 70 acc TikTok mở sẵn Live Studio PC/OBS + Mobile (có cả mã VIP 1K+ Cổ 22–23 trắng kênh chỉ 119k gắn Bio & Live). Giao full Cookie + OTP 1 chạm, sỉ sớm từ 2–3 acc + nạp ví tặng tới +8% — ae bấm link bot ở bio xem bảng giá nha.",
    "Đang tìm nguồn acc Live PC/OBS ổn định cho team chạy số lượng? Bên e sẵn kho từ 19k/acc, sỉ tự động -5% (≥3) tới -20% (≥20), nạp ví tặng thêm +3% đến +8%, nhận acc sau 5 giây tại link bot ở bio.",
    "Không cần đợi đủ 1.000 follow vẫn lên Live PC/OBS bình thường — bên e sẵn từ 19k (OBS đa luồng) tới 29k–39k (Hotmail OAuth2 gốc, BH 72h). Khách mới nhận ngay mã NEW10 (-10% đơn đầu) trực tiếp tại link bot ở bio.",
    # --- Nhóm 2: Kênh Follow Bio/Aff 1K+ (59k–69k) & Kênh Sát 1K (15k) ---
    "Sẵn kênh TikTok 1K+ FL thật (sẵn video, tym thật & tặng sẵn quyền Live) gắn Link Bio / làm Affiliate ngay chỉ 69k (sỉ sớm từ 2 acc). Có thêm bản 1K+ Live PC/OBS chỉ 59k — check kho tại link bot ở bio nhé.",
    "Mẹo cho ae làm Affiliate & kéo Bio số lượng: thay vì mua thẳng kênh 1K, kho e đang sẵn gần 30 kênh cổ 733–963 FL (Hotmail gốc) chỉ 15k/acc — kéo nhẹ là đủ 1K tiết kiệm hơn 75%! Kênh 1K+ sẵn Live cũng có ở link bot ở bio.",
    "Cần kênh TikTok đủ 1K+ FL gắn Link Bio, kéo traffic Affiliate ngay không phải chờ? Bên e sẵn cả bản 1K+ Live PC/OBS (59k) lẫn bản tương tác cao (69k), trắng SĐT, OTP 1 chạm + BH 72h. Xem kho tự động ở link bot tại bio.",
    "Kho e sẵn đủ dải kênh: Cổ 105–475 FL (8k) • Kênh 733–963 FL sát 1K (15k) • Kênh 1K+ Live PC/OBS (59k) • Kênh 1K+ FL Bio/Aff (69k). Giảm sỉ tự động sớm từ 2–3 acc, khách mới nhận mã NEW10 (-10%) tại link bot ở bio ạ.",
    # --- Nhóm 3: Xả Kho 230+ Acc Cổ Hotmail & Seeding (Sỉ -40% còn 1,8k–2,4k!) ---
    "Xả kho gần 200 acc TikTok cổ 3–8 năm (2018–2023), ~80% Hotmail OAuth2 gốc — chạy reup, seeding, kéo traffic hay nuôi tool cực bền chỉ 4k/acc • Sỉ tự động -10% (≥5) / -20% (≥10) / -30% (≥25) / -40% (≥50 chỉ còn 2.400đ/acc, đặt tới 200 acc/đơn)! Link bot ở bio nhé ae.",
    "Ae tìm dàn acc cổ Hotmail giá sập sàn chạy tool/reup/seeding lưu ngay: Acc Cổ 2018–2023 chỉ 4k lẻ (sỉ 50 còn 2,4k/acc) • Acc VN 24–26 sẵn 0–97 FL chỉ 3k lẻ (sỉ 50 còn 1,8k/acc). Đặt tự động tối đa 200 acc/đơn tại link bot ở bio.",
    "Ae nuôi kênh chính, chạy Ads hay sợ nick mới dễ 0 view thì lấy Phôi Cổ 22–23 Hotmail gốc chỉ 8k/acc (sỉ tới -40%). Cần xả số lượng lớn reup/seeding có mã Cổ 3–8 năm chỉ từ 2,4k/acc — check kho tại link bot ở bio.",
    # --- Nhóm 4: Tổng Kho • VIP • Thưởng Nạp Ví +8% • Tut Google AI Pro 18Th ---
    "Tổng kho tài nguyên TikTok tự động 24/7 (Giá mới): Live PC/OBS từ 19k • Kênh sát 1K 15k • Kênh 1K+ Bio/Aff từ 59k • Xả kho Acc cổ Hotmail chỉ từ 2,4k. Khách mới bấm nhận mã NEW10 (-10% đơn đầu) ngay trên bot ở bio ạ.",
    "Ưu đãi mới cho ae chạy dàn & mua quen tại kho e: Hạng thành viên tự động giảm -3% / -5% / -8% mọi đơn + Thưởng nạp ví tự động +3% (≥200k) / +5% (≥500k) / +8% (≥1tr) + Web Check Live VIP miễn phí. Link bot ở bio nhé ae.",
    "Ngoài kho acc TikTok tự động 24/7 (Live PC 19k, Kênh 1K 59k, Cổ Hotmail từ 2,4k), bên e còn sẵn 📘 Tut Lên Google AI Pro 18 Tháng (Pay 0đ) giá mở bán chỉ 69k — tự động giao file hướng dẫn 24/7 + hỗ trợ 1-1 Admin. Ae xem tại link bot ở bio ạ.",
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


def format_window(window: tuple[int, int, int, int]) -> str:
    sh, sm, eh, em = window
    return f"{sh:02d}:{sm:02d}–{eh:02d}:{em:02d}"


def format_active_windows() -> str:
    return ", ".join(format_window(w) for w in ACTIVE_WINDOWS)


def is_active_hours(now: datetime | None = None) -> bool:
    """Kiểm tra thời điểm hiện tại (giờ VN) có nằm trong một trong các khung giờ hoạt động không."""
    current = now or datetime.now(VN_TZ)
    now_min = current.hour * 60 + current.minute
    for sh, sm, eh, em in ACTIVE_WINDOWS:
        start_min = sh * 60 + sm
        end_min = eh * 60 + em
        if start_min < end_min:
            if start_min <= now_min < end_min:
                return True
        else:
            # Khung giờ qua nửa đêm (ví dụ 23:30 - 01:30)
            if now_min >= start_min or now_min < end_min:
                return True
    return False


def get_next_window_label(now: datetime | None = None) -> str:
    """Trả về chuỗi khung giờ hoạt động kế tiếp gần nhất theo giờ VN."""
    current = now or datetime.now(VN_TZ)
    now_min = current.hour * 60 + current.minute
    next_window = min(
        ACTIVE_WINDOWS,
        key=lambda w: ((w[0] * 60 + w[1]) - now_min) % (24 * 60) or (24 * 60),
    )
    return format_window(next_window)


def get_status_text() -> str:
    if not is_running:
        return "🔴 Đang tạm dừng"
    if not is_active_hours():
        return f"🌙 Ngoài khung giờ (kế tiếp: {get_next_window_label()})"
    return "🟢 Đang chạy"


async def wait_if_paused_or_quiet() -> bool:
    """Chờ nếu đang tạm dừng hoặc đang ngoài khung giờ hoạt động (giờ VN).
    Trả về True nếu đã chờ qua khoảng ngoài khung giờ.
    """
    notified_quiet = False
    while not is_running or not is_active_hours():
        if is_running and not is_active_hours() and not notified_quiet:
            next_window = get_next_window_label()
            await notify_admin(
                f"🌙 <b>Đang ngoài khung giờ hoạt động</b>\n"
                f"Bot tạm nghỉ đến khung tiếp theo: <b>{next_window}</b> (giờ VN).",
                with_buttons=True,
            )
            notified_quiet = True
        await asyncio.sleep(2)
    return notified_quiet


async def sleep_responsive(seconds: int):
    """Ngủ theo từng bước 2 giây để phản hồi nhanh khi bấm Tạm dừng hoặc hết khung giờ."""
    remaining = max(1, seconds)
    while remaining > 0:
        if await wait_if_paused_or_quiet():
            # Vừa kết thúc khoảng nghỉ giữa các khung giờ -> gửi ngay khi sang khung mới
            return
        chunk = min(2, remaining)
        await asyncio.sleep(chunk)
        remaining -= chunk


def format_duration(seconds: int) -> str:
    minutes, rem_seconds = divmod(seconds, 60)
    if rem_seconds == 0:
        return f"{minutes} phút"
    return f"{minutes} phút {rem_seconds} giây"


@bot_client.on(events.NewMessage(pattern=r"^/start$", from_users=ADMIN_ID))
async def start_handler(event):
    await event.respond(
        f"🎛 <b>Bảng điều khiển Auto Send</b>\n"
        f"Trạng thái hiện tại: {get_status_text()}\n"
        f"🕒 Khung giờ chạy (VN): {format_active_windows()}\n"
        f"Số vòng đã chạy: {round_count}",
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
        await event.answer(f"Trạng thái: {get_status_text()} (Vòng #{round_count})", alert=True)


async def auto_send_loop():
    global round_count
    me = await user_client.get_me()
    safe_name = html.escape(str(me.first_name or ""))
    safe_user = html.escape(str(me.username or ""))
    await notify_admin(
        f"🟢 <b>Hệ thống đã khởi động</b>\nTài khoản: {safe_name} (@{safe_user})\n"
        f"⏱ Chu kỳ: luân phiên mỗi nhóm cách nhau ngẫu nhiên 30–45 phút\n"
        f"🕒 Khung giờ chạy (VN): {format_active_windows()}"
    )

    group_idx = 0
    last_caption_idx = -1

    while True:
        await wait_if_paused_or_quiet()

        round_count += 1
        group = groups[group_idx]
        next_group = groups[(group_idx + 1) % len(groups)]
        wait_seconds = random.randint(MIN_INTERVAL_SECONDS, MAX_INTERVAL_SECONDS)
        wait_label = format_duration(wait_seconds)

        try:
            choices = [i for i in range(len(captions)) if i != last_caption_idx] or [0]
            cap_idx = random.choice(choices)
            last_caption_idx = cap_idx
            text = f"{captions[cap_idx]} {random.choice(end_icons)}"
            await user_client.send_file(group, image_url, caption=text)
            await notify_admin(
                f"📤 <b>Lần #{round_count}</b>: Đã gửi thành công tới @{html.escape(group)}\n"
                f"⏳ Chờ {wait_label} để gửi @{html.escape(next_group)}...",
                with_buttons=True,
            )
        except FloodWaitError as e:
            await notify_admin(
                f"⚠️ <b>FloodWait</b> tại @{html.escape(group)}: Phải chờ {e.seconds} giây.",
                with_buttons=False,
            )
            await asyncio.sleep(e.seconds)
        except Exception as e:
            safe_err = html.escape(str(e)[:400])
            await notify_admin(
                f"❌ <b>Lần #{round_count}</b> lỗi tại @{html.escape(group)}: {safe_err}\n"
                f"⏳ Chờ {wait_label} để thử nhóm @{html.escape(next_group)}...",
                with_buttons=True,
            )

        group_idx = (group_idx + 1) % len(groups)
        await sleep_responsive(wait_seconds)


async def start_health_server():
    """Web server siêu nhẹ đáp ứng health-check & giữ Render Free không bị ngủ."""
    port = int(os.getenv("PORT", "10000"))
    sem = asyncio.Semaphore(32)

    async def handle_client(reader: asyncio.StreamReader, writer: asyncio.StreamWriter):
        async with sem:
            try:
                await asyncio.wait_for(reader.read(1024), timeout=3.0)
                writer.write(
                    b"HTTP/1.1 200 OK\r\n"
                    b"Content-Type: text/plain; charset=utf-8\r\n"
                    b"Content-Length: 2\r\n"
                    b"Connection: close\r\n\r\n"
                    b"OK"
                )
                await asyncio.wait_for(writer.drain(), timeout=3.0)
            except Exception:
                pass
            finally:
                try:
                    writer.close()
                    await writer.wait_closed()
                except Exception:
                    pass

    server = await asyncio.start_server(handle_client, "0.0.0.0", port)
    print(f"🌐 Health server đang lắng nghe tại cổng {port}", flush=True)
    async with server:
        await server.serve_forever()


async def main():
    await user_client.connect()
    if not await user_client.is_user_authorized():
        raise RuntimeError("TG_SESSION không hợp lệ hoặc đã hết hạn — không hỗ trợ đăng nhập tương tác trong container.")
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
