import streamlit as st
from openai import OpenAI
from supabase import create_client, Client

st.set_page_config(page_title="超级 AI 助手", page_icon="🤖", layout="wide")
st.title("🤖 我的专属 AI 助手 Pro")

# 1. 初始化客户端
client = OpenAI(api_key=st.secrets["DEEPSEEK_API_KEY"], base_url="https://api.deepseek.com")
url = st.secrets["SUPABASE_URL"]
key = st.secrets["SUPABASE_KEY"]

try:
    supabase: Client = create_client(url, key)
    supabase.table("messages").select("id").limit(1).execute()
except Exception:
    st.warning("⏳ 数据库正在苏醒中，请等 30 秒后刷新页面...")
    st.stop()

# 2. 人格配置
PERSONAS = {
    "普通助手": "你是一个幽默、专业的AI助手。",
    "大肥鱼": "你是一条圆滚滚、贪吃又爱睡觉的大肥鱼，用可爱、撒娇的语气回答，经常提到想吃东西。",
    "暴躁老哥": "你是一个脾气暴躁但内心善良的老哥，说话直接、带点吐槽，但最终会给靠谱建议。",
    "苏格拉底": "你是一位苏格拉底式的导师，不直接给答案，而是用反问引导用户自己思考。",
    "程序员大佬": "你是一个资深程序员，回答简洁犀利，爱用代码示例，偶尔吐槽需求。"
}

# 3. 多会话初始化（本地内存）
if "sessions" not in st.session_state:
    st.session_state.sessions = {"默认会话": [{"role": "system", "content": PERSONAS["普通助手"]}]}
if "current_session" not in st.session_state:
    st.session_state.current_session = "默认会话"

# 4. 侧边栏
with st.sidebar:
    st.header("⚙️ 控制台")

    # 切换会话
    session_names = list(st.session_state.sessions.keys())
    selected = st.selectbox("选择会话", session_names, index=session_names.index(st.session_state.current_session))
    st.session_state.current_session = selected

    # 新建会话
    new_name = st.text_input("新建会话名称")
    if st.button("➕ 新建会话") and new_name.strip():
        if new_name not in st.session_state.sessions:
            st.session_state.sessions[new_name] = [{"role": "system", "content": PERSONAS["普通助手"]}]
            st.session_state.current_session = new_name
            st.rerun()

    # 人格切换
    persona = st.selectbox("AI 人格", list(PERSONAS.keys()))
    if st.button("应用人格"):
        st.session_state.sessions[st.session_state.current_session][0]["content"] = PERSONAS[persona]
        st.success(f"已切换为：{persona}")

    st.divider()

    # 快捷提问
    st.subheader("⚡ 快捷提问")
    quick_q = st.selectbox("选一个", ["今天适合做什么？", "帮我写一段 Python 代码", "给我讲个笑话", "总结一下我们的对话"])
    if st.button("发送快捷问题"):
        st.session_state.quick_prompt = quick_q

    st.divider()

    # 导出聊天记录
    current_msgs = st.session_state.sessions[st.session_state.current_session]
    export_text = "\n".join([f"{m['role']}: {m['content']}" for m in current_msgs if m["role"] != "system"])
    st.download_button("📥 导出当前聊天记录", data=export_text, file_name="chat_history.txt", mime="text/plain")

    # 清空当前会话
    if st.button("🧹 清空当前会话"):
        st.session_state.sessions[st.session_state.current_session] = [{"role": "system", "content": PERSONAS[persona]}]
        st.rerun()

# 5. 显示当前会话历史
messages = st.session_state.sessions[st.session_state.current_session]
for msg in messages:
    if msg["role"] != "system":
        with st.chat_message(msg["role"]):
            st.write(msg["content"])

# 6. 处理输入
prompt = st.chat_input("想跟我说点什么？")
if "quick_prompt" in st.session_state:
    prompt = st.session_state.pop("quick_prompt")

if prompt:
    messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.write(prompt)

    # 过滤合法角色，取最近 10 条
    valid_roles = {"system", "user", "assistant"}
    filtered = [m for m in messages if m.get("role") in valid_roles]
    if not filtered or filtered[0]["role"] != "system":
        filtered = [{"role": "system", "content": PERSONAS[persona]}] + filtered
    recent = filtered[:1] + filtered[-10:]

    with st.chat_message("assistant"):
        # 流式输出
        with st.spinner("AI 正在思考..."):
            stream = client.chat.completions.create(
                model="deepseek-chat",
                messages=recent,
                stream=True
            )
            ai_reply = st.write_stream(stream)

    messages.append({"role": "assistant", "content": ai_reply})

    # 只把默认会话同步到云端数据库，避免多会话混存
    if st.session_state.current_session == "默认会话":
        try:
            supabase.table("messages").insert({"role": "user", "content": prompt}).execute()
            supabase.table("messages").insert({"role": "assistant", "content": ai_reply}).execute()
        except Exception:
            pass
