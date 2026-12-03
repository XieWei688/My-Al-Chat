import streamlit as st
from openai import OpenAI
import sqlite3

# 1. 网页设置
st.set_page_config(page_title="我的 AI 助手", page_icon="🤖")
st.title("🤖 我的专属 AI 助手")

# 2. 初始化客户端
# ⚠️ 换成你的真实 Key
client = OpenAI(api_key="sk-0bfc069f5832443eb4fc4ad266ba0fe6", base_url="https://api.deepseek.com")

# 3. 数据库初始化函数
def init_db():
    conn = sqlite3.connect("chat_history.db")
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS messages
                 (role TEXT, content TEXT)''')
    conn.commit()
    conn.close()

# 4. 保存消息到数据库
def save_message(role, content):
    conn = sqlite3.connect("chat_history.db")
    c = conn.cursor()
    c.execute("INSERT INTO messages VALUES (?, ?)", (role, content))
    conn.commit()
    conn.close()

# 5. 从数据库读取所有历史记录
def load_messages():
    conn = sqlite3.connect("chat_history.db")
    c = conn.cursor()
    c.execute("SELECT role, content FROM messages")
    rows = c.fetchall()
    conn.close()
    return [{"role": row[0], "content": row[1]} for row in rows]

# 初始化数据库
init_db()

# 6. 网页启动时，先从数据库加载历史记录
if "messages" not in st.session_state:
    # 加载历史记录，并在最前面加上系统提示词
    history = load_messages()
    st.session_state.messages = [{"role": "system", "content": "你是一个幽默、专业的AI助手。"}] + history

# 7. 侧边栏：清空记忆按钮
with st.sidebar:
    st.header("记忆管理")
    if st.button("🧹 清空所有聊天记录"):
        conn = sqlite3.connect("chat_history.db")
        c = conn.cursor()
        c.execute("DELETE FROM messages")
        conn.commit()
        conn.close()
        st.session_state.messages = [{"role": "system", "content": "你是一个幽默、专业的AI助手。"}]
        st.rerun() # 刷新页面

# 8. 显示聊天记录
for msg in st.session_state.messages:
    if msg["role"] != "system":
        with st.chat_message(msg["role"]):
            st.write(msg["content"])

# 9. 接收用户输入并回复
if prompt := st.chat_input("想跟我说点什么？"):
    # 保存并显示用户消息
    st.session_state.messages.append({"role": "user", "content": prompt})
    save_message("user", prompt) # 存入数据库
    with st.chat_message("user"):
        st.write(prompt)

    # 调用大模型
    with st.chat_message("assistant"):
        with st.spinner("AI 正在思考..."):
            response = client.chat.completions.create(
                model="deepseek-chat",
                messages=st.session_state.messages
            )
            ai_reply = response.choices[0].message.content
            st.write(ai_reply)

    # 保存并显示 AI 回复
    st.session_state.messages.append({"role": "assistant", "content": ai_reply})
    save_message("assistant", ai_reply) # 存入数据库