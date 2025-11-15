import streamlit as st
import os 
import uuid 

from src.LangGraph.ui.ui_config import Config
from dotenv import load_dotenv

load_dotenv()
TAVILY_API_KEY = os.getenv("TAVILY_API_KEY")
GROQ_API_KEY = os.getenv("GROQ_API_KEY")
NEWS_DATA_API_KEY = os.getenv("NEWS_DATA_API_KEY")


class LoadStreamLitUI:
    def __init__(self):
        self.config=Config()
        self.user_controls={}

    def load_streamlit(self):
        st.set_page_config(page_title=self.config.get_title(),layout='wide')
        st.header(self.config.get_title())
        st.session_state.IsFetchButtonClicked = False
        st.session_state.IsFetchAIButtonClicked = False
        st.session_state.timeframe=''
        if "thread_id" not in st.session_state:
            st.session_state["thread_id"] = str(uuid.uuid4())
        if "messages" not in st.session_state:
            st.session_state["messages"] = []
        with st.sidebar:
            # Get options
            llm_options = self.config.get_llm_options()
            usecase_options = self.config.get_usecase_options()

            # LLM Selection
            self.user_controls["select_llm"]= st.selectbox("Select LLM",llm_options)

            if self.user_controls["select_llm"]=="Groq":
                # Model Selection
                model_options = self.config.get_groq_model_options()
                self.user_controls["selected_groq_model"]=st.selectbox("Select Model",model_options)

                if self.user_controls["selected_groq_model"]=="other":
                    self.user_controls["other_model"]=st.text_input("Enter your model",type="default")

                    if not self.user_controls["other_model"]:
                        st.warning("Please Enter your model to proceed")
                self.user_controls["GROQ_API_KEY"]=GROQ_API_KEY
            self.user_controls["NEWS_TYPE"]='news'
            self.user_controls["USE_CASE_OPTIONS"]= st.selectbox("Select Usecase",usecase_options)
            if self.user_controls['USE_CASE_OPTIONS']!='Chatbot with tavily search':
                st.markdown("### 📰 Choose News Type")   
                self.user_controls["NEWS_TYPE"] = st.radio(
                "Choose News Category",
                ["news", "general", "finance", "movies","sports","business"],
                horizontal=True
            )
            
            st.info(f"Selected News Type: **{self.user_controls['NEWS_TYPE'].capitalize()}**")
            # Usecase options
            
            if (self.user_controls["USE_CASE_OPTIONS"]=="News"):
                os.environ["TAVILY_API_KEY"] = self.user_controls["TAVILY_API_KEY"]=TAVILY_API_KEY

            

            if ( self.user_controls["USE_CASE_OPTIONS"]=="News"):
                st.subheader("News Explorer")
                with st.sidebar:
                    if self.user_controls["NEWS_TYPE"] in ["news", "general", "finance"]:
                        time_frame = st.selectbox("Select Time Frame", ["Daily", "Weekly", "Monthly"], index=0)
                    time_frame = "Daily"

                if st.button("Fetch Latest News",use_container_width=True):
                    st.session_state.IsFetchButtonClicked = True
                    st.session_state.timeframe=time_frame
        return self.user_controls
    
