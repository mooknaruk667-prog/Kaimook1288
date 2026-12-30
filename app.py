import streamlit as st
import pandas as pd
import base64
from weasyprint import HTML
import io, re, os, urllib.request
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.font_manager as fm

# ต้องเป็นคำสั่งแรกสุดของ Streamlit เสมอ
st.set_page_config(page_title="ระบบ Report ข้อมูลจิตเวช", page_icon="🌿", layout="wide")

PROTO = "https" + "://"
SHEET_ID = "1dtpMxycg0en1_zdtsQreeLohqOVEqNyZyxCI26O5Zlc"
SHEET_URL = f"{PROTO}docs.google.com/spreadsheets/d/{SHEET_ID}/export?format=csv"

FONT_REG_URLS = [
    f"{PROTO}raw.githubusercontent.com/google/fonts/main/ofl/sarabun/Sarabun-Regular.ttf",
    f"{PROTO}github.com/google/fonts/raw/main/ofl/sarabun/Sarabun-Regular.ttf",
]
FONT_BOLD_URLS = [
    f"{PROTO}raw.githubusercontent.com/google/fonts/main/ofl/sarabun/Sarabun-Bold.ttf",
    f"{PROTO}github.com/google/fonts/raw/main/ofl/sarabun/Sarabun-Bold.ttf",
]

ID_RED = "15P_z1gObqnm29vn-afAJ4JeMRQ4Y-IZw"
ID_ORG = "1Vkl3jyY4W9h3Mv_l17xlWmbNw1A4p4-P"
ID_YEL = "1YlAPW2PBMUbkuRt0unWjJTolQ9aAp48Y"
ID_GRN = "1Wu3vMN2idLhA5fWlY4ZsGZ64Uf_c-f-B"
ID_LOGO = "1KYrHcRg6dvs2h0nfDf7ZxpzWpLnCqnjY"

def _find_system_thai_font():
    keys = ("sarabun", "notosansthai", "garuda", "loma", "waree", "tlwg")
    for root in ("/usr/share/fonts", "/usr/local/share/fonts"):
        if not os.path.isdir(root):
            continue
        for dirpath, _, filenames in os.walk(root):
            for fn in filenames:
                low = fn.lower()
                if low.endswith((".ttf", ".otf")) and any(k in low for k in keys):
                    return os.path.join(dirpath, fn)
    return None

def _fetch_font(filename, urls):
    if os.path.exists(filename) and os.path.getsize(filename) > 20000:
        with open(filename, "rb") as f:
            if f.read(4) in (b"\x00\x01\x00\x00", b"OTTO", b"true"):
                return filename
        try: os.remove(filename)
        except Exception: pass
    for u in urls:
        try:
            req = urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=15) as resp:
                data = resp.read()
            if len(data) > 20000 and data[:4] in (b"\x00\x01\x00\x00", b"OTTO", b"true"):
                with open(filename, "wb") as f:
                    f.write(data)
                return filename
        except Exception:
            continue
    return None

@st.cache_resource
def init_fonts():
    reg = _fetch_font("Sarabun-Regular.ttf", FONT_REG_URLS)
    bold = _fetch_font("Sarabun-Bold.ttf", FONT_BOLD_URLS)
    if not reg:
        reg = _find_system_thai_font()
    if not bold:
        bold = reg
    for p in (reg, bold):
        if p and os.path.exists(p):
            try: fm.fontManager.addfont(p)
            except Exception: pass
    return reg, bold

REG_PATH, BOLD_PATH = init_fonts()
if REG_PATH:
    try:
        THAI_FONT_NAME = fm.FontProperties(fname=REG_PATH).get_name()
        plt.rcParams["font.family"] = "sans-serif"
        plt.rcParams["font.sans-serif"] = [THAI_FONT_NAME, "DejaVu Sans"]
    except Exception:
        THAI_FONT_NAME = "sans-serif"
else:
    THAI_FONT_NAME = "sans-serif"

plt.rcParams["axes.unicode_minus"] = False
plt.switch_backend("Agg")

def fp(size=9, bold=False):
    p = BOLD_PATH if (bold and BOLD_PATH) else REG_PATH
    if p:
        return fm.FontProperties(fname=p, size=size)
    return fm.FontProperties(size=size, weight="bold" if bold else "normal")

def get_gid(val):
    s = str(val).strip()
    if not s or s.lower() == "nan": return None
    m = re.search(r"(?:/d/|id=)([a-zA-Z0-9_-]+)", s)
    return m.group(1) if m else None

def clean_series(s):
    vals = s.dropna().astype(str).str.strip()
    return vals[(vals != "") & (vals.str.lower() != "nan") & (vals != "-")]

def get_age_counts(d):
    if "ช่วง" in d.columns:
        c = clean_series(d["ช่วง"])
        if len(c) > 0:
            return c.value_counts()
    if "อายุ" in d.columns:
        nums = pd.to_numeric(d["อายุ"], errors="coerce").dropna()
        if len(nums) > 0:
            bins = [0, 19, 29, 39, 49, 59, 200]
            labels = ["ต่ำกว่า 20 ปี", "20-29 ปี", "30-39 ปี", "40-49 ปี", "50-59 ปี", "60 ปีขึ้นไป"]
            return pd.cut(nums, bins=bins, labels=labels).value_counts(sort=False)
    return pd.Series(dtype=int)

def draw_hbar(counts, title, bar_color, top_n=10, sort_desc=True, fig_w=5.2, row_h=0.38):
    st.markdown(f"**{title}**")
    counts = counts[counts > 0]
    if len(counts) == 0:
        st.info("ไม่มีข้อมูลในส่วนนี้")
        return
    total = int(counts.sum())
    top_c = counts.head(top_n)[::-1] if sort_desc else counts[::-1]
    fig, ax = plt.subplots(figsize=(fig_w, max(2.1, len(top_c) * row_h)))
    fig.patch.set_alpha(0.0)
    ax.set_facecolor("none")
    bars = ax.barh(top_c.index.astype(str), top_c.values, color=bar_color, height=0.62)
    max_v = max(top_c.values) if len(top_c) > 0 else 1
    ax.set_xlim(0, max_v * 1.35)
    for bar, val in zip(bars, top_c.values):
        pct = (val / total * 100) if total > 0 else 0
        ax.text(
            val + max_v * 0.02,
            bar.get_y() + bar.get_height() / 2,
            f"{int(val)} ({pct:.1f}%)",
            va="center",
            color="#1e293b",
            fontproperties=fp(8.5, True),
        )
    for lbl in ax.get_yticklabels():
        lbl.set_fontproperties(fp(8.5, False))
        lbl.set_color("#334155")
    for lbl in ax.get_xticklabels():
        lbl.set_fontproperties(fp(8, False))
        lbl.set_color("#64748b")
    for sp in ["top", "right"]: ax.spines[sp].set_visible(False)
    for sp in ["left", "bottom"]: ax.spines[sp].set_color("#cbd5e1")
    plt.tight_layout()
    st.pyplot(fig, use_container_width=True)
    plt.close(fig)

def mask_pdpa(df_in):
    d = df_in.copy()
    if "ชื่อ-สกุล" in d.columns:
        d["ชื่อ-สกุล"] = [f"ผู้ป่วยรายที่ {i+1}" for i in range(len(d))]
    hide_cols = ["คำนำหน้า", "ชื่อเล่น-ฉายา", "เลขที่บัตรประชาชน", "วัน/เดือน/ปี เกิด", "ที่อยู่หลังพันโทษ", "ญาติที่สามารถติดต่อได้", "เบอร์โทรศัพท์ญาติ", "รูป"]
    for c in hide_cols:
        if c in d.columns: d[c] = "*** (ซ่อนข้อมูล) ***"
    return d

@st.cache_data(ttl=300)
def build_excel(export_df, export_cols):
    import openpyxl
    from openpyxl.utils import get_column_letter
    from PIL import Image as PILImage
    buf = io.BytesIO()
    with pd.ExcelWriter(buf, engine="openpyxl") as writer:
        export_df.to_excel(writer, index=False, sheet_name="ข้อมูลผู้ป่วย")
        if "หน้า" in export_cols:
            ws = writer.sheets["ข้อมูลผู้ป่วย"]
            c_idx = export_cols.index("หน้า") + 1
            c_let = get_column_letter(c_idx)
            ws.column_dimensions[c_let].width = 15
            for r_idx, url in enumerate(export_df["หน้า"], start=2):
                ws.row_dimensions[r_idx].height = 65
                ws.cell(row=r_idx, column=c_idx).value = ""
                gid = get_gid(url)
                if gid:
                    try:
                        req = urllib.request.Request(f"{PROTO}drive.google.com/uc?id={gid}", headers={"User-Agent": "Mozilla/5.0"})
                        with urllib.request.urlopen(req) as resp:
                            im = PILImage.open(io.BytesIO(resp.read()))
                            im.thumbnail((80, 80))
                            ib = io.BytesIO()
                            im.save(ib, format="PNG")
                            ib.seek(0)
                            xl_im = openpyxl.drawing.image.Image(ib)
                            xl_im.anchor = f"{c_let}{r_idx}"
                            ws.add_image(xl_im)
                    except Exception:
                        ws.cell(row=r_idx, column=c_idx).value = "โหลดรูปไม่ได้"
    return buf.getvalue()

st.markdown("<style>.stApp{background-color:#F8FAFC;} h1{color:#0284c7;font-family:'Sarabun',sans-serif;} [data-testid='stMetric']{background:#fff;border-radius:16px;padding:20px;border:1px solid #e2e8f0;border-left:6px solid #0ea5e9;}</style>", unsafe_allow_html=True)

st.title("🌿 ระบบ Report ข้อมูลจิตเวช")
st.caption("ระบบจัดการข้อมูล แดชบอร์ดวิเคราะห์สถิติ และส่งออกรายงานอัตโนมัติ (PDF / Excel)")

@st.cache_data(ttl=60, show_spinner="⏳ กำลังซิงค์ข้อมูลจาก Google Sheet...")
def load_data(url):
    try:
        r = pd.read_csv(url, on_bad_lines="skip")
        r.columns = r.columns.astype(str).str.strip().str.replace("\u200b", "")
        if "ชื่อ-สกุล" not in r.columns and "สถานะ" not in r.columns:
            for i in range(min(10, len(r))):
                vals = [str(v).strip() for v in r.iloc[i].values]
                if "ชื่อ-สกุล" in vals or "สถานะ" in vals:
                    r.columns = vals
                    r = r.iloc[i+1:].reset_index(drop=True)
                    break
        return r
    except Exception as e:
        st.error(f"เกิดข้อผิดพลาดในการดึงข้อมูล: {e}")
        return None

df = load_data(SHEET_URL)

if df is not None:
    df.columns = df.columns.astype(str).str.strip().str.replace("\u200b", "")
    if "นัดแพทย์" in df.columns and "นัด" not in df.columns:
        df.rename(columns={"นัดแพทย์": "นัด"}, inplace=True)
    for col in ["ชื่อ-สกุล", "เพศ", "สถานะ", "Dx", "อาการปัจจุบัน", "หน้า", "ห้อง", "แพทย์", "นัด", "อายุ", "ช่วง", "อ.", "คดี"]:
        if col not in df.columns: df[col] = ""

    t_col = "คอลัมน์ 1" if "คอลัมน์ 1" in df.columns else ("วันที่" if "วันที่" in df.columns else df.columns[0])
    df[t_col] = df[t_col].astype(str).str.strip()

    u_dates = ["ทั้งหมด"] + sorted(list(set(clean_series(df[t_col]).unique())))
    u_docs = ["ทั้งหมด"] + sorted(list(set(clean_series(df["แพทย์"]).unique())))
    u_stat = ["ทั้งหมด"] + sorted(list(set(clean_series(df["สถานะ"]).unique())))
    u_cols = ["ทั้งหมด", "🔴 แดง", "🟠 ส้ม", "🟡 เหลือง", "🟢 เขียว", "⚪ ไม่มีข้อมูล"]

    fc1, fc2, fc3, fc4 = st.columns(4)
    sel_dates = fc1.multiselect("📅 เลือกวันที่:", u_dates, default=["ทั้งหมด"])
    sel_docs = fc2.multiselect("🩺 เลือกแพทย์:", u_docs, default=["ทั้งหมด"])
    sel_stat = fc3.multiselect("📌 เลือกสถานะผู้ป่วย:", u_stat, default=["ทั้งหมด"])
    sel_cols = fc4.multiselect("🎨 เลือกระดับสี:", u_cols, default=["ทั้งหมด"])

    if not (sel_dates and sel_docs and sel_stat and sel_cols):
        st.warning("⚠️ กรุณาเลือกตัวกรองอย่างน้อย 1 รายการในแต่ละช่อง")
    else:
        fdf = df.copy()
        if "ทั้งหมด" not in sel_dates: fdf = fdf[fdf[t_col].isin(sel_dates)]
        if "ทั้งหมด" not in sel_docs: fdf = fdf[fdf["แพทย์"].astype(str).str.strip().isin(sel_docs)]
        if "ทั้งหมด" not in sel_stat: fdf = fdf[fdf["สถานะ"].astype(str).str.strip().isin(sel_stat)]
        if "ทั้งหมด" not in sel_cols:
            fc = fdf["หน้า"].fillna("").astype(str)
            m = pd.Series(False, index=fdf.index)
            if "🔴 แดง" in sel_cols: m |= fc.str.contains(ID_RED)
            if "🟠 ส้ม" in sel_cols: m |= fc.str.contains(ID_ORG)
            if "🟡 เหลือง" in sel_cols: m |= fc.str.contains(ID_YEL)
            if "🟢 เขียว" in sel_cols: m |= fc.str.contains(ID_GRN)
            if "⚪ ไม่มีข้อมูล" in sel_cols:
                m |= ~(fc.str.contains(ID_RED) | fc.str.contains(ID_ORG) | fc.str.contains(ID_YEL) | fc.str.contains(ID_GRN))
            fdf = fdf[m]

        if len(fdf) > 0:
            fdf["นัด"] = fdf["นัด"].fillna("")
            fdf = fdf.sort_values(by="นัด").reset_index(drop=True)
            st.markdown("---")

            # ==========================================
            # 📊 KPI Cards & สัดส่วนเพศ
            # ==========================================
            tot_p = len(fdf)
            new_p = len(fdf[fdf["สถานะ"].astype(str).str.strip() == "รายใหม่"])
            red_p = sum(fdf["หน้า"].fillna("").astype(str).str.contains(ID_RED, na=False))
            fdf["เพศ"] = fdf["เพศ"].astype(str).str.strip()
            m_cnt = len(fdf[fdf["เพศ"] == "ชาย"])
            f_cnt = len(fdf[fdf["เพศ"] == "หญิง"])

            dc1, dc2, dc3, dc4 = st.columns([1, 1.2, 1.2, 1.5])
            dc1.metric("👥 ผู้ป่วยทั้งหมด", f"{tot_p} ราย")
            dc2.metric("🆕 ผู้ป่วยรายใหม่", f"{new_p} ราย ({(new_p/tot_p*100):.1f}%)")
            dc3.metric("🚨 เคสเฝ้าระวัง (แดง)", f"{red_p} ราย ({(red_p/tot_p*100):.1f}%)")
            with dc4:
                st.caption("🚻 สัดส่วนเพศ (Gender)")
                if m_cnt + f_cnt > 0:
                    fig_d, ax_d = plt.subplots(figsize=(2.5, 1.5))
                    fig_d.patch.set_alpha(0.0)
                    sz, lb, cl = [], [], []
                    if m_cnt > 0: sz.append(m_cnt); lb.append("ชาย"); cl.append("#38bdf8")
                    if f_cnt > 0: sz.append(f_cnt); lb.append("หญิง"); cl.append("#f472b6")
                    _, txts, atxts = ax_d.pie(
                        sz, labels=lb,
                        autopct=lambda p: f"{int(round(p*sum(sz)/100))}\n({p:.1f}%)",
                        colors=cl, startangle=90,
                        textprops={"fontproperties": fp(8.5, True)},
                    )
                    for t in txts: t.set_color("#334155")
                    for at in atxts: at.set_color("#ffffff")
                    ax_d.axis("equal")
                    st.pyplot(fig_d)
                    plt.close(fig_d)

            # ==========================================
            # 📈 แดชบอร์ดวิเคราะห์ข้อมูลเชิงลึก
            # ==========================================
            with st.expander("📊 แดชบอร์ดวิเคราะห์ข้อมูลเชิงลึก (การวินิจฉัย / ช่วงอายุ / ระดับสี / อำเภอ / คดี)", expanded=True):
                g1, g2 = st.columns(2)
                with g1:
                    dx_s = clean_series(fdf["Dx"]).value_counts()
                    draw_hbar(dx_s, "🩺 การวินิจฉัยโรค (Dx) 10 อันดับแรก", "#0ea5e9", top_n=10)
                with g2:
                    st.markdown("**🚦 สัดส่วนระดับสีความเสี่ยง**")
                    l_dash = {"แดง": 0, "ส้ม": 0, "เหลือง": 0, "เขียว": 0, "ไม่มีข้อมูล": 0}
                    for fu in fdf["หน้า"]:
                        fs = str(fu)
                        if ID_RED in fs: l_dash["แดง"] += 1
                        elif ID_ORG in fs: l_dash["ส้ม"] += 1
                        elif ID_YEL in fs: l_dash["เหลือง"] += 1
                        elif ID_GRN in fs: l_dash["เขียว"] += 1
                        else: l_dash["ไม่มีข้อมูล"] += 1
                    act_d = {k: v for k, v in l_dash.items() if v > 0}
                    if act_d:
                        fig_l, ax_l = plt.subplots(figsize=(4.2, 2.8))
                        fig_l.patch.set_alpha(0.0)
                        cmap_d = {"แดง": "#F44336", "ส้ม": "#FF9800", "เหลือง": "#FACC15", "เขียว": "#4CAF50", "ไม่มีข้อมูล": "#9E9E9E"}
                        tot_d = sum(act_d.values())
                        ax_l.pie(
                            act_d.values(),
                            labels=list(act_d.keys()),
                            autopct=lambda p: f"{int(round(p*tot_d/100))} ({p:.1f}%)",
                            startangle=90,
                            colors=[cmap_d[k] for k in act_d.keys()],
                            textprops={"fontproperties": fp(9, True)},
                        )
                        ax_l.axis("equal")
                        st.pyplot(fig_l)
                        plt.close(fig_l)
                    else:
                        st.info("ไม่มีข้อมูลระดับสี")

                g3, g4 = st.columns(2)
                with g3:
                    age_s = get_age_counts(fdf)
                    draw_hbar(age_s, "🎂 สัดส่วนตามช่วงอายุ", "#14b8a6", top_n=10, sort_desc=False)
                with g4:
                    case_s = clean_series(fdf["คดี"]).value_counts()
                    draw_hbar(case_s, "⚖️ ประเภทคดี 10 อันดับแรก", "#8b5cf6", top_n=10)

                # ย่อขนาดกราฟอำเภอให้อยู่ในกรอบ 1 คอลัมน์และกระชับความสูง เห็นครบทั้ง 10 อันดับในจอเดียว
                g5, _ = st.columns(2)
                with g5:
                    dist_s = clean_series(fdf["อ."]).value_counts()
                    draw_hbar(dist_s, "📍 10 อันดับอำเภอที่อยู่อาศัย (อ.)", "#f59e0b", top_n=10, fig_w=5.0, row_h=0.30)

            st.markdown("---")
            pc1, pc2 = st.columns(2)
            show_table = pc1.toggle("👁️ แสดงตารางข้อมูลผู้ป่วยบนหน้าจอ", value=False)
            mask_pii = pc2.toggle("🔒 ปิดบังชื่อและข้อมูลส่วนบุคคล (PDPA Mode)", value=False)
            wdf = mask_pdpa(fdf) if mask_pii else fdf.copy()

            def thumb_url(u):
                gid = get_gid(u)
                return f"{PROTO}drive.google.com/thumbnail?id={gid}&sz=w100" if gid else ""

            def style_rows(sub):
                st_df = pd.DataFrame("", index=sub.index, columns=sub.columns)
                if "นัด" in sub.columns:
                    v_d = [d for d in sub["นัด"].unique() if str(d).strip() != "" and str(d).lower() != "nan"]
                    pal = ["#E0F2F1", "#FFF9C4", "#F3E5F5", "#E3F2FD", "#FBE9E7"]
                    cmap = {d: pal[i % len(pal)] for i, d in enumerate(v_d)}
                    for idx, r in sub.iterrows():
                        if r.get("นัด", "") in cmap:
                            st_df.loc[idx, "นัด"] = f"background-color: {cmap[r['นัด']]}; font-weight: 600;"
                if "หน้า" in sub.columns:
                    rm = sub["หน้า"].fillna("").astype(str).str.contains(ID_RED, na=False)
                    for col in st_df.columns: st_df.loc[rm, col] = "background-color: #FCE4EC; color: #b91c1c;"
                return st_df

            tab_pdf, tab_excel = st.tabs(["📄 Telepsychiatry Report", "📊 รายงานทั่วไป (Excel)"])

            with tab_pdf:
                prob_txt = st.text_area("✍️ บันทึกปัญหา / อุปสรรค (ถ้ามี):")
                sugg_txt = st.text_area("💡 ข้อเสนอแนะ (ถ้ามี):")
                p_cols = [c for c in ["ชื่อ-สกุล", "สถานะ", "Dx", "อาการปัจจุบัน", "หน้า", "นัด", "ห้อง", "แพทย์"] if c in wdf.columns]
                edited_df = wdf.copy()

                if show_table:
                    st.markdown("**📋 Preview ข้อมูล (ดับเบิลคลิกแก้ไขในตารางได้):**")
                    p_disp = wdf[p_cols].copy().fillna("")
                    if "หน้า" in p_disp.columns: p_disp["หน้า"] = p_disp["หน้า"].apply(thumb_url)
                    pdf_cfg = {"หน้า": st.column_config.ImageColumn("ระดับ (รูปภาพ)"), "นัด": st.column_config.TextColumn("นัดครั้งถัดไป")}
                    ed_pdf = st.data_editor(p_disp.style.apply(style_rows, axis=None), use_container_width=True, hide_index=True, column_order=p_cols, key="pdf_ed", column_config=pdf_cfg)
                    for c in p_cols:
                        if c in ed_pdf.columns: edited_df[c] = ed_pdf[c]
                else:
                    st.info("🔒 ซ่อนตารางรายชื่อผู้ป่วยอยู่ (โหมดนำเสนอที่ประชุม) — กดปุ่มสร้างรายงาน PDF ด้านล่างได้ตามปกติ")

                if st.button("🚀 สร้างรายงาน PDF", type="primary", key="btn_pdf"):
                    with st.status("⏳ กำลังสร้างรายงาน PDF...", expanded=True) as status:
                        st.markdown("1️⃣ **กำลังจัดรูปแบบตารางและวาดกราฟ...**")
                        rows_html = []
                        for rn, (_, r) in enumerate(edited_df.iterrows(), start=1):
                            gid = get_gid(r.get("หน้า", ""))
                            im_t = f"<img src='{PROTO}drive.google.com/uc?id={gid}' style='width:26px;height:26px;object-fit:cover;border-radius:4px;'/>" if gid else "-"
                            rows_html.append(f"<tr><td style='text-align:center;'>{rn}</td><td style='font-weight:bold;'>{str(r.get('ชื่อ-สกุล','')).replace('nan','')}</td><td>{str(r.get('สถานะ','')).replace('nan','')}</td><td>{str(r.get('Dx','')).replace('nan','')}</td><td>{str(r.get('อาการปัจจุบัน','')).replace('nan','')}</td><td style='text-align:center;'>{im_t}</td><td style='color:#0369a1;'>{str(r.get('นัด','')).replace('nan','')}</td><td style='text-align:center;'>{str(r.get('ห้อง','')).replace('nan','')}</td><td>{str(r.get('แพทย์','')).replace('nan','')}</td></tr>")

                        st_s = edited_df["สถานะ"].astype(str).str.strip()
                        gd_s = edited_df["เพศ"].astype(str).str.strip()
                        oc, nc, nrc = edited_df[st_s == "รายเก่า"], edited_df[st_s == "รายใหม่"], edited_df[st_s == "ใกล้พ้นโทษ"]
                        om, of = len(oc[gd_s.loc[oc.index] == "ชาย"]), len(oc[gd_s.loc[oc.index] == "หญิง"])
                        nm, nf = len(nc[gd_s.loc[nc.index] == "ชาย"]), len(nc[gd_s.loc[nc.index] == "หญิง"])
                        nrm, nrf = len(nrc[gd_s.loc[nrc.index] == "ชาย"]), len(nrc[gd_s.loc[nrc.index] == "หญิง"])

                        v_dx = {k: v for k, v in edited_df["Dx"].value_counts().items() if str(k).strip() != "" and str(k).lower() != "nan"}
                        if v_dx:
                            fig1, ax1 = plt.subplots(figsize=(2.6, 2.6))
                            lb1 = [f"{k} ({v})" for k, v in v_dx.items()]
                            ax1.pie(v_dx.values(), labels=lb1, startangle=90, colors=plt.cm.tab20.colors, textprops={"fontproperties": fp(7.5, False)})
                            ax1.axis("equal")
                            b1 = io.BytesIO()
                            plt.savefig(b1, format="png", bbox_inches="tight", transparent=True, dpi=120)
                            c_dx_tag = f"<img src='data:image/png;base64,{base64.b64encode(b1.getvalue()).decode()}' style='width:100%;max-width:160px;display:block;margin:auto;'/>"
                            plt.close(fig1)
                        else:
                            c_dx_tag = "<p style='font-size:9pt;'>ไม่มีข้อมูล Dx</p>"

                        l_cnt = {"แดง": 0, "ส้ม": 0, "เหลือง": 0, "เขียว": 0, "เทา": 0}
                        for fu in edited_df["หน้า"]:
                            fs = str(fu)
                            if ID_RED in fs: l_cnt["แดง"] += 1
                            elif ID_ORG in fs: l_cnt["ส้ม"] += 1
                            elif ID_YEL in fs: l_cnt["เหลือง"] += 1
                            elif ID_GRN in fs: l_cnt["เขียว"] += 1
                            else: l_cnt["เทา"] += 1
                        a_lvl = {k: v for k, v in l_cnt.items() if v > 0}
                        if a_lvl:
                            fig2, ax2 = plt.subplots(figsize=(2.2, 2.2))
                            cmap2 = {"แดง": "#F44336", "ส้ม": "#FF9800", "เหลือง": "#FACC15", "เขียว": "#4CAF50", "เทา": "#9E9E9E"}
                            tot_l = sum(a_lvl.values())
                            ax2.pie(a_lvl.values(), autopct=lambda p: f"{int(round(p*tot_l/100))} ({p:.1f}%)", startangle=90, colors=[cmap2[k] for k in a_lvl.keys()], textprops={"fontproperties": fp(8, True)})
                            ax2.axis("equal")
                            b2 = io.BytesIO()
                            plt.savefig(b2, format="png", bbox_inches="tight", transparent=True, dpi=120)
                            c_lvl_tag = f"<img src='data:image/png;base64,{base64.b64encode(b2.getvalue()).decode()}' style='width:100%;max-width:130px;display:block;margin:auto;'/>"
                            plt.close(fig2)
                        else:
                            c_lvl_tag = "<p style='font-size:9pt;'>ไม่มีข้อมูล</p>"

                        t_txt = "รายงาน Tele psychiatry" if "ทั้งหมด" in sel_dates else f"รายงาน Tele psychiatry วันที่ {', '.join(sel_dates)}"
                        btm = ""
                        if prob_txt.strip(): btm += f"<div style='background:#fef2f2;border-left:5px solid #ef4444;padding:10px;margin-top:12px;'><b style='color:#b91c1c;font-size:10pt;'>ปัญหา / อุปสรรค</b><p style='margin:0;font-size:9pt;white-space:pre-line;'>{prob_txt}</p></div>"
                        if sugg_txt.strip(): btm += f"<div style='background:#f0fdf4;border-left:5px solid #22c55e;padding:10px;margin-top:12px;'><b style='color:#15803d;font-size:10pt;'>ข้อเสนอแนะ</b><p style='margin:0;font-size:9pt;white-space:pre-line;'>{sugg_txt}</p></div>"

                        html_str = "".join([
                            f"<!DOCTYPE html><html lang='th'><head><meta charset='UTF-8'><link href='{PROTO}fonts.googleapis.com/css2?family=Sarabun:wght@400;600;700&display=swap' rel='stylesheet'>",
                            "<style>@page{size:A4 portrait;margin:10mm;} body{font-family:'Sarabun',sans-serif;font-size:10pt;color:#334155;} .ht{width:100%;border-bottom:2px solid #cbd5e1;margin-bottom:15px;} .sb{background:#f8fafc;border:1px solid #e2e8f0;border-radius:8px;padding:10px;width:33.3%;vertical-align:top;} .dt{width:100%;border-collapse:collapse;margin-top:10px;font-size:9pt;} .dt th,.dt td{padding:5px 4px;border-bottom:1px solid #e2e8f0;} .dt th{background:#1e293b;color:#fff;text-align:center;}</style></head><body>",
                            f"<table class='ht'><tr><td style='width:130px;text-align:center;'><img src='{PROTO}drive.google.com/uc?id={ID_LOGO}' style='width:50px;'><p style='font-size:8pt;font-weight:bold;margin:0;'>สถานพยาบาลเรือนจำ<br>จังหวัดบุรีรัมย์</p></td><td style='text-align:center;'><h1 style='font-size:12pt;margin:0;'>{t_txt}</h1></td><td style='width:130px;'></td></tr></table>",
                            f"<table style='width:100%;border-collapse:separate;border-spacing:6px 0;margin-bottom:15px;table-layout:fixed;'><tr><td class='sb'><b>สรุปสถานะผู้ป่วย</b><p style='font-size:9pt;margin:5px 0 0 0;'>รายเก่า: {len(oc)} ราย (ช {om}, ญ {of})<br>รายใหม่: {len(nc)} ราย (ช {nm}, ญ {nf})<br>ใกล้พ้นโทษ: {len(nrc)} ราย (ช {nrm}, ญ {nrf})</p></td><td class='sb' style='text-align:center;'><b>สรุปการวินิจฉัยโรค</b>{c_dx_tag}</td><td class='sb' style='text-align:center;'><b>สรุปเคสตามระดับสี</b>{c_lvl_tag}</td></tr></table>",
                            f"<table class='dt'><thead><tr><th style='width:4%;'>ที่</th><th style='width:15%;'>ชื่อ-สกุล</th><th style='width:7%;'>สถานะ</th><th style='width:8%;'>Dx</th><th style='width:27%;'>อาการปัจจุบัน</th><th style='width:6%;'>ระดับ</th><th style='width:11%;'>นัดครั้งถัดไป</th><th style='width:10%;'>ห้อง</th><th style='width:12%;'>แพทย์</th></tr></thead><tbody>{''.join(rows_html)}</tbody></table>",
                            btm,
                            "<div style='margin-top:25px;page-break-inside:avoid;'><p style='font-size:10pt;'>เรียน ผู้บัญชาการเรือนจำฯ<br>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;- เพื่อโปรดทราบ</p><br><div style='display:inline-block;text-align:center;'><p style='margin:0;font-size:9pt;'>(นางสาวเดือนนภา เบี้ยชาติไทย)<br>นักจิตวิทยาปฏิบัติการ</p></div></div></body></html>"
                        ])
                        pdf_bytes = HTML(string=html_str).write_pdf()
                        status.update(label="✅ สร้างไฟล์ PDF เสร็จสมบูรณ์!", state="complete", expanded=False)

                    f_date = "All_Dates" if "ทั้งหมด" in sel_dates else "_".join([d.replace("/", "-") for d in sel_dates])
                    st.download_button("📥 ดาวน์โหลดไฟล์ PDF", data=pdf_bytes, file_name=f"Telepsychiatry_report_{f_date}.pdf", mime="application/pdf")

            with tab_excel:
                all_c = wdf.columns.tolist()
                def_c = [c for c in ["ชื่อ-สกุล", "เพศ", "สถานะ", "Dx", "อาการปัจจุบัน", "หน้า", "ห้อง", "แพทย์", "นัด"] if c in all_c]
                sel_ex_cols = st.multiselect("📌 เลือกคอลัมน์ที่จะส่งออก:", all_c, default=def_c if def_c else all_c)
                if sel_ex_cols:
                    edited_ex_df = wdf[sel_ex_cols].copy().fillna("")
                    if show_table:
                        prev_ex = edited_ex_df.copy()
                        if "หน้า" in prev_ex.columns: prev_ex["หน้า"] = prev_ex["หน้า"].apply(thumb_url)
                        ex_cfg = {"หน้า": st.column_config.ImageColumn("ระดับ (รูปภาพ)")} if "หน้า" in prev_ex.columns else {}
                        edited_ex_df = st.data_editor(prev_ex.style.apply(style_rows, axis=None), use_container_width=True, hide_index=True, key="ex_ed", column_config=ex_cfg)
                    else:
                        st.info("🔒 ซ่อนตารางรายชื่อผู้ป่วยอยู่ (โหมดนำเสนอที่ประชุม) — กดปุ่มสร้างรายงาน Excel ด้านล่างได้ตามปกติ")

                    if st.button("🚀 สร้างรายงาน Excel", type="primary", key="btn_ex"):
                        with st.status("⏳ กำลังสร้างไฟล์ Excel...", expanded=True) as status:
                            ex_fin = edited_ex_df.copy()
                            if "ลำดับ" in ex_fin.columns: ex_fin = ex_fin.drop(columns=["ลำดับ"])
                            ex_fin.insert(0, "ลำดับ", range(1, len(ex_fin) + 1))
                            c_fin = ["ลำดับ"] + [c for c in sel_ex_cols if c != "ลำดับ"]
                            ex_bytes = build_excel(ex_fin, c_fin)
                            status.update(label="✅ เตรียมไฟล์ Excel สำเร็จ!", state="complete", expanded=False)
                        f_date = "All_Dates" if "ทั้งหมด" in sel_dates else "_".join([d.replace("/", "-") for d in sel_dates])
                        st.download_button("📥 ดาวน์โหลดไฟล์ Excel", data=ex_bytes, file_name=f"Psychiatry_report_{f_date}.xlsx", mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", type="primary")
        else:
            st.warning("ไม่พบข้อมูลผู้ป่วยในเงื่อนไขที่เลือก")
# === สิ้นสุดโค้ด (วางครบสมบูรณ์) ===
