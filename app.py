import streamlit as st
from openai import OpenAI
from supabase import create_client, Client

# 1. 网页设置
st.set_page_config(page_title="我的 AI 助手", page_icon="🤖")
st.title("🤖 我的专属 AI 助手")

# 2. 初始化客户端（从云端安全配置读取，不暴露在代码里）
client = OpenAI(api_key=st.secrets["DEEPSEEK_API_KEY"], base_url="https://api.deepseek.com")
url = st.secrets["SUPABASE_URL"]
key = st.secrets["SUPABASE_KEY"]
supabase: Client = create_client(url, key)

# 3. 初始化云端内存
if "messages" not in st.session_state:
    # 从 Supabase 云端数据库拉取历史记录
    response = supabase.table("messages").select("*").order("created_at").execute()
    history = [{"role": row["role"], "content": row["content"]} for row in response.data]
    
    st.session_state.messages = [{"role": "system", "content": "你是一个幽默、专业的AI助手。"}] + history

# 4. 侧边栏：清空记忆按钮
with st.sidebar:
    st.header("记忆管理")
    if st.button("🧹 清空当前聊天记录"):
        # 清空云端数据库中的 messages 表
        supabase.table("messages").delete().neq("role", "keep").execute()
        st.session_state.messages = [{"role": "system", "content": "你是一个幽默、专业的AI助手。"}]
        st.rerun()

# 5. 显示聊天记录
for msg in st.session_state.messages:
    if msg["role"] != "system":
        with st.chat_message(msg["role"]):
            st.write(msg["content"])

# 6. 接收用户输入并回复
if prompt := st.chat_input("想跟我说点什么？"):
    st.session_state.messages.append({"role": "user", "content": prompt})
    # 存入云端数据库
    supabase.table("messages").insert({"role": "user", "content": prompt}).execute()
    
    with st.chat_message("user"):
        st.write(prompt)

    with st.chat_message("assistant"):
        with st.spinner("AI 正在思考..."):
            response = client.chat.completions.create(
                model="deepseek-chat",
                messages=st.session_state.messages
            )
            ai_reply = response.choices[0].message.content
            st.write(ai_reply)

    st.session_state.messages.append({"role": "assistant", "content": ai_reply})
    # 存入云端数据库
    supabase.table("messages").insert({"role": "assistant", "content": ai_reply}).execute()
