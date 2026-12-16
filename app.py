import streamlit as st
from openai import OpenAI
from supabase import create_client, Client

# 1. 网页设置
st.set_page_config(page_title="我的 AI 助手", page_icon="🤖")
st.title("🤖 我的专属 AI 助手")

# 2. 初始化客户端
client = OpenAI(api_key=st.secrets["DEEPSEEK_API_KEY"], base_url="https://api.deepseek.com")
url = st.secrets["SUPABASE_URL"]
key = st.secrets["SUPABASE_KEY"]
try:
    supabase: Client = create_client(url, key)
    # 测试一下连接，如果数据库还在醒来，这里会卡住或报错
    supabase.table("messages").select("id").limit(1).execute()
except Exception as e:
    st.warning("⏳ 数据库正在苏醒中，请等 30 秒后刷新页面...")
    st.stop()  # 停止执行后面代码，避免红色报错
# 3. 初始化云端内存
if "messages" not in st.session_state:
    # 从云端拉取所有记录
    response = supabase.table("messages").select("*").order("created_at").execute()
    history = [{"role": row["role"], "content": row["content"]} for row in response.data]
    
    # 分离出“总结记忆”和“普通聊天记录”
    summaries = [msg["content"] for msg in history if msg["role"] == "summary"]
    normal_history = [msg for msg in history if msg["role"] != "summary"]
    
    # 拼装系统提示词：人设 + 历史总结
    system_prompt = "你是一个幽默、专业的AI助手。"
    if summaries:
        system_prompt += "\n\n【关于用户的长期记忆总结】：\n" + "\n".join(summaries)
        
    st.session_state.messages = [{"role": "system", "content": system_prompt}] + normal_history

# 4. 侧边栏：清空记忆按钮
with st.sidebar:
    st.header("记忆管理")
    if st.button("🧹 清空当前所有记忆"):
        supabase.table("messages").delete().neq("role", "keep").execute()
        st.session_state.messages = [{"role": "system", "content": "你是一个幽默、专业的AI助手。"}]
        st.rerun()

# 5. 显示聊天记录（隐藏总结和系统提示词）
for msg in st.session_state.messages:
    if msg["role"] not in ["system", "summary"]:
        with st.chat_message(msg["role"]):
            st.write(msg["content"])

# 6. 接收用户输入并回复
if prompt := st.chat_input("想跟我说点什么？"):
    st.session_state.messages.append({"role": "user", "content": prompt})
    supabase.table("messages").insert({"role": "user", "content": prompt}).execute()

    with st.chat_message("user"):
        st.write(prompt)

    with st.chat_message("assistant"):
        with st.spinner("AI 正在思考..."):
            # 过滤合法角色并确保 system 在前
            valid_roles = {"system", "user", "assistant"}
            recent_messages = [m for m in st.session_state.messages if m.get("role") in valid_roles]

            if not recent_messages or recent_messages[0]["role"] != "system":
                recent_messages = [{"role": "system", "content": "你是一个幽默、专业的AI助手。"}] + recent_messages

            recent_messages = recent_messages[:1] + recent_messages[-10:]

            response = client.chat.completions.create(
                model="deepseek-chat",
                messages=recent_messages
            )
            ai_reply = response.choices[0].message.content
            st.write(ai_reply)

    st.session_state.messages.append({"role": "assistant", "content": ai_reply})
    supabase.table("messages").insert({"role": "assistant", "content": ai_reply}).execute()
    supabase.table("messages").insert({"role": "assistant", "content": ai_reply}).execute()

    # ==========================================
    # 7. ⚠️ 核心：自动总结记忆模块（自动触发）
    # ==========================================
    # 获取纯聊天记录（不包含总结和系统提示）
    chat_history = [m for m in st.session_state.messages if m["role"] not in ["system", "summary"]]
    
    # 如果聊天记录超过 12 条，并且当前没在总结中
    if len(chat_history) > 12:
        with st.spinner("AI 正在整理长期记忆..."):
            # 取出最前面的 6 条旧对话
            old_messages = chat_history[:6]
            old_text = "\n".join([f"{m['role']}: {m['content']}" for m in old_messages])
            
            # 让大模型帮我们总结
            summary_prompt = f"请提取以下对话中关于用户的核心信息（如身份、喜好、重要事件等），用一句话简洁总结：\n\n{old_text}"
            summary_response = client.chat.completions.create(
                model="deepseek-chat",
                messages=[{"role": "user", "content": summary_prompt}]
            )
            summary_text = summary_response.choices[0].message.content
            
            # 把总结存入数据库
            supabase.table("messages").insert({"role": "summary", "content": summary_text}).execute()
            
            # ⚠️ 为了节省空间，我们可以把库里的那 6 条旧聊天记录删掉（可选，为了防堆积）
            # 因为 Supabase 没有按条件删除前 N 条的简单语法，这里为了稳妥，我们只在 session 里清理
            
            # 更新当前对话的系统提示词，把新总结加进去
            new_system_prompt = st.session_state.messages[0]["content"] + f"\n- {summary_text}"
            st.session_state.messages[0]["content"] = new_system_prompt
            
            # 标记这条总结也在 session 里（不让页面显示）
            st.session_state.messages.insert(1, {"role": "summary", "content": summary_text})
            
            # 删掉 session 里的那 6 条旧对话，保持轻量
            for msg in old_messages:
                st.session_state.messages.remove(msg)
            
            st.rerun() # 刷新页面以应用新记忆
