"""Languages: English, Chinese (Simplified) and Malay.

The Chinese and Malay are written as natural, localised copy (报修 / 工单, aduan / Dalam Tindakan),
not word-for-word translations of the English.

How it works
- The visitor's choice is kept in a "lang" cookie (set by /lang/<code>). Without one, the browser's
  Accept-Language decides, and English is the default.
- Templates call t("English text"). The English text is the key, so English pages look exactly as
  before and a missing translation simply shows English.
- Data stays in English: categories and statuses are stored and sent in English and only shown translated.

To add or fix a translation, edit TEXT below: "English": ("中文", "Bahasa Melayu").
"""
from datetime import timedelta

from flask import g, redirect, request, url_for
from markupsafe import escape

from . import config

# code: (name in its own language, short label, HTML lang tag, Intl locale)
LANGS = {
    "en": ("English", "EN", "en", "en-MY"),
    "zh": ("中文", "中文", "zh-Hans", "zh-Hans-MY"),
    "ms": ("Bahasa Melayu", "BM", "ms", "ms-MY"),
}
DEFAULT = "en"
_COL = {"zh": 0, "ms": 1}

TEXT = {
    'Skip to Main Content': (
        '跳至主要内容',
        'Langkau ke kandungan utama'),
    'Main': (
        '主导航',
        'Navigasi utama'),
    'Reports': (
        '工单',
        'Aduan'),
    'Switch to Dark Theme': (
        '切换为深色模式',
        'Tukar ke mod gelap'),
    'Switch to Light Theme': (
        '切换为浅色模式',
        'Tukar ke mod cerah'),
    'Sign Out': (
        '退出',
        'Log Keluar'),
    'How It Works': (
        '报修流程',
        'Proses Aduan'),
    'Staff Sign In': (
        '员工登录',
        'Log Masuk Kakitangan'),
    'Report a Fault': (
        '立即报修',
        'Buat Aduan'),
    'Language': (
        '语言',
        'Bahasa'),
    'Report a broken light, air conditioner or other campus fault with a photo, and follow it until it is fixed.': (
        '校园设施坏了？拍张照片即可在线报修，随时查看维修进度。',
        'Ada kemudahan kampus yang rosak? Hantar aduan bersama foto dan semak status pembaikannya pada bila-bila masa.'),
    'Report a campus fault with a photo and follow it until it’s fixed.': (
        '拍照报修，维修进度一目了然。',
        'Hantar aduan bersama foto dan pantau statusnya hingga selesai.'),
    'Students': (
        '学生',
        'Pelajar'),
    'Maintenance': (
        '维修部门',
        'Penyelenggaraan'),
    'Reports Dashboard': (
        '工单后台',
        'Papan Pemuka Aduan'),
    'CSC3074 Cloud Computing project, 2026': (
        'CSC3074 云计算课程项目，2026',
        'Projek kursus CSC3074 Pengkomputeran Awan, 2026'),
    'Campus photographs by Cmglee and T88288 via Wikimedia Commons, CC BY-SA': (
        '校园照片由 Cmglee 与 T88288 拍摄，来源 Wikimedia Commons，采用 CC BY-SA 授权',
        'Foto kampus oleh Cmglee dan T88288 melalui Wikimedia Commons, berlesen CC BY-SA'),
    'The newer Sunway University building seen from the campus grounds': (
        '从校园草坪望向双威大学新校舍',
        'Bangunan baharu Universiti Sunway dilihat dari kawasan kampus'),
    'The original Sunway University building and its front drive': (
        '双威大学旧校舍及前方车道',
        'Bangunan asal Universiti Sunway dan laluan masuk utamanya'),
    'Sunway University Hall': (
        '双威大学礼堂',
        'Dewan Universiti Sunway'),
    'Report a maintenance issue': (
        '在线报修',
        'Aduan kerosakan'),
    'Report submitted': (
        '报修已提交',
        'Aduan dihantar'),
    'Not found': (
        '页面不存在',
        'Halaman tidak ditemui'),
    'Something went wrong': (
        '系统出错了',
        'Berlaku ralat'),
    'The server could not finish your request. Please try again in a moment.': (
        '服务器暂时无法处理你的请求，请稍后再试。',
        'Pelayan tidak dapat memproses permintaan anda buat masa ini. Sila cuba sebentar lagi.'),
    'Form expired': (
        '页面已过期',
        'Borang tamat tempoh'),
    'This form has expired. Go back, reload the page and try again.': (
        '此页面已过期，请返回并刷新后重试。',
        'Borang ini sudah tamat tempoh. Sila kembali, muat semula halaman dan cuba lagi.'),
    'Staff sign in': (
        '员工登录',
        'Log masuk kakitangan'),
    'Maintenance dashboard': (
        '维修工单后台',
        'Papan pemuka penyelenggaraan'),
    'Invalid status': (
        '状态无效',
        'Status tidak sah'),
    'Choose Open, In Progress or Resolved.': (
        '请选择“待处理”“处理中”或“已完成”。',
        'Sila pilih Baharu, Dalam Tindakan atau Selesai.'),
    'Report #{id}': (
        '工单 #{id}',
        'Aduan #{id}'),
    'Write where the problem is, for example Block C, level 2, Room 204.': (
        '请填写故障位置，例如：C 座 2 楼 204 室。',
        'Sila nyatakan lokasi kerosakan, contohnya Blok C, Aras 2, Bilik 204.'),
    'Keep the location under 150 characters.': (
        '位置不能超过 150 个字符。',
        'Lokasi tidak boleh melebihi 150 aksara.'),
    'Pick what needs fixing, or choose Other.': (
        '请选择故障类型；如不确定，请选“其他”。',
        'Sila pilih jenis kerosakan, atau pilih Lain-lain.'),
    'Describe the problem, for example what you see and when it started.': (
        '请描述故障情况，例如看到了什么、从何时开始。',
        'Sila terangkan masalah, contohnya apa yang berlaku dan bila ia bermula.'),
    'Keep the description under 2,000 characters.': (
        '描述不能超过 2,000 个字符。',
        'Butiran tidak boleh melebihi 2,000 aksara.'),
    'Add a photo of the problem.': (
        '请上传一张故障照片。',
        'Sila muat naik foto kerosakan.'),
    'Choose a photo of 5 MB or less.': (
        '照片大小不能超过 5 MB。',
        'Saiz foto tidak boleh melebihi 5 MB.'),
    'Choose a JPEG or PNG photo.': (
        '请上传 JPEG 或 PNG 格式的照片。',
        'Sila muat naik foto dalam format JPEG atau PNG.'),
    'Wrong username or password.': (
        '用户名或密码不正确。',
        'Nama pengguna atau kata laluan tidak betul.'),
    'Open': (
        '待处理',
        'Baharu'),
    'In Progress': (
        '处理中',
        'Dalam Tindakan'),
    'Resolved': (
        '已完成',
        'Selesai'),
    'Lighting': (
        '照明',
        'Pencahayaan'),
    'Air conditioning': (
        '空调',
        'Penghawa dingin'),
    'Plumbing': (
        '水管',
        'Paip'),
    'Electrical': (
        '电力',
        'Elektrik'),
    'Furniture': (
        '家具',
        'Perabot'),
    'Cleanliness': (
        '清洁',
        'Kebersihan'),
    'Other': (
        '其他',
        'Lain-lain'),
    'Page sections': (
        '页面导航',
        'Navigasi halaman'),
    'Start': (
        '首页',
        'Mula'),
    'Report': (
        '报修',
        'Aduan'),
    'Track': (
        '进度',
        'Status'),
    'Why': (
        '优势',
        'Kelebihan'),
    'Sunway campus maintenance desk': (
        '双威校园设施报修平台',
        'Meja aduan kerosakan kampus Sunway'),
    'Report a Campus Fault.': (
        '设施故障，一键报修。',
        'Ada Kerosakan di Kampus?'),
    'Track It Until It’s': (
        '维修进度，',
        'Adukan dan Pantau Hingga'),
    'Fixed.': (
        '随时掌握。',
        'Selesai.'),
    'A flickering light, a leaking tap, an air conditioner that stopped cooling. Tell maintenance where it is, add a photo, and follow it on your own private link.': (
        '灯管闪烁、水龙头漏水、空调不制冷……告诉我们故障位置，附上一张照片，就能通过专属链接随时查看维修进度。',
        'Lampu berkelip, paip bocor atau penghawa dingin tidak sejuk? Nyatakan lokasinya, sertakan foto, dan semak status pembaikan melalui pautan peribadi anda.'),
    'See How It Works': (
        '了解报修流程',
        'Lihat Prosesnya'),
    'No account needed': (
        '无需注册',
        'Tanpa akaun'),
    'Photos for staff only': (
        '照片仅维修人员可见',
        'Foto untuk kakitangan sahaja'),
    'Private tracking link': (
        '专属进度链接',
        'Pautan status peribadi'),
    'Example of the maintenance dashboard: reports from around campus with their status, and a notice when a new one arrives.': (
        '维修后台示意图：显示校园各处的工单及状态，有新工单时会弹出通知。',
        'Contoh papan pemuka penyelenggaraan: aduan dari seluruh kampus beserta statusnya, dan notifikasi apabila aduan baharu diterima.'),
    'Maintenance desk': (
        '维修中心',
        'Meja Penyelenggaraan'),
    'Example data': (
        '示例数据',
        'Data contoh'),
    'All reports': (
        '全部工单',
        'Semua aduan'),
    'Resolved this week': (
        '本周已完成',
        'Selesai minggu ini'),
    'New report': (
        '新工单',
        'Aduan baharu'),
    'Marked In Progress': (
        '已开始处理',
        'Kini dalam tindakan'),
    'now': (
        '刚刚',
        'Baru'),
    '{n} min': (
        '{n} 分钟前',
        '{n} minit lalu'),
    'Illustration with example data': (
        '示意图（示例数据）',
        'Ilustrasi menggunakan data contoh'),
    'Pause Animations': (
        '暂停动画',
        'Hentikan Animasi'),
    'Play Animations': (
        '播放动画',
        'Mainkan Animasi'),
    'Report anything that’s broken on campus': (
        '校园内任何设施故障都可以报修',
        'Sebarang kerosakan di kampus boleh diadukan'),
    'Kinds of problem you can report': (
        '可报修的故障类型',
        'Jenis kerosakan yang boleh diadukan'),
    'Why It Works': (
        '平台优势',
        'Kelebihan'),
    'Tell Us What’s Broken': (
        '告诉我们哪里需要维修',
        'Apa yang Rosak?'),
    '4 short steps. Staff see your report the moment you send it.': (
        '只需 4 步。提交后，维修人员即可立即查看。',
        'Hanya 4 langkah. Kakitangan boleh melihat aduan anda sebaik sahaja ia dihantar.'),
    'Form progress': (
        '填写进度',
        'Kemajuan borang'),
    'Where Is It?': (
        '故障位置',
        'Lokasi'),
    'Building, floor, room': (
        '楼栋、楼层、房间',
        'Bangunan, aras, bilik'),
    'What Needs Fixing?': (
        '故障类型',
        'Jenis Kerosakan'),
    'Pick a kind of problem': (
        '选择最接近的类别',
        'Pilih kategori'),
    'Describe the Problem': (
        '问题描述',
        'Butiran Masalah'),
    'What you see': (
        '具体情况',
        'Apa yang berlaku'),
    'Add a Photo': (
        '上传照片',
        'Muat Naik Foto'),
    'JPEG or PNG, up to 5 MB': (
        'JPEG 或 PNG，不超过 5 MB',
        'JPEG atau PNG, maksimum 5 MB'),
    'Your photo is shown only to maintenance staff. Your tracking link is private to you.': (
        '照片仅维修人员可见，进度链接仅供你本人使用。',
        'Foto anda hanya boleh dilihat oleh kakitangan penyelenggaraan, dan pautan status adalah untuk anda sahaja.'),
    'Sending…': (
        '提交中…',
        'Menghantar…'),
    '{n} field needs a change before you can send this report.': (
        '还有 {n} 项需要修改，修改后即可提交。',
        '{n} ruangan perlu dibetulkan sebelum aduan boleh dihantar.'),
    '{n} fields need a change before you can send this report.': (
        '还有 {n} 项需要修改，修改后即可提交。',
        '{n} ruangan perlu dibetulkan sebelum aduan boleh dihantar.'),
    'Building, floor and room number, or the nearest landmark.': (
        '请填写楼栋、楼层和房号，或附近的明显地标。',
        'Nyatakan bangunan, aras dan nombor bilik, atau mercu tanda terdekat.'),
    'e.g. Block C, level 2, Room 204…': (
        '例如：C 座 2 楼 204 室…',
        'Contoh: Blok C, Aras 2, Bilik 204…'),
    'Pick the closest match. Not sure? Choose Other.': (
        '请选择最接近的一项；不确定时请选“其他”。',
        'Pilih kategori yang paling hampir. Tidak pasti? Pilih Lain-lain.'),
    'What you see, when it started, and whether it’s unsafe.': (
        '请说明故障现象、开始时间，以及是否存在安全隐患。',
        'Terangkan apa yang berlaku, bila ia bermula dan sama ada ia membahayakan.'),
    'e.g. The light at the back of the room flickers, then goes off…': (
        '例如：教室后排的灯一直闪烁，之后完全不亮了…',
        'Contoh: Lampu di bahagian belakang bilik berkelip, kemudian terus padam…'),
    'One clear photo helps staff find the fault and bring the right tools.': (
        '一张清晰的照片，能帮助维修人员快速定位问题，并准备合适的工具。',
        'Foto yang jelas membantu kakitangan mengenal pasti kerosakan dan membawa peralatan yang sesuai.'),
    'Choose a Photo or Drop It Here': (
        '选择照片，或拖放到此处',
        'Pilih Foto atau Seret ke Sini'),
    'Send Report': (
        '提交报修',
        'Hantar Aduan'),
    'Your photo is shown only to maintenance staff.': (
        '照片仅维修人员可见。',
        'Foto anda hanya boleh dilihat oleh kakitangan penyelenggaraan.'),
    'Follow It From Open to Fixed': (
        '从提交到修好，全程可查',
        'Pantau dari Awal hingga Selesai'),
    'Every report moves through 3 stages. Your private link shows each change as staff make it.': (
        '每张工单都会经历 3 个阶段。维修人员每次更新，你都能通过专属链接看到。',
        'Setiap aduan melalui 3 peringkat. Pautan peribadi anda memaparkan setiap kemas kini daripada kakitangan.'),
    'Report stages': (
        '工单阶段',
        'Peringkat aduan'),
    'Staff get your report': (
        '维修人员已收到',
        'Aduan diterima'),
    'Someone is on it': (
        '正在维修',
        'Sedang ditangani'),
    'Fixed & closed': (
        '已修好并结单',
        'Dibaiki & ditutup'),
    'It lands on the maintenance dashboard straight away, with your photo.': (
        '工单连同照片会立即出现在维修后台。',
        'Aduan anda bersama foto terus dipaparkan di papan pemuka penyelenggaraan.'),
    'Staff mark it In Progress when the repair starts, so you know it’s being handled.': (
        '维修开始后，状态会改为“处理中”，让你知道问题已有人跟进。',
        'Status ditukar kepada Dalam Tindakan sebaik sahaja kerja pembaikan bermula.'),
    'Once the work is done, staff mark it Resolved and your link shows it’s fixed.': (
        '完工后，状态会更新为“已完成”，你的链接也会同步显示。',
        'Setelah kerja siap, status ditukar kepada Selesai dan pautan anda turut memaparkannya.'),
    'Shown to every maintenance staff member': (
        '所有维修人员均可查看',
        'Boleh dilihat oleh semua kakitangan penyelenggaraan'),
    'Your photo opens full size for them': (
        '可查看原尺寸照片',
        'Foto boleh dibuka dalam saiz penuh'),
    'You get your private tracking link': (
        '你会获得专属进度链接',
        'Anda menerima pautan status peribadi'),
    'Updated from the staff dashboard': (
        '状态由维修后台更新',
        'Status dikemas kini melalui papan pemuka kakitangan'),
    'Your link shows the change on reload': (
        '刷新页面即可看到最新状态',
        'Muat semula halaman untuk melihat status terkini'),
    'No emails or app to install': (
        '无需邮件，也无需安装应用',
        'Tiada e-mel, tiada aplikasi perlu dipasang'),
    'The full history stays on your link': (
        '完整记录保留在链接中',
        'Rekod penuh kekal pada pautan anda'),
    'Something still wrong? Send a new report': (
        '问题仍未解决？可再次报修',
        'Masih bermasalah? Hantar aduan baharu'),
    'Every report is kept for the staff record': (
        '所有工单均会存档备查',
        'Semua aduan disimpan sebagai rekod'),
    'Sent just now': (
        '刚刚提交',
        'Baru dihantar'),
    'Changed 2 hours ago': (
        '2 小时前更新',
        'Dikemas kini 2 jam lalu'),
    'Resolved yesterday': (
        '昨天已完成',
        'Selesai semalam'),
    'Example tracking page showing {status}': (
        '进度页面示例：{status}',
        'Contoh halaman status: {status}'),
    'Example': (
        '示例',
        'Contoh'),
    'Small Details That Get Things Fixed Faster': (
        '细节周到，维修更快',
        'Mudah, Selamat dan Pantas'),
    'Made for Sunway University': (
        '专为双威大学打造',
        'Khas untuk Universiti Sunway'),
    'From lecture theatres to the library, every corner of campus in one place.': (
        '从讲堂到图书馆，校园每个角落的问题都能在这里报修。',
        'Dari dewan kuliah hingga perpustakaan, setiap sudut kampus dalam satu platform.'),
    'Privacy': (
        '隐私',
        'Privasi'),
    'Tracking': (
        '进度追踪',
        'Status'),
    'Staff': (
        '维修人员',
        'Kakitangan'),
    'No Account Needed': (
        '无需注册',
        'Tanpa Akaun'),
    'Report in under a minute from your phone. No sign-up, no password to remember.': (
        '用手机一分钟内即可完成报修，无需注册，也不用记密码。',
        'Hantar aduan dalam masa kurang seminit dari telefon anda, tanpa perlu mendaftar atau mengingati kata laluan.'),
    'Photos Stay Private': (
        '照片安全保密',
        'Foto Kekal Sulit'),
    'Only signed-in maintenance staff can open the photo you send.': (
        '只有已登录的维修人员才能查看你上传的照片。',
        'Hanya kakitangan penyelenggaraan yang log masuk boleh melihat foto anda.'),
    'Your Own Tracking Link': (
        '专属进度链接',
        'Pautan Status Peribadi'),
    'Each report gets a long random link that only you hold.': (
        '每张工单都会生成一条随机长链接，只有你知道。',
        'Setiap aduan mempunyai pautan rawak yang panjang, hanya diketahui oleh anda.'),
    'One Dashboard for Staff': (
        '统一维修后台',
        'Satu Papan Pemuka untuk Kakitangan'),
    'Every report, its photo and its status, filtered by Open, In Progress or Resolved.': (
        '所有工单、照片和状态集中管理，可按“待处理”“处理中”“已完成”筛选。',
        'Semua aduan, foto dan status di satu tempat, boleh ditapis mengikut Baharu, Dalam Tindakan atau Selesai.'),
    'Spotted Something Broken?': (
        '发现设施故障？',
        'Nampak Sesuatu yang Rosak?'),
    'Tell maintenance now. It takes 4 short steps and you can track it until it’s fixed.': (
        '现在就报修吧。只需 4 步，还能随时查看维修进度。',
        'Buat aduan sekarang. Hanya 4 langkah, dan anda boleh memantau statusnya hingga selesai.'),
    'Your Report Is In': (
        '报修已提交',
        'Aduan Anda Telah Diterima'),
    'Maintenance staff can see it now. Keep the link below to check on {location} later.': (
        '维修人员已收到你的工单。请保存下方链接，以便随时查看“{location}”的维修进度。',
        'Kakitangan penyelenggaraan telah menerima aduan anda. Simpan pautan di bawah untuk menyemak status pembaikan di {location}.'),
    'Your Private Tracking Link': (
        '你的专属进度链接',
        'Pautan Status Peribadi Anda'),
    'Anyone with this link can see the status of this report, so share it only with people you trust.': (
        '任何持有此链接的人都能查看该工单的状态，请只分享给你信任的人。',
        'Sesiapa yang mempunyai pautan ini boleh melihat status aduan, jadi kongsikan dengan orang yang anda percayai sahaja.'),
    'Tracking link': (
        '进度链接',
        'Pautan status'),
    'Copy Link': (
        '复制链接',
        'Salin Pautan'),
    'Link Copied': (
        '已复制',
        'Disalin'),
    'Tracking link copied to the clipboard.': (
        '进度链接已复制。',
        'Pautan status telah disalin.'),
    'Open Tracking Page': (
        '查看维修进度',
        'Semak Status'),
    'Report Another Fault': (
        '继续报修',
        'Buat Aduan Lain'),
    'What Happens Next': (
        '接下来',
        'Langkah Seterusnya'),
    'Staff mark it In Progress when the repair starts, then Resolved when it’s fixed. Your link shows each change.': (
        '维修开始后状态会变为“处理中”，修好后变为“已完成”，每次更新都会显示在你的链接中。',
        'Status akan ditukar kepada Dalam Tindakan apabila kerja bermula, dan Selesai apabila siap. Setiap kemas kini dipaparkan pada pautan anda.'),
    'Stages of your report': (
        '工单处理阶段',
        'Peringkat aduan anda'),
    'Progress': (
        '进度',
        'Kemajuan'),
    'Last changed {when}.': (
        '最近更新：{when}',
        'Kemas kini terakhir: {when}'),
    'Status Now': (
        '当前状态',
        'Status Semasa'),
    'Progress of this report': (
        '本工单进度',
        'Kemajuan aduan ini'),
    'Type of Problem': (
        '故障类型',
        'Jenis Kerosakan'),
    'Description': (
        '问题描述',
        'Butiran'),
    'Sent': (
        '提交时间',
        'Dihantar'),
    'Refresh Status': (
        '刷新状态',
        'Muat Semula'),
    'Error 404': (
        '错误 404',
        'Ralat 404'),
    'We Can’t Find That Page': (
        '页面不存在',
        'Halaman Tidak Ditemui'),
    'If you followed a tracking link, check that you copied all of it, then try again.': (
        '如果你是通过进度链接进入的，请确认链接已完整复制，然后再试一次。',
        'Jika anda menggunakan pautan status, pastikan pautan disalin sepenuhnya, kemudian cuba lagi.'),
    'Go to the Report Form': (
        '返回报修页面',
        'Ke Borang Aduan'),
    'Signing In…': (
        '登录中…',
        'Sedang log masuk…'),
    'Maintenance staff': (
        '维修人员',
        'Kakitangan penyelenggaraan'),
    'See every report and its photo, and move each one from Open to Resolved.': (
        '查看所有工单及照片，并将状态从“待处理”更新至“已完成”。',
        'Lihat semua aduan dan fotonya, serta kemas kini status dari Baharu hingga Selesai.'),
    'Username': (
        '用户名',
        'Nama Pengguna'),
    'Password': (
        '密码',
        'Kata Laluan'),
    'e.g. staff1…': (
        '例如 staff1…',
        'Contoh: staff1…'),
    'Sign In': (
        '登录',
        'Log Masuk'),
    'Not staff?': (
        '不是员工？',
        'Bukan kakitangan?'),
    'Report a fault instead': (
        '前往报修',
        'Buat aduan'),
    'Pick a card to filter the list.': (
        '点击卡片可筛选列表。',
        'Klik kad untuk menapis senarai.'),
    'Filter by status': (
        '按状态筛选',
        'Tapis mengikut status'),
    'All Reports': (
        '全部工单',
        'Semua Aduan'),
    'No Reports Yet': (
        '暂无工单',
        'Tiada Aduan Lagi'),
    'No {status} Reports Yet': (
        '暂无“{status}”工单',
        'Tiada Aduan {status} Lagi'),
    'New reports from students appear here as soon as they’re sent.': (
        '学生提交的新工单会即时显示在这里。',
        'Aduan baharu daripada pelajar akan dipaparkan di sini sebaik sahaja dihantar.'),
    'Show All Reports': (
        '查看全部工单',
        'Lihat Semua Aduan'),
    '{status} reports, newest first': (
        '“{status}”工单，按时间从新到旧排列',
        'Aduan {status}, terkini dahulu'),
    'All reports, newest first': (
        '全部工单，按时间从新到旧排列',
        'Semua aduan, terkini dahulu'),
    'ID': (
        '编号',
        'No.'),
    'Location': (
        '位置',
        'Lokasi'),
    'Kind': (
        '类型',
        'Kategori'),
    'Status': (
        '状态',
        'Status'),
    'Last Changed': (
        '最近更新',
        'Kemas Kini Terakhir'),
    'Changed': (
        '更新',
        'Dikemas kini'),
    'Status saved as {status}. The student’s tracking link shows it now.': (
        '状态已更新为“{status}”，学生的进度链接已同步显示。',
        'Status telah dikemas kini kepada {status}. Pautan status pelajar kini memaparkannya.'),
    'by {name}': (
        '（{name} 更新）',
        'oleh {name}'),
    'Change Status': (
        '更新状态',
        'Kemas Kini Status'),
    'Saving…': (
        '保存中…',
        'Menyimpan…'),
    'Save Status': (
        '保存',
        'Simpan'),
    'Open the full-size photo in a new tab': (
        '在新标签页中查看原图',
        'Buka foto saiz penuh dalam tab baharu'),
    'Photo of the fault at {location}': (
        '{location}的故障照片',
        'Foto kerosakan di {location}'),
    'Photo sent with the report. Opens full size in a new tab.': (
        '报修时上传的照片，点击可在新标签页查看原图。',
        'Foto yang dihantar bersama aduan. Klik untuk melihat saiz penuh dalam tab baharu.'),
    'No photo with this report.': (
        '该工单没有照片。',
        'Aduan ini tiada foto.'),
    'Dark theme on.': (
        '已切换为深色模式。',
        'Mod gelap diaktifkan.'),
    'Light theme on.': (
        '已切换为浅色模式。',
        'Mod cerah diaktifkan.'),
    'Animations paused.': (
        '动画已暂停。',
        'Animasi dihentikan.'),
    'Animations playing.': (
        '动画已恢复。',
        'Animasi disambung semula.'),
    'Photo chosen: {name}': (
        '已选择照片：{name}',
        'Foto dipilih: {name}'),
}

# Strings app.js needs, sent to the page as JSON.
JS_KEYS = ["Switch to Dark Theme", "Switch to Light Theme", "Dark theme on.", "Light theme on.",
           "Pause Animations", "Play Animations", "Animations paused.", "Animations playing.",
           "Photo chosen: {name}", "Copy Link", "Link Copied", "Tracking link copied to the clipboard."]


def current():
    return g.get("lang", DEFAULT)


def text(key, lang=None):
    """The plain translated string (English if there is no translation)."""
    lang = lang or current()
    if lang in _COL and key in TEXT:
        return TEXT[key][_COL[lang]]
    return key


def t(key, **values):
    """For templates: translated, HTML-escaped, with {placeholders} filled in (values are escaped too)."""
    s = escape(text(key).replace(" MB", "\u00a0MB"))
    return s.format(**values) if values else s


def init_app(app):
    # A global (not only page context) so imported macros such as _progress.html can translate too.
    app.jinja_env.globals["t"] = t

    @app.before_request
    def pick_language():
        lang = request.cookies.get("lang")
        if lang not in LANGS:
            lang = request.accept_languages.best_match(list(LANGS)) or DEFAULT
        g.lang = lang

    @app.after_request
    def language_headers(response):
        response.headers["Content-Language"] = LANGS[current()][2]
        response.vary.add("Cookie")
        response.vary.add("Accept-Language")
        return response

    @app.context_processor
    def language_context():
        lang = current()
        # Where the switcher sends you back to. After a POST (e.g. a form with errors) go to the form instead.
        back = request.full_path.rstrip("?") if request.method == "GET" else url_for("public.report_form")
        return {
            "lang": lang,
            "langs": LANGS,
            "html_lang": LANGS[lang][2],
            "intl_locale": LANGS[lang][3],
            "lang_back": back,
            "js_strings": {k: text(k) for k in JS_KEYS},
        }

    @app.get("/lang/<code>")
    def set_lang(code):
        """Saves the visitor's language for a year, then goes back to the page they were on (same site only)."""
        back = request.args.get("next", "/")
        if not back.startswith("/") or back.startswith("//") or "\\" in back:
            back = "/"
        response = redirect(back, code=303)
        if code in LANGS:
            response.set_cookie("lang", code, max_age=int(timedelta(days=365).total_seconds()),
                                httponly=True, samesite="Lax", secure=config.SECURE_COOKIES)
        return response
