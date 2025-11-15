import streamlit as st
from langchain_core.messages import HumanMessage,AIMessage,ToolMessage
from src.LangGraph.state.state import State
import json


class DisplayResultStreamlit:
    def __init__(self,usecase,graph,user_message,thread_id):
        self.usecase= usecase
        self.graph = graph
        self.user_message = user_message
        self.thread_id=thread_id

    def display_result_on_ui(self):
        usecase= self.usecase
        graph = self.graph
        user_message = self.user_message
        if "messages" not in st.session_state:
            st.session_state["messages"] = []
        
        if usecase == "Basic Chatbot":
            if "messages" not in st.session_state:
                st.session_state["messages"] = []

            # 1️⃣ Display history in order
            for msg in st.session_state["messages"]:
                role = "assistant" if isinstance(msg, AIMessage) else "user"
                with st.chat_message(role):
                    st.write(msg.content)

            # 2️⃣ Display + append the new user message
            user_msg = HumanMessage(content=self.user_message)
            st.session_state["messages"].append(user_msg)
            with st.chat_message("user"):
                st.write(self.user_message)

            # 3️⃣ Create state for LangGraph
            state = State(messages=st.session_state["messages"])
            print("THREAD ID USED:", self.thread_id)

            # 4️⃣ Stream AI responses one by one
            for event in self.graph.stream(
                state,
                config={"configurable": {"thread_id": self.thread_id}},
            ):
                for value in event.values():
                    for msg in value.get("messages", []):
                        if hasattr(msg, "content"):
                            role = getattr(msg, "type", None)
                            content = msg.content
                        elif isinstance(msg, dict):
                            role = msg.get("role")
                            content = msg.get("content")
                        else:
                            continue

                # 💡 Append AI message immediately after generation
                if role == "assistant" or isinstance(msg, AIMessage):
                    ai_msg = AIMessage(content=content)
                    st.session_state["messages"].append(ai_msg)
                    with st.chat_message("assistant"):
                        st.write(content)    
        elif usecase == "Chatbot with tavily search":
            # Prepare initial LangGraph state properly
            initial_state = {"messages": [HumanMessage(content=user_message)]}

            res = graph.invoke(initial_state)

            for message in res.get("messages", []):
                if isinstance(message, HumanMessage):
                    with st.chat_message("user"):
                        st.write(message.content)
                elif isinstance(message, ToolMessage):
                    with st.chat_message("assistant"):
                        st.markdown("**🧰 Tool Execution Started**")
                        st.write(message.content)
                        st.markdown("**✅ Tool Execution Completed**")
                elif isinstance(message, AIMessage):
                    if getattr(message, "content", None):
                        with st.chat_message("assistant"):
                            st.write(message.content)
                else:
                    # Fallback for unknown message types
                    content = getattr(message, "content", str(message))
                    with st.chat_message("assistant"):
                        st.write(content)
        elif usecase=="Chatbot with tavily search":
             # Prepare state and invoke the graph
            initial_state = {
        "messages": [HumanMessage(content=user_message)]  # ✅ Use HumanMessage instead of raw string
    }
            res = graph.invoke(initial_state)
            for message in res['messages']:
                if type(message) == HumanMessage:
                    with st.chat_message("user"):
                        st.write(message.content)
                elif type(message)==ToolMessage:
                    with st.chat_message("ai"):
                        st.write("Tool Call Start")
                        st.write(message.content)
                        st.write("Tool Call End")
                elif type(message)==AIMessage and message.content:
                    with st.chat_message("assistant"):
                        st.write(message.content)

        
        elif usecase == "News":
                frequency = self.user_message
                with st.spinner("Fetching and summarizing news... ⏳"):
                    # result = graph.invoke({"messages": frequency})
                    result = self.graph.invoke({
                        "messages": [
                            {"role": "user", "content": self.user_message.lower().strip()}
                        ]
                    })
                    try:
                        # Read the markdown file
                        AI_NEWS_PATH = f"./News/{frequency.lower()}_summary.md"
                        with open(AI_NEWS_PATH, "r") as file:
                            markdown_content = file.read()
            
                        # Display the markdown content in Streamlit
                        st.markdown(markdown_content, unsafe_allow_html=True)
                    except FileNotFoundError:
                        st.error(f"News Not Generated or File not found: {AI_NEWS_PATH}")
                    except Exception as e:
                        st.error(f"An error occurred: {str(e)}")