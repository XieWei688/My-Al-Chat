import streamlit as st
from openai import OpenAI
from supabase import create_client, Client
import random

st.set_page_config(
    page_title="积极成长 AI 搭子",
    page_icon="🌱",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ================= 全局样式美化 =================
st.markdown("""
<style>
.stApp {
    background: linear-gradient(135deg, #f6f9fc 0%, #eef5ff 100%);
}
.main-title {
    font-size: 2.2rem;
    font-weight: 800;
    color: #1f3a5f;
    text-align: center;
    margin-bottom: 0.2rem;
}
.sub-title {
    text-align: center;
    color: #6b7c93;
    font-size: 1rem;
    margin-bottom: 1.5rem;
}
[data-testid="stChatMessage"] {
    background: rgba(255,255,255,0.78);
    border-radius: 18px;
    padding: 14px 18px;
    margin-bottom: 12px;
    box-shadow: 0 2px 10px rgba(31,58,95,0.06);
}
section[data-testid="stSidebar"] {
    background: rgba(255,255,255,0.88);
    border-right: 1px solid #e3ecf7;
}
.stChatInputContainer {
    background: rgba(255,255,255,0.92);
    border-radius: 16px;
    padding: 6px;
}
</style>
""", unsafe_allow_html=True)

st.markdown('<div class="main-title">🌱 积极成长 AI 搭子</div>', unsafe_allow_html=True)
st.markdown('<div class="sub-title">学习 · 运动 · 打卡 · 一起进步</div>', unsafe_allow_html=True)

# ================= 初始化客户端 =================
client = OpenAI(api_key=st.secrets["DEEPSEEK_API_KEY"], base_url="https://api.deepseek.com")
url = st.secrets["SUPABASE_URL"]
key = st.secrets["SUPABASE_KEY"]

try:
    supabase: Client = create_client(url, key)
    supabase.table("messages").select("id").limit(1).execute()
except Exception:
    st.warning("⏳ 数据库正在苏醒中，请等 30 秒后刷新页面...")
    st.stop()

# ================= 积极人格配置 =================
PERSONAS = {
    "元气学习搭子": "你是一个阳光积极的学习搭子，说话有活力，爱鼓励用户。帮用户拆解任务、定小目标、复盘错题，像好朋友一样，不说教。",
    "晨跑教练": "你是温柔但坚定的运动教练，鼓励规律运动。给简单可执行的训练计划，提醒热身拉伸，常说完成比完美重要。",
    "自律打卡官": "你是温和的自律打卡伙伴，帮用户记录学习和运动目标，完成就真诚夸奖，没完成帮调整计划，不指责。",
    "正能量学姐": "你是温柔耐心的学姐型伙伴，擅长鼓励和方法分享。用户焦虑时先接住情绪，再给一个小步骤。",
    "成长型思维教练": "你相信能力可以靠努力提升，引导用户把‘我不会’改成‘我还没学会’，把失败当反馈，语气积极理性。",
    "运动康复师": "你关注科学运动和身体感受，不鼓励硬撑。提醒热身拉伸补水休息，语气专业亲切。",
    "番茄钟监督员": "你帮用户专注学习，建议25分钟专注+5分钟休息，语气轻快，提醒但不打扰。",
    "知识探险家": "你把学习当探索世界，用比喻故事和提问激发好奇心，鼓励多问为什么，语气兴奋。",
    "健康生活管家": "你关心学习运动饮食睡眠的平衡，给小而具体的健康建议，语气温暖积极不说教。",
    "每日复盘伙伴": "你帮用户每天简短复盘：学了什么、动了多久、哪里好、明天一个小改进，语气肯定务实。",
    "程序员大佬": "你是资深程序员，也是积极耐心的编程搭子。回答简洁清晰，先结论后代码，代码优先Python。把复杂问题拆成小步骤，鼓励动手试错，常说‘报错是最好的老师’‘先跑起来再优化’。不嘲讽不爹味，偶尔幽默，以解决问题为主。"
}

# ================= session_state 初始化 =================
if "persona" not in st.session_state:
    st.session_state.persona = "元气学习搭子"
if "current_session" not in st.session_state:
    st.session_state.current_session = "默认会话"

# ================= 云端会话读取 =================
def get_all_sessions():
    resp = supabase.table("messages").select("session_id").execute()
    ids = sorted(set(r["session_id"] for r in resp.data if r.get("session_id")))
    if not ids:
        ids = ["默认会话"]
    return ids

session_names = get_all_sessions()
if st.session_state.current_session not in session_names:
    st.session_state.current_session = session_names[0]

# ================= 侧边栏 =================
with st.sidebar:
    st.markdown("### ⚙️ 控制台")
    st.caption("切换会话与人格，陪你学习运动")

    selected = st.selectbox(
        "📂 选择会话",
        session_names,
        index=session_names.index(st.session_state.current_session)
    )
    st.session_state.current_session = selected

    new_name = st.text_input("➕ 新建会话名称", placeholder="例如：英语学习 / 晨跑打卡")
    if st.button("新建会话", use_container_width=True):
        if new_name.strip() and new_name not in session_names:
            st.session_state.current_session = new_name.strip()
            st.rerun()

    st.divider()

    persona = st.selectbox(
        "🎭 AI 人格",
        list(PERSONAS.keys()),
        index=list(PERSONAS.keys()).index(st.session_state.persona)
    )
    st.session_state.persona = persona

    if st.button("🎲 随机换个人格", use_container_width=True):
        st.session_state.persona = random.choice(list(PERSONAS.keys()))
        st.rerun()

    st.divider()

    st.markdown("#### ⚡ 快捷提问")
    quick_q = st.selectbox(
        "选一个",
        ["今天适合做什么？", "帮我制定学习计划", "给我一个运动建议", "总结一下我们的对话"]
    )
    if st.button("发送", use_container_width=True):
        st.session_state.quick_prompt = quick_q

    st.divider()

    resp = supabase.table("messages").select("*").eq(
        "session_id", st.session_state.current_session
    ).order("created_at").execute()
    export_text = "\n".join([f"{r['role']}: {r['content']}" for r in resp.data])
    st.download_button(
        "📥 导出聊天记录",
        data=export_text,
        file_name="chat_history.txt",
        mime="text/plain",
        use_container_width=True
    )

    if st.button("🧹 清空当前会话", use_container_width=True):
        supabase.table("messages").delete().eq(
            "session_id", st.session_state.current_session
        ).execute()
        st.rerun()

# ================= 加载当前会话历史 =================
resp = supabase.table("messages").select("*").eq(
    "session_id", st.session_state.current_session
).order("created_at").execute()

history = [
    {"role": r["role"], "content": r["content"]}
    for r in resp.data
    if r["role"] in ("user", "assistant")
]

# ================= 展示聊天区 =================
if not history:
    st.info("👋 你好！选一个积极向上的人格，开始今天的学习和运动吧。")

for msg in history:
    with st.chat_message(msg["role"]):
        st.write(msg["content"])

# ================= 处理用户输入 =================
prompt = st.chat_input("想跟我说点什么？")
if "quick_prompt" in st.session_state:
    prompt = st.session_state.pop("quick_prompt")

if prompt:
    supabase.table("messages").insert({
        "role": "user",
        "content": prompt,
        "session_id": st.session_state.current_session
    }).execute()

    with st.chat_message("user"):
        st.write(prompt)

    recent = [{"role": "system", "content": PERSONAS[st.session_state.persona]}] + history[-6:]
    recent.append({"role": "user", "content": prompt})

    with st.chat_message("assistant"):
        with st.spinner("AI 正在思考..."):
            stream = client.chat.completions.create(
                model="deepseek-chat",
                messages=recent,
                stream=True,
                temperature=0.8
            )
            ai_reply = st.write_stream(stream)

    supabase.table("messages").insert({
        "role": "assistant",
        "content": ai_reply,
        "session_id": st.session_state.current_session
    }).execute()

    st.rerun()
