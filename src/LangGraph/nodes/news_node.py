from src.LangGraph.state.state import State
from tavily import TavilyClient
from langchain_core.prompts import ChatPromptTemplate
from src.LangGraph.tools.search_tool import NewsDataSearch
class NewsNode:
  
    def __init__(self,llm,news_type,tools):
        """
            Initialize the AINewsNode with API keys for Tavily and llm model(GROQ).
        """
        self.llm = llm
        self.news_type=news_type
        
        self.tools=tools
        self.tavily=TavilyClient()
        # this is used to capture various steps in the file so that later can be use for steps shown
        self.state={}
        print("initialized")
    
    
    def fetch_news(self, state: dict) -> dict:
        """
        Fetch AI news based on the specified frequency.
        
        Args:
            state (dict): The state dictionary containing 'frequency'.
        
        Returns:
            dict: Updated state with 'news_data' key containing fetched news.
        """
        # we are taking this from frontend right the frequency so lets store it in messages to use here
        # frequency = state['messages'][0].content.lower()
        
        last_msg = state["messages"][-1]["content"]
        frequency = last_msg.strip().lower()
        self.state['frequency']=frequency
        # frequency=frequency.strip()
        # print(frequency)
        time_range_map = {'daily': 'd', 'weekly': 'w', 'monthly': 'm', 'year': 'y'}
        days_map = {'daily': 1, 'weekly': 7, 'monthly': 30, 'year': 366}

    
        if frequency not in time_range_map.keys():
            print(f"⚠️ Unknown frequency '{frequency}', defaulting to daily")
            frequency = "daily"
        
        time_range = time_range_map[frequency]
        days = days_map[frequency]
        print(f"DEBUG → frequency={frequency}, time_range={time_range}, days={days}")

        
        allowed_for_tavily = ["news", "general", "finance"]
        topic = self.news_type.lower().strip()
        print("Topic Received:", topic)

        # ----------------------------------------
        # CASE 1 → Use Tavily API
        # ----------------------------------------
        if topic in allowed_for_tavily:
            print("Using Tavily API…")
            
            response = self.tavily.search(
                query=f"Top {topic} news United States and globally",
                topic=topic,
                time_range=time_range,
                include_answer="advanced",
                max_results=20,
                days=days,
            )
            state['news_data'] = response.get('results', [])
            self.state['news_data'] = state['news_data']
            return state

        # ----------------------------------------
        # CASE 2 → Use NewsData fallback
        # ----------------------------------------
        print(f"Using NewsData.io tool for category: {topic}")

        
        news_tool = None
        print(self.tools)
        for t in self.tools:
            if isinstance(t, NewsDataSearch):
                news_tool = t
                break

        # run the tool
        tool_output = news_tool.run(f"latest {topic} news")
        print("tool_output",tool_output)
        results = tool_output.get("results", [])
        state["news_data"] = results
        self.state["news_data"] = results
        return state
    

    # def summarize_news(self, state: dict) -> dict:
    #     """
    #     Summarize the fetched news using an LLM.
        
    #     Args:
    #         state (dict): The state dictionary containing 'news_data'.
        
    #     Returns:
    #         dict: Updated state with 'summary' key containing the summarized news.
    #     """

    #     news_items = self.state['news_data']
    #     # you can use chatgpt for the format
    #     prompt_template = ChatPromptTemplate.from_messages([
    #     ("system", """
    #         Summarize AI news articles into markdown format following these rules:

    #         1. For each valid news item, include:
    #         - Date in **YYYY-MM-DD** format (IST timezone)
    #         - A concise summary sentence
    #         - Source URL as a clickable markdown link

    #         2. Use this exact output structure:
    #         ### [Date]
    #         - [Summary](URL)

    #         3. STRICTLY DO NOT output any placeholder text such as:
    #         - "no article found"
    #         - "no articles"
    #         - "no news"
    #         - "no changes"
    #         - or any similar message.

    #         4. If an article is empty, invalid, or contains placeholder expressions,
    #         **skip it silently** and do not print anything for that item.

    #         5. Final output must contain **only valid news summaries**, sorted by date (latest first).
    #         """),
    #             ("user", "Articles:\n{articles}")
    #         ])
    #     # prompt_template = ChatPromptTemplate.from_messages([
    #     #     ("system", """Summarize AI news articles into markdown format. For each item include:
    #     #     - Date in **YYYY-MM-DD** format in IST timezone
    #     #     - Concise sentences summary from latest news
    #     #     - Sort news by date wise (latest first)
    #     #     - Source URL as link
    #     #     Use format:
    #     #     ### [Date]
    #     #     - [Summary](URL)"""),
    #     #     ("user", "Articles:\n{articles}")
    #     # ])

    #     articles_str = "\n\n".join([
    #         f"Content: {item.get('content', '')}\nURL: {item.get('url', '')}\nDate: {item.get('published_date', '')}"
    #         for item in news_items
    #     ])

    #     response = self.llm.invoke(prompt_template.format(articles=articles_str))
    #     state['summary'] = response.content
    #     self.state['summary'] = state['summary']
    #     return self.state
    
    def summarize_newsdata(self, news_items: list) -> str:
        """
        Summarize articles specifically from NewsData.io API.
        Uses title, description, link, pubDate.
        """
        articles_str = "\n\n".join([
            f"Content: {item.get('description') or item.get('title')}\n"
            f"URL: {item.get('link')}\n"
            f"Date: {item.get('pubDate')}"
            for item in news_items
        ])

        prompt_template = ChatPromptTemplate.from_messages([
            ("system", """
                Summarize news articles into markdown. 
                Use this format:
                ### [Date]
                - [Summary](URL)
                Skip invalid or empty articles.
            """),
            ("user", "Articles:\n{articles}")
        ])

        response = self.llm.invoke(prompt_template.format(articles=articles_str))
        return response.content

    def summarize_tavily(self, news_items: list) -> str:
        articles_str = "\n\n".join([
            f"Content: {item.get('content', '')}\n"
            f"URL: {item.get('url', '')}\n"
            f"Date: {item.get('published_date', '')}"
            for item in news_items
        ])

        prompt_template = ChatPromptTemplate.from_messages([
            ("system", """
                Summarize AI news articles into markdown.
                Format:
                ### [Date]
                - [Summary](URL)
                Skip empty/invalid articles.
            """),
            ("user", "Articles:\n{articles}")
        ])

        response = self.llm.invoke(prompt_template.format(articles=articles_str))
        return response.content
    
    def summarize_news(self, state: dict) -> dict:
        news_items = self.state['news_data']

        # Detect source (Tavily vs NewsData)
        is_newsdata = False
        if news_items and "article_id" in str(news_items[0]):
            is_newsdata = True

        if is_newsdata:
            print("Summarizing using NewsData.io rules…")
            summary = self.summarize_newsdata(news_items)
        else:
            print("Summarizing using Tavily rules…")
            summary = self.summarize_tavily(news_items)

        state["summary"] = summary
        self.state["summary"] = summary
        return state

    def save_result(self,state, config=None):
        frequency = self.state['frequency']
        summary = self.state['summary']
        print(summary)
        lines = summary.splitlines()
        # cleaned_lines = [line for line in lines if "no article found" or "No changes" or "No news articles" or "No articles found" not in line.lower().strip()]
        cleaned_lines = []
        for line in lines:
        # Skip non-string lines safely
            if not isinstance(line, str):
                continue
            
            low = line.lower().strip()
            if any(bad in low for bad in ["no article found", "no changes", "no news", "no articles found"]):
                continue
            cleaned_lines.append(line)
        summary = "\n".join(cleaned_lines).strip()
        if not summary:
            print("⚠️ No valid news found — skipping save.")
            self.state['filename'] = None
            return self.state
        filename = f"./News/{frequency}_summary.md"
        with open(filename, 'w') as f:
            f.write(f"# {frequency.capitalize()}  News Summary\n\n")
            f.write(summary)
        self.state['filename'] = filename
        return self.state
